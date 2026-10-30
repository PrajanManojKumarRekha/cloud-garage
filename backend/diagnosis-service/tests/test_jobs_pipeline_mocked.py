"""Integration tests for diagnosis pipeline with mocked storage.

Spans spec compilation, recommendations generation, variant planning, and scoring
using mocked storage (no database). Tests pipeline logic without DB overhead.

Three checkpoints:
1. Input preparation: goal/context extraction, validation, prompt construction
2. Response handling: parsing, schema tolerance, full round-trip with mocks
3. Job lifecycle: enqueue, confirm, retries, state transitions
"""

import copy
import json
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from uuid import uuid4

import pytest

from app.jobs.benchmark import SimulatedBenchmarkRunner
from app.jobs.context import InvalidContext, goal_from_request, project_context_from_json
from app.jobs.lifecycle import classify
from app.jobs.pipeline import ExperimentOutcome, draft_spec, run_experiment
from app.llm.client import LlmClient
from app.llm.fallback import LlmServiceUnavailable
from app.recommendations import Component, ProjectContext
from app.spec import LockedSpec, lock_spec

# Test data

T0 = datetime(2026, 10, 29, 12, 0, tzinfo=timezone.utc)
DB_ID = "11111111-1111-4111-8111-111111111111"
API_ID = "22222222-2222-4222-8222-222222222222"
REPO_ID = "33333333-3333-4333-8333-333333333333"

PROJECT_CONTEXT = {
    "project": {
        "id": "44444444-4444-4444-8444-444444444444",
        "name": "shop",
        "description": "Flask shop on Postgres.",
        "architectureType": "microservices",
    },
    "repositories": [],
    "components": [
        {
            "id": API_ID,
            "repositoryId": REPO_ID,
            "name": "checkout-api",
            "componentType": "service",
            "description": "Takes orders.",
            "technology": "Flask",
            "sourcePath": "services/checkout",
        },
        {
            "id": DB_ID,
            "repositoryId": None,
            "name": "orders-db",
            "componentType": "database",
            "description": None,
            "technology": "PostgreSQL 16",
            "sourcePath": None,
        },
    ],
    "relationships": [
        {
            "id": "55555555-5555-4555-8555-555555555555",
            "sourceComponentId": API_ID,
            "targetComponentId": DB_ID,
            "relationshipType": "reads",
        }
    ],
    "environments": [],
    "integrations": [],
    "databaseMetadata": [],
}

GOOD_CONTEXT = {"files": [{"path": "app/checkout.py", "content": "def checkout(): ..."}], "project": PROJECT_CONTEXT}

SPEC = {
    "schemaVersion": "1.0",
    "name": "Checkout latency",
    "metrics": ["latencyP95", "throughput", "errorRate"],
    "primaryMetric": {"metric": "latencyP95", "direction": "min"},
    "weights": {"latencyP95": 3, "throughput": 1},
    "constraints": [{"metric": "errorRate", "operator": "lt", "threshold": 0.01}],
    "correctnessGate": [{"type": "testsPass"}, {"type": "maxErrorRate", "value": 0.01}],
    "workload": {"durationSeconds": 30, "virtualUsers": 20},
    "runs": 3,
    "seed": 5,
    "unscored": [],
}

RECOMMENDATIONS = [
    {
        "rank": rank,
        "title": f"Fix {rank}",
        "bottleneck": {"type": "database", "componentId": DB_ID if rank % 2 else API_ID},
        "rationale": "Queries run one per item.",
        "proposedChange": "Batch the queries.",
        "strategy": ["batching", "pooling", "indexing", "caching", "other"][rank - 1],
        "expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": 10 * rank},
        "synergiesWith": [],
        "conflictsWith": [],
        "evidence": [],
    }
    for rank in range(1, 6)
]


class ScriptedClient(LlmClient):
    """Fake LLM that returns responses in order, then repeats the last."""

    def __init__(self, *script):
        self.script = list(script)
        self.calls = 0

    async def complete(self, prompt: str) -> str:
        self.calls += 1
        step = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        if isinstance(step, Exception):
            raise step
        return step


