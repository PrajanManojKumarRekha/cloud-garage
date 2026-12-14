"""The one rule for which recommendations may not share a sandbox, used by the plan check and the planner."""

from app.variants import conflict_pairs


def recommendation(rank: int, conflicts=()) -> dict:
    return {"rank": rank, "conflictsWith": list(conflicts)}


def test_no_conflicts_gives_no_pairs():
    assert conflict_pairs([recommendation(rank) for rank in range(1, 6)]) == set()


def test_a_conflict_listed_one_way_counts_both_ways():
    recs = [recommendation(1, [3]), recommendation(2), recommendation(3)]
    assert conflict_pairs(recs) == {frozenset({1, 3})}


def test_a_conflict_listed_both_ways_is_one_pair():
    recs = [recommendation(1, [3]), recommendation(3, [1])]
    assert conflict_pairs(recs) == {frozenset({1, 3})}


def test_a_conflict_with_a_rank_that_is_not_in_the_list_is_ignored():
    # The model's mistake, caught earlier by validate_recommendation_list. It cannot make a pair here.
    recs = [recommendation(1, [9]), recommendation(2)]
    assert conflict_pairs(recs) == set()
