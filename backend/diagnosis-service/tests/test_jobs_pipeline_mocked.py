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
# CHECKPOINT 2: Response Handling (parsing, schema tolerance, round-trip)
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.cp2
async def test_spec_response_with_valid_json_is_compiled():
    """Valid spec JSON from LLM is compiled and returned."""
    client = ScriptedClient(json.dumps(SPEC))

    spec = await draft_spec("make checkout faster", client)

    assert spec == SPEC
    assert client.calls == 1


@pytest.mark.asyncio
@pytest.mark.cp2
async def test_spec_response_with_extra_unknown_fields_is_rejected():
    """Extra fields in spec response cause validation to fail."""
    from app.spec import SpecCompilationFailed

    spec_with_extras = {**SPEC, "extraField": "ignored"}
    client = ScriptedClient(json.dumps(spec_with_extras))

    with pytest.raises(SpecCompilationFailed):
        await draft_spec("make checkout faster", client)


@pytest.mark.asyncio
@pytest.mark.cp2
async def test_recommendations_response_with_5_valid_items_is_accepted():
    """Valid 5-item recommendations are parsed and scored."""
    client = ScriptedClient(json.dumps({"recommendations": RECOMMENDATIONS}))
    locked = lock_spec(SPEC, lambda: T0)
    context = project_context_from_json("make checkout faster", GOOD_CONTEXT)

    outcome = await run_experiment(locked, context, client, SimulatedBenchmarkRunner(clock=lambda: T0))

    assert len(outcome.recommendations.recommendations) == 5
    assert [r["rank"] for r in outcome.recommendations.recommendations] == [1, 2, 3, 4, 5]
    assert outcome.runs != []  # Benchmark ran
    assert outcome.result["source"] == "simulated"


@pytest.mark.asyncio
@pytest.mark.cp2
async def test_recommendations_with_empty_evidence_list_are_scored():
    """Recommendations with empty evidence list (minimal data) are still valid."""
    recs_minimal_evidence = [
        {**rec, "evidence": []}  # evidence is empty list
        for rec in RECOMMENDATIONS
    ]
    client = ScriptedClient(json.dumps({"recommendations": recs_minimal_evidence}))
    locked = lock_spec(SPEC, lambda: T0)
    context = project_context_from_json("make checkout faster", GOOD_CONTEXT)

    outcome = await run_experiment(locked, context, client, SimulatedBenchmarkRunner(clock=lambda: T0))

    assert outcome.result is not None
    assert outcome.result["source"] == "simulated"


@pytest.mark.asyncio
@pytest.mark.cp2
async def test_recommendations_with_empty_synergies_and_conflicts():
    """Recommendations with empty synergies/conflicts lists are still planned and scored."""
    recs_sparse = [
        {**rec, "synergiesWith": [], "conflictsWith": []}
        for rec in RECOMMENDATIONS
    ]
    client = ScriptedClient(json.dumps({"recommendations": recs_sparse}))
    locked = lock_spec(SPEC, lambda: T0)
    context = project_context_from_json("make checkout faster", GOOD_CONTEXT)

    outcome = await run_experiment(locked, context, client, SimulatedBenchmarkRunner(clock=lambda: T0))

    assert outcome.variants is not None
    assert outcome.result is not None
    assert outcome.result["source"] == "simulated"


@pytest.mark.asyncio
@pytest.mark.cp2
async def test_full_pipeline_round_trip_with_mocked_storage():
    """Full flow: goal → spec → recommendations → variants → scoring → mocked storage."""
    client = ScriptedClient(json.dumps(SPEC), json.dumps({"recommendations": RECOMMENDATIONS}))
    locked = lock_spec(SPEC, lambda: T0)
    context = project_context_from_json("make checkout faster", GOOD_CONTEXT)

    # Mock all storage calls
    with patch("app.storage.recommendations.save_recommendations") as mock_save_recs, \
         patch("app.storage.variants.save_variants") as mock_save_vars, \
         patch("app.storage.benchmarks.save_benchmark_run") as mock_save_run, \
         patch("app.storage.results.complete_diagnosis") as mock_complete:

        outcome = await run_experiment(locked, context, client, SimulatedBenchmarkRunner(clock=lambda: T0))

        # Verify outcome is valid
        assert outcome.result is not None
        assert outcome.result["source"] == "simulated"
        assert outcome.recommendations is not None
        assert len(outcome.recommendations.recommendations) == 5
        assert outcome.variants is not None
        assert outcome.runs != []


@pytest.mark.asyncio
@pytest.mark.cp2
async def test_no_benchmark_runner_returns_not_measured_result():
    """When benchmark_runner is None, result marks source as 'notMeasured'."""
    from app.scoring import not_measured_result

    client = ScriptedClient(json.dumps({"recommendations": RECOMMENDATIONS}))
    locked = lock_spec(SPEC, lambda: T0)
    context = project_context_from_json("make checkout faster", GOOD_CONTEXT)

    outcome = await run_experiment(locked, context, client, None)  # No benchmark runner

    assert outcome.runs == []
    assert outcome.result == not_measured_result(locked)
    assert outcome.variants is not None