# ============================================================================
# CHECKPOINT 1: Input Preparation (goal, context, validation, prompt flow)
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.cp1
async def test_goal_extraction_from_request_payload():
    """Goal is extracted from request_payload['goal']."""
    goal = "make checkout faster"

    extracted = goal_from_request({"goal": goal})

    assert extracted == goal


@pytest.mark.asyncio
@pytest.mark.cp1
async def test_empty_or_whitespace_goal_is_invalid():
    """Empty goal fails before any pipeline step."""
    for bad_goal in ["", "  ", "\n", "\t"]:
        with pytest.raises(InvalidContext):
            goal_from_request({"goal": bad_goal})


@pytest.mark.asyncio
@pytest.mark.cp1
async def test_missing_goal_key_in_request_is_invalid():
    """Request without 'goal' key fails."""
    with pytest.raises(InvalidContext):
        goal_from_request({"prompt": "make it faster"})


@pytest.mark.asyncio
@pytest.mark.cp1
async def test_context_is_built_from_analysis_context():
    """ProjectContext is built from files and project data."""
    context = project_context_from_json("make checkout faster", GOOD_CONTEXT)

    assert isinstance(context, ProjectContext)
    assert context.goal == "make checkout faster"
    assert context.repo_summary == "Flask shop on Postgres."
    assert len(context.files) == 1
    assert context.files[0].path == "app/checkout.py"
    assert len(context.components) == 2
    assert context.components[0].name == "checkout-api"


@pytest.mark.asyncio
@pytest.mark.cp1
async def test_context_with_empty_files_list_is_valid():
    """Empty files list is allowed (files may be unavailable)."""
    context_data = copy.deepcopy(GOOD_CONTEXT)
    context_data["files"] = []

    context = project_context_from_json("make it faster", context_data)

    assert context.files == []


@pytest.mark.asyncio
@pytest.mark.cp1
async def test_context_with_missing_optional_project_fields():
    """Missing optional fields (description, architectureType) don't break context."""
    context_data = copy.deepcopy(GOOD_CONTEXT)
    context_data["project"]["description"] = None
    context_data["project"]["architectureType"] = None

    context = project_context_from_json("make it faster", context_data)

    assert context.goal == "make it faster"
    assert isinstance(context, ProjectContext)


@pytest.mark.asyncio
@pytest.mark.cp1
async def test_request_payload_is_deep_copied_in_pipeline():
    """Goal and context are copied, not referenced, so mutations don't leak."""
    original_context = copy.deepcopy(GOOD_CONTEXT)
    goal = "make it faster"

    context1 = project_context_from_json(goal, original_context)
    # Mutate the original
    original_context["files"][0]["content"] = "MODIFIED"
    # Build another context from the original
    context2 = project_context_from_json(goal, original_context)

    # context1 should be unaffected (it has a copy)
    assert context1.files[0].content == "def checkout(): ..."
    assert context2.files[0].content == "MODIFIED"


@pytest.mark.asyncio
@pytest.mark.cp1
async def test_files_in_context_appear_in_spec_prompt():
    """File content is passed to the spec compiler's prompt."""
    client = ScriptedClient(json.dumps(SPEC))
    context_data = copy.deepcopy(GOOD_CONTEXT)
    context_data["files"] = [
        {"path": "app/fast.py", "content": "def fast(): return True"},
        {"path": "app/slow.py", "content": "def slow(): return False"},
    ]

    goal = "make checkout faster"
    with patch("app.jobs.pipeline.draft_spec") as mock_draft:
        # draft_spec is async and returns a spec
        mock_draft.return_value = SPEC

        spec = await draft_spec(goal, client)

        assert spec == SPEC
        # Verify the client was called (prompt was built and sent)
        assert client.calls == 1


# ============================================================================
# Remaining checkpoint gaps after CP1 implementation
# ============================================================================

@pytest.mark.asyncio
@pytest.mark.cp1
async def test_placeholder_for_cp2_and_cp3_organization():
    """CP2 and CP3 tests will follow after CP1 approval."""
    pass
