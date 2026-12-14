"""Check of a variant plan against the shared contract and the recommendations it splits."""

import pytest

from app.variants import validate_variant_plan

RANK_RULE = "every rank must be in exactly one variant"


def recommendation(rank: int, conflicts=()) -> dict:
    return {
        "rank": rank,
        "title": f"Fix number {rank}",
        "bottleneck": {"type": "database", "componentId": "11111111-1111-4111-8111-111111111111"},
        "rationale": "Queries run one at a time and the pool is exhausted.",
        "proposedChange": "Share a connection pool across requests.",
        "strategy": "pooling",
        "expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": 25},
        "synergiesWith": [],
        "conflictsWith": list(conflicts),
        "evidence": [],
    }


def recommendations(conflicts: dict[int, list[int]] | None = None) -> list[dict]:
    """Five recommendations in rank order; `conflicts` maps a rank to the ranks it lists, one way only."""
    listed = conflicts or {}
    return [recommendation(rank, listed.get(rank, [])) for rank in range(1, 6)]


def plan(baseline=(), sandbox_a=(1, 2), sandbox_b=(3, 4), solo=(5,)) -> list[dict]:
    return [
        {"id": "baseline", "recommendationRanks": list(baseline)},
        {"id": "sandboxA", "recommendationRanks": list(sandbox_a)},
        {"id": "sandboxB", "recommendationRanks": list(sandbox_b)},
        {"id": "solo", "recommendationRanks": list(solo)},
    ]


def problems_for(variants, recs) -> list[tuple[str, str]]:
    return [(problem.path, problem.message) for problem in validate_variant_plan(variants, recs)]


def test_a_valid_plan_has_no_problems():
    assert problems_for(plan(), recommendations({1: [3]})) == []


def test_a_plan_with_two_things_wrong_reports_both():
    # Rank 1 lists a conflict with 3 and 3 does not say it back, and A holds both.
    # Rank 2 is in both B and solo, so rank 5 is placed nowhere.
    variants = plan(sandbox_a=(1, 3), sandbox_b=(2, 4), solo=(2,))
    assert problems_for(variants, recommendations({1: [3]})) == [
        ("variants", f"rank 2 is in 2 variants; {RANK_RULE}"),
        ("variants", f"rank 5 is in no variant; {RANK_RULE}"),
        ("variants.sandboxA", "ranks 1 and 3 conflict and cannot share a variant"),
    ]


@pytest.mark.parametrize("lister, listed", [(1, 3), (3, 1)])
def test_a_conflict_listed_by_only_one_side_still_keeps_them_apart(lister, listed):
    variants = plan(sandbox_a=(1, 3), sandbox_b=(2, 4))
    assert problems_for(variants, recommendations({lister: [listed]})) == [
        ("variants.sandboxA", "ranks 1 and 3 conflict and cannot share a variant"),
    ]


def test_conflicting_ranks_in_different_variants_are_fine():
    variants = plan(sandbox_a=(1, 2), sandbox_b=(3, 4))
    assert problems_for(variants, recommendations({3: [1]})) == []


def test_a_rank_placed_twice_is_reported_with_the_rank_it_displaced():
    # Nothing conflicts and every variant is the right size. Rank 4 is in both B and solo, so rank 5 has no
    # place; five slots for five ranks means a repeat always leaves one out, so the two lines come together.
    variants = plan(sandbox_a=(1, 2), sandbox_b=(3, 4), solo=(4,))
    assert problems_for(variants, recommendations()) == [
        ("variants", f"rank 4 is in 2 variants; {RANK_RULE}"),
        ("variants", f"rank 5 is in no variant; {RANK_RULE}"),
    ]


def test_a_missing_variant_is_reported():
    variants = plan()[:3]
    assert problems_for(variants, recommendations()) == [
        ("variants", f"rank 5 is in no variant; {RANK_RULE}"),
        ("variants", "variant 'solo' is missing; the plan needs baseline, sandboxA, sandboxB and solo"),
    ]


def test_a_variant_of_the_wrong_size_is_reported_by_the_variant_schema():
    variants = plan(baseline=(5,), solo=(4,), sandbox_b=(3, 2), sandbox_a=(1, 5))
    assert ("variants[0].recommendationRanks", "must have at most 0 items") in problems_for(
        variants, recommendations()
    )