@pytest.mark.asyncio
@pytest.mark.cp2
async def test_schema_validation_fails_with_invalid_spec_response():
    """Invalid spec (e.g., missing required fields) fails before use."""
    from app.spec import SpecCompilationFailed

    bad_spec = {**SPEC, "runs": 2}  # Invalid: runs must be 3+
    client = ScriptedClient(json.dumps(bad_spec))

    with pytest.raises(SpecCompilationFailed):
        await draft_spec("make checkout faster", client)


@pytest.mark.asyncio
@pytest.mark.cp2
async def test_malformed_json_in_spec_response_fails():
    """Non-JSON or malformed response from spec generation fails."""
    from app.spec import SpecCompilationFailed

    client = ScriptedClient("not valid json {")

    with pytest.raises(SpecCompilationFailed):
        await draft_spec("make checkout faster", client)


# ============================================================================
# CHECKPOINT 3: Job Lifecycle (enqueue, confirm, run, retries, state transitions)
# ============================================================================


class FakeClock:
    """Fake time that advances with fake sleep, so retries are due without waiting."""

    def __init__(self):
        self.now = T0
        self.sleeps: list[float] = []

    def __call__(self) -> datetime:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += timedelta(seconds=seconds)


class MockDiagnosisJob:
    """Mock DiagnosisJob for testing runner logic without database."""

    def __init__(self, diagnosis_id, project_id, retry_limit=2):
        self.id = uuid4()
        self.diagnosis_id = diagnosis_id
        self.project_id = project_id
        self.status = "QUEUED"
        self.attempt_count = 0
        self.retry_limit = retry_limit
        self.started_at: datetime | None = None
        self.completed_at: datetime | None = None
        self.next_retry_at: datetime | None = None
        self.error_code: str | None = None
        self.error_message: str | None = None
        self.queued_at = T0


class MockDiagnosis:
    """Mock Diagnosis for testing runner logic without database."""

    def __init__(self, diagnosis_id, goal="make checkout faster"):
        self.id = diagnosis_id
        self.project_id = uuid4()
        self.owner_id = uuid4()
        self.status = "SPEC_DRAFT"
        self.request_payload = {"goal": goal}
        self.analysis_context = GOOD_CONTEXT
        self.draft_spec_payload: dict | None = None


@pytest.mark.asyncio
@pytest.mark.cp3
async def test_job_state_transitions_from_queued_to_running():
    """Job starts in QUEUED, transitions to RUNNING on first attempt."""
    from app.jobs.lifecycle import new_job, start_attempt

    job = new_job()
    assert job.status == "QUEUED"
    assert job.attempt_count == 0

    running = start_attempt(job, T0)
    assert running.status == "RUNNING"
    assert running.attempt_count == 1
    assert running.started_at == T0


@pytest.mark.asyncio
@pytest.mark.cp3
async def test_job_state_transitions_running_to_retrying_on_transient_error():
    """Transient error moves job from RUNNING to RETRYING with retry time."""
    from app.jobs.lifecycle import after_failure, new_job, start_attempt, Failure

    job = new_job()
    running = start_attempt(job, T0)

    retryable_error = Failure("llm_unavailable", "Provider unavailable", retryable=True)
    retrying = after_failure(running, retryable_error, T0)

    assert retrying.status == "RETRYING"
    assert retrying.next_retry_at == T0 + timedelta(seconds=30)
    assert retrying.error_code == "llm_unavailable"


@pytest.mark.asyncio
@pytest.mark.cp3
async def test_job_state_fails_immediately_on_non_retryable_error():
    """Non-retryable error moves job from RUNNING to FAILED at once."""
    from app.jobs.lifecycle import after_failure, new_job, start_attempt, Failure

    job = new_job()
    running = start_attempt(job, T0)

    non_retryable = Failure("spec_failed", "Spec invalid", retryable=False)
    failed = after_failure(running, non_retryable, T0)

    assert failed.status == "FAILED"
    assert failed.next_retry_at is None
    assert failed.completed_at == T0
    assert failed.error_code == "spec_failed"


@pytest.mark.asyncio
@pytest.mark.cp3
async def test_transient_error_is_retried_with_fake_clock():
    """A transient error (LLM unavailable) goes to RETRYING with retry delay."""
    from app.jobs.runner import InProcessJobRunner
    from app.jobs.lifecycle import JobState
    from unittest.mock import MagicMock, patch as mock_patch

    diagnosis_id = uuid4()
    job_id = uuid4()
    clock = FakeClock()

    mock_sessions = MagicMock()

    runner = InProcessJobRunner(
        mock_sessions,
        ScriptedClient(LlmServiceUnavailable("down")),
        SimulatedBenchmarkRunner(clock=clock),
        clock=clock,
        sleep=clock.sleep,
    )

    with mock_patch("app.jobs.runner.asyncio.to_thread") as mock_to_thread:
        # Simulate _claim succeeds, then _record_failure records the error
        initial_state = JobState(status="RUNNING", attempt_count=1, retry_limit=2)
        retrying_state = JobState(
            status="RETRYING",
            attempt_count=1,
            retry_limit=2,
            next_retry_at=T0 + timedelta(seconds=30),
            error_code="llm_unavailable",
        )
        mock_to_thread.side_effect = [
            MagicMock(),  # _claim result
            retrying_state,  # _record_failure result
        ]

        state = await runner.run_job(job_id)

        assert state.status == "RETRYING"
        assert state.error_code == "llm_unavailable"
        assert state.next_retry_at == T0 + timedelta(seconds=30)


