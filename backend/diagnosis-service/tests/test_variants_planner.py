"""The variant planner: which rank is solo and how the other four are split into two sandboxes.

Preference order, after the hard rule that conflicting ranks never share a variant:
rank 1 is solo if the rest can still be split; then A and B use different strategy mixes; then pairs that list
each other as synergies; then the lowest ranks win, with the lowest rank in sandboxA.
"""

import copy
import json
import random
from dataclasses import fields
from itertools import combinations

import pytest

from app.spec.contracts import check_contracts_dir, load_validator
from app.variants import VariantPlan, VariantPlanFailed, plan_variants, validate_variant_plan

NO_SPLIT = "no split into two pairs and a solo keeps every conflicting pair apart"
NOT_FIVE = ("recommendations", "needs exactly five recommendations, using each rank from 1 to 5 once")


def recommendations(strategies=None, synergies=None, conflicts=None) -> list[dict]:
    """Five recommendations in rank order. Each argument maps a rank to a value; the lists are one way only."""
    strategies, synergies, conflicts = strategies or {}, synergies or {}, conflicts or {}
    return [
        {
            "rank": rank,
            "title": f"Fix number {rank}",
            "bottleneck": {"type": "database", "componentId": "11111111-1111-4111-8111-111111111111"},
            "rationale": "Queries run one at a time and the pool is exhausted.",
            "proposedChange": "Share a connection pool across requests.",
            "strategy": strategies.get(rank, "caching"),
            "expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": 25},
            "synergiesWith": list(synergies.get(rank, [])),
            "conflictsWith": list(conflicts.get(rank, [])),
            "evidence": [],
        }
        for rank in range(1, 6)
    ]


def split(recs: list[dict]) -> dict[str, list[int]]:
    return {variant["id"]: variant["recommendationRanks"] for variant in plan_variants(recs).variants}


MIXED = {2: "caching", 3: "async", 4: "caching", 5: "async"}


def test_a_plan_is_the_four_variants_in_a_fixed_order_with_an_empty_baseline():
    plan = plan_variants(recommendations())
    assert [variant["id"] for variant in plan.variants] == ["baseline", "sandboxA", "sandboxB", "solo"]
    assert plan.variants[0]["recommendationRanks"] == []


def test_with_nothing_to_decide_rank_1_is_solo_and_the_lowest_ranks_pair_first():
    assert split(recommendations()) == {"baseline": [], "sandboxA": [2, 3], "sandboxB": [4, 5], "solo": [1]}


def test_a_and_b_prefer_different_strategy_mixes():
    # (2,3 | 4,5) would give both sandboxes caching and async; (2,4 | 3,5) gives A caching only and B async only.
    assert split(recommendations(strategies=MIXED)) == {
        "baseline": [], "sandboxA": [2, 4], "sandboxB": [3, 5], "solo": [1],
    }


@pytest.mark.parametrize("lister, listed", [(3, 5), (5, 3)])
def test_ranks_that_list_each_other_as_synergies_are_paired_whichever_side_says_so(lister, listed):
    recs = recommendations(synergies={lister: [listed]})
    assert split(recs) == {"baseline": [], "sandboxA": [2, 4], "sandboxB": [3, 5], "solo": [1]}


def test_strategy_mix_outranks_synergy():
    # Synergy alone would keep 2 and 3 together; the strategy mix says to separate them.
    recs = recommendations(strategies=MIXED, synergies={2: [3]})
    assert split(recs) == {"baseline": [], "sandboxA": [2, 4], "sandboxB": [3, 5], "solo": [1]}


@pytest.mark.parametrize("lister, listed", [(2, 3), (3, 2)])
def test_conflicting_ranks_never_share_a_variant_whichever_side_says_so(lister, listed):
    recs = recommendations(conflicts={lister: [listed]})
    assert split(recs) == {"baseline": [], "sandboxA": [2, 4], "sandboxB": [3, 5], "solo": [1]}


def test_a_conflict_outranks_the_strategy_preference():
    # Strategy alone would put 2 and 3 (caching) in A and 4 and 5 (async) in B.
    strategies = {2: "caching", 3: "caching", 4: "async", 5: "async"}
    recs = recommendations(strategies=strategies, conflicts={2: [3]})
    assert split(recs) == {"baseline": [], "sandboxA": [2, 4], "sandboxB": [3, 5], "solo": [1]}


def test_solo_moves_off_rank_1_when_keeping_it_would_leave_a_rank_nobody_can_pair_with():
    # Rank 2 conflicts with 3, 4 and 5, so it can only be solo.
    recs = recommendations(conflicts={2: [3, 4, 5]})
    assert split(recs) == {"baseline": [], "sandboxA": [1, 3], "sandboxB": [4, 5], "solo": [2]}


def test_rank_1_stays_solo_when_it_conflicts_with_everything_else():
    # Alone in its sandbox it has nothing to conflict with, and the other four split as usual.
    recs = recommendations(conflicts={1: [2, 3, 4, 5]})
    assert split(recs) == {"baseline": [], "sandboxA": [2, 3], "sandboxB": [4, 5], "solo": [1]}


