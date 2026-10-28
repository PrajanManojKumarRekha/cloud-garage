"""Which recommendations may not share a sandbox. One rule, used by the plan check and the planner."""

from collections.abc import Sequence


def listed_pairs(recommendations: Sequence[dict], field: str) -> set[frozenset[int]]:
    """Unordered pairs of ranks named in `field` (conflictsWith or synergiesWith).

    The model lists a pair on one side only, so a pair exists if either
    recommendation names the other. A rank that is not in the list, or a
    recommendation's own rank, cannot form a pair and is ignored: those are the
    model's mistakes, caught by validate_recommendation_list before this runs.
    """
    present = {item["rank"] for item in recommendations}
    return {
        frozenset({item["rank"], other})
        for item in recommendations
        for other in item.get(field, [])
        if other in present and other != item["rank"]
    }


def conflict_pairs(recommendations: Sequence[dict]) -> set[frozenset[int]]:
    """Unordered pairs of ranks that must not be applied together."""
    return listed_pairs(recommendations, "conflictsWith")