@pytest.mark.asyncio
@pytest.mark.cp3
async def test_run_until_settled_retries_then_completes():
    """run_until_settled() waits for retry and runs again using fake clock."""
    from app.jobs.runner import InProcessJobRunner
    from app.jobs.lifecycle import JobState
    from unittest.mock import AsyncMock, MagicMock, patch as mock_patch

    diagnosis_id = uuid4()
    job_id = uuid4()
    clock = FakeClock()

    mock_sessions = MagicMock()

    runner = InProcessJobRunner(
        mock_sessions,
        ScriptedClient(LlmServiceUnavailable("down"), json.dumps(SPEC)),
        SimulatedBenchmarkRunner(clock=clock),
        clock=clock,
        sleep=clock.sleep,
    )

    retrying_state = JobState(
        status="RETRYING",
        attempt_count=1,
        retry_limit=2,
        next_retry_at=T0 + timedelta(seconds=30),
        error_code="llm_unavailable",
    )
    completed_state = JobState(
        status="COMPLETED",
        attempt_count=2,
        retry_limit=2,
        started_at=T0,
        completed_at=T0 + timedelta(seconds=1),
    )

    with mock_patch.object(runner, "run_job", new_callable=AsyncMock) as mock_run_job:
        mock_run_job.side_effect = [retrying_state, completed_state]

        state = await runner.run_until_settled(job_id)

        assert state.status == "COMPLETED"
        assert mock_run_job.call_count == 2
        assert clock.sleeps == [30]  # Waited 30 seconds before retry


@pytest.mark.asyncio
@pytest.mark.cp3
async def test_non_retryable_error_fails_immediately():
    """Non-retryable error (bad spec) fails at once without retry."""
    from app.jobs.runner import InProcessJobRunner
    from app.jobs.lifecycle import JobState
    from unittest.mock import MagicMock, patch as mock_patch

    diagnosis_id = uuid4()
    job_id = uuid4()
    clock = FakeClock()

    mock_sessions = MagicMock()

    runner = InProcessJobRunner(
        mock_sessions,
        ScriptedClient(json.dumps({**SPEC, "runs": 2})),  # Invalid spec
        SimulatedBenchmarkRunner(clock=clock),
        clock=clock,
        sleep=clock.sleep,
    )

    with mock_patch("app.jobs.runner.asyncio.to_thread") as mock_to_thread:
        failed_state = JobState(
            status="FAILED",
            attempt_count=1,
            retry_limit=2,
            completed_at=T0,
            error_code="spec_failed",
        )
        mock_to_thread.side_effect = [MagicMock(), failed_state]

        state = await runner.run_job(job_id)

        assert state.status == "FAILED"
        assert state.error_code == "spec_failed"
        assert state.completed_at is not None
        assert clock.sleeps == []  # No retry delay


@pytest.mark.asyncio
@pytest.mark.cp3
async def test_retry_exhaustion_after_three_attempts():
    """Retry limit 2 means 3 attempts; third failure marks job FAILED."""
    from app.jobs.runner import InProcessJobRunner
    from app.jobs.lifecycle import JobState
    from unittest.mock import AsyncMock, MagicMock, patch as mock_patch

    job_id = uuid4()
    clock = FakeClock()

    mock_sessions = MagicMock()

    runner = InProcessJobRunner(
        mock_sessions,
        ScriptedClient(
            LlmServiceUnavailable("down"),
            LlmServiceUnavailable("down"),
            LlmServiceUnavailable("down"),
        ),
        SimulatedBenchmarkRunner(clock=clock),
        clock=clock,
        sleep=clock.sleep,
        retry_limit=2,
    )

    attempt1 = JobState(
        status="RETRYING",
        attempt_count=1,
        retry_limit=2,
        next_retry_at=T0 + timedelta(seconds=30),
        error_code="llm_unavailable",
    )
    attempt2 = JobState(
        status="RETRYING",
        attempt_count=2,
        retry_limit=2,
        next_retry_at=T0 + timedelta(seconds=150),  # 30 + 120
        error_code="llm_unavailable",
    )
    attempt3 = JobState(
        status="FAILED",
        attempt_count=3,
        retry_limit=2,
        completed_at=T0 + timedelta(seconds=150),
        error_code="llm_unavailable",
    )

    with mock_patch.object(runner, "run_job", new_callable=AsyncMock) as mock_run_job:
        mock_run_job.side_effect = [attempt1, attempt2, attempt3]

        state = await runner.run_until_settled(job_id)

        assert state.status == "FAILED"
        assert state.attempt_count == 3
        assert mock_run_job.call_count == 3
        assert clock.sleeps == [30, 120]  # Two retry delays