def test_solo_stays_rank_1_even_when_another_solo_would_give_a_better_strategy_mix():
    # With rank 2 solo, (1,3 | 4,5) would give A async and caching and B caching only. Rank 1 solo wins anyway.
    recs = recommendations(strategies={1: "async"})
    assert split(recs) == {"baseline": [], "sandboxA": [2, 3], "sandboxB": [4, 5], "solo": [1]}


@pytest.mark.parametrize(
    "conflicts, colliding",
    [
        # Ranks 2 and 3 each conflict with everything else, so both would have to be solo.
        ({2: [1, 3, 4, 5], 3: [1, 4, 5]}, "1 and 2, 1 and 3, 2 and 3, 2 and 4, 2 and 5, 3 and 4, 3 and 5"),
        # Ranks 1 and 2 each conflict with everything else.
        ({1: [2, 3, 4, 5], 2: [3, 4, 5]}, "1 and 2, 1 and 3, 1 and 4, 1 and 5, 2 and 3, 2 and 4, 2 and 5"),
    ],
)
def test_no_valid_split_raises_naming_the_ranks_that_conflict(conflicts, colliding):
    with pytest.raises(VariantPlanFailed) as caught:
        plan_variants(recommendations(conflicts=conflicts))
    expected = ("recommendations", f"{NO_SPLIT}; these ranks conflict: {colliding}")
    assert [(problem.path, problem.message) for problem in caught.value.problems] == [expected]
    assert expected[1] in str(caught.value)


@pytest.mark.parametrize(
    "recs",
    [recommendations()[:4], recommendations() + [recommendations()[0]], recommendations()[:4] + recommendations()[:1]],
    ids=["four", "six", "rank 1 twice and 5 missing"],
)
def test_input_that_is_not_five_ranked_recommendations_is_refused(recs):
    with pytest.raises(VariantPlanFailed) as caught:
        plan_variants(recs)
    assert [(problem.path, problem.message) for problem in caught.value.problems] == [NOT_FIVE]


def test_the_order_the_recommendations_arrive_in_does_not_change_the_plan():
    recs = recommendations(strategies=MIXED, synergies={2: [3]}, conflicts={4: [5]})
    shuffled = recs[:]
    random.Random(7).shuffle(shuffled)
    assert plan_variants(shuffled) == plan_variants(recs)


def test_the_recommendations_are_not_changed():
    recs = recommendations(strategies=MIXED, conflicts={2: [3]})
    before = copy.deepcopy(recs)
    plan_variants(recs)
    assert recs == before


SCENARIOS = [
    {},
    {"strategies": MIXED},
    {"synergies": {3: [5]}},
    {"conflicts": {2: [3]}},
    {"conflicts": {2: [3, 4, 5]}},
    {"conflicts": {1: [2, 3], 4: [5]}},
    {"strategies": MIXED, "synergies": {2: [3]}, "conflicts": {2: [4]}},
]


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_every_plan_passes_the_plan_check(scenario):
    recs = recommendations(**scenario)
    assert validate_variant_plan(plan_variants(recs).variants, recs) == []


PAIRS = list(combinations(range(1, 6), 2))


def has_valid_split(conflicts: set[frozenset[int]]) -> bool:
    """Tries all 15 ways on its own, without the planner: a solo rank, then one of three ways to pair the rest."""
    for solo in range(1, 6):
        a, b, c, d = (rank for rank in range(1, 6) if rank != solo)
        for first, second in (((a, b), (c, d)), ((a, c), (b, d)), ((a, d), (b, c))):
            if frozenset(first) not in conflicts and frozenset(second) not in conflicts:
                return True
    return False


def test_for_every_possible_set_of_conflicts_a_plan_is_exactly_four_schema_valid_variants_or_it_raises():
    """All 1024 sets of conflicting pairs. The output is the variant schema's format and nothing machine specific."""
    validator = load_validator("variant.schema.json", check_contracts_dir())
    for mask in range(2 ** len(PAIRS)):
        conflicting = {frozenset(pair) for index, pair in enumerate(PAIRS) if mask >> index & 1}
        listed: dict[int, list[int]] = {}
        for low, high in sorted(tuple(sorted(pair)) for pair in conflicting):
            listed.setdefault(low, []).append(high)
        recs = recommendations(strategies=MIXED, synergies={2: [3]}, conflicts=listed)
        where = f"conflicts {sorted(tuple(sorted(pair)) for pair in conflicting)}"

        if not has_valid_split(conflicting):
            with pytest.raises(VariantPlanFailed):
                plan_variants(recs)
            continue
        plan = plan_variants(recs)
        assert [field.name for field in fields(plan)] == ["variants"], where
        assert [variant["id"] for variant in plan.variants] == ["baseline", "sandboxA", "sandboxB", "solo"], where
        for variant in plan.variants:
            assert set(variant) == {"id", "recommendationRanks"}, where
            assert validator.is_valid(variant), where
            assert all(type(rank) is int for rank in variant["recommendationRanks"]), where
            assert not any(frozenset(pair) in conflicting for pair in combinations(variant["recommendationRanks"], 2)), where
        assert sorted(rank for variant in plan.variants for rank in variant["recommendationRanks"]) == [1, 2, 3, 4, 5]
        assert json.loads(json.dumps(plan.variants)) == plan.variants, where


def test_the_planner_is_part_of_the_variants_package():
    assert isinstance(plan_variants(recommendations()), VariantPlan)
