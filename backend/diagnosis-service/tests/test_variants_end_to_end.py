"""From a model reply to a checked plan: generate_recommendations, then plan_variants, then validate_variant_plan.

The reply comes from a fake client, so no model or key is involved.
"""

import json

import pytest

from app.llm.mock import MockLlmClient
from app.recommendations import Component, ProjectContext, generate_recommendations
from app.spec import lock_spec
from app.variants import VariantPlanFailed, plan_variants, validate_variant_plan

COMPONENT_A = "11111111-1111-4111-8111-111111111111"
COMPONENT_B = "22222222-2222-4222-8222-222222222222"

SPEC = {
    "schemaVersion": "1.0",
    "name": "Checkout latency",
    "metrics": ["latencyP95"],
    "primaryMetric": {"metric": "latencyP95", "direction": "min"},
    "weights": {"latencyP95": 1},
    "constraints": [],
    "correctnessGate": [{"type": "testsPass"}],
    "workload": {"durationSeconds": 60, "virtualUsers": 10},
    "runs": 3,
    "seed": 0,
    "unscored": [],
}
PROJECT = ProjectContext(
    goal="make checkout faster",
    repo_summary="A small shop.",
    files=[],
    components=[Component(COMPONENT_A, "checkout-db"), Component(COMPONENT_B, "cart-api")],
)
LOCKED = lock_spec(SPEC)

STRATEGIES = {1: "caching", 2: "pooling", 3: "async", 4: "pooling", 5: "async"}


def reply(conflicts=None, synergies=None) -> str:
    """A model reply: five ranked recommendations; `conflicts` and `synergies` map a rank to the ranks it lists."""
    conflicts, synergies = conflicts or {}, synergies or {}
    return json.dumps(
        {
            "recommendations": [
                {
                    "rank": rank,
                    "title": f"Fix number {rank}",
                    "bottleneck": {"type": "database", "componentId": COMPONENT_A if rank % 2 else COMPONENT_B},
                    "rationale": "Queries run one at a time and the pool is exhausted.",
                    "proposedChange": "Share a connection pool across requests.",
                    "strategy": STRATEGIES[rank],
                    "expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": 30 - 4 * rank},
                    "synergiesWith": synergies.get(rank, []),
                    "conflictsWith": conflicts.get(rank, []),
                    "evidence": [],
                }
                for rank in range(1, 6)
            ]
        }
    )


@pytest.mark.asyncio
async def test_a_generated_list_becomes_a_plan_that_passes_the_plan_check():
    # Rank 4 lists a conflict with 2 and rank 2 does not say it back. Without it, 2 and 4 would share a sandbox
    # (different strategy mixes); 3 and 5 list each other as synergies, but the conflict outranks that.
    text = reply(conflicts={4: [2]}, synergies={3: [5]})
    result = await generate_recommendations(LOCKED, PROJECT, MockLlmClient(text))

    plan = plan_variants(result.recommendations)

    assert plan.variants == [
        {"id": "baseline", "recommendationRanks": []},
        {"id": "sandboxA", "recommendationRanks": [2, 3]},
        {"id": "sandboxB", "recommendationRanks": [4, 5]},
        {"id": "solo", "recommendationRanks": [1]},
    ]
    assert validate_variant_plan(plan.variants, result.recommendations) == []


@pytest.mark.asyncio
async def test_the_plan_is_plain_json_that_survives_being_sent_on():
    result = await generate_recommendations(LOCKED, PROJECT, MockLlmClient(reply()))

    plan = plan_variants(result.recommendations)

    assert json.loads(json.dumps(plan.variants)) == plan.variants
    assert all(set(variant) == {"id", "recommendationRanks"} for variant in plan.variants)


@pytest.mark.asyncio
async def test_a_plan_made_for_a_different_list_is_caught_by_the_plan_check():
    """The check is independent of the planner: a plan that ignores a conflict in this list is refused."""
    result = await generate_recommendations(LOCKED, PROJECT, MockLlmClient(reply(conflicts={2: [4]})))
    plan_for_no_conflicts = plan_variants(json.loads(reply())["recommendations"])

    problems = validate_variant_plan(plan_for_no_conflicts.variants, result.recommendations)

    assert [(problem.path, problem.message) for problem in problems] == [
        ("variants.sandboxA", "ranks 2 and 4 conflict and cannot share a variant")
    ]


@pytest.mark.asyncio
async def test_a_valid_list_with_no_possible_split_fails_in_the_planner_and_names_the_ranks():
    # Ranks 2 and 3 each conflict with every other rank, so both would have to be solo.
    text = reply(conflicts={2: [1, 3, 4, 5], 3: [1, 4, 5]})
    result = await generate_recommendations(LOCKED, PROJECT, MockLlmClient(text))

    with pytest.raises(VariantPlanFailed) as caught:
        plan_variants(result.recommendations)

    assert "1 and 2, 1 and 3, 2 and 3, 2 and 4, 2 and 5, 3 and 4, 3 and 5" in str(caught.value)
