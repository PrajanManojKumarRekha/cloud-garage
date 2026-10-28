"""Split five ranked recommendations into the sandboxes that are benchmarked.

Conflicting recommendations never share a variant. Within that, the plan is chosen in this order:

1. Rank 1 is solo; if the other four cannot then be split, the next-lowest rank that works.
2. The two sandboxes use different strategy mixes.
3. More pairs that list each other as synergies.
4. The lowest ranks, with the pair holding the lowest rank in sandboxA.

Nothing here is random, and the order the recommendations arrive in does not matter.
"""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from app.spec.validation import SpecProblem
from app.variants.conflicts import conflict_pairs, listed_pairs

RANKS = (1, 2, 3, 4, 5)
NOT_FIVE = "needs exactly five recommendations, using each rank from 1 to 5 once"
NO_SPLIT = "no split into two pairs and a solo keeps every conflicting pair apart"


@dataclass(frozen=True)
class VariantPlan:
    """The four variants in the order baseline, sandboxA, sandboxB, solo, each shaped like variant.schema.json."""

    variants: list[dict]


class VariantPlanFailed(Exception):
    """Raised when the recommendations cannot be split into a valid plan."""

    def __init__(self, problems: list[SpecProblem]) -> None:
        self.problems = problems
        lines = [f"- {problem.path}: {problem.message}" for problem in problems]
        super().__init__("No valid plan of variants. Problems:\n" + "\n".join(lines))


def _splits(rest: list[int], conflicts: set[frozenset[int]]) -> Iterator[tuple[tuple[int, ...], tuple[int, ...]]]:
    """Ways to split four ranks into two pairs with no conflict inside either; the first pair holds the lowest rank."""
    first, *others = rest
    for partner in others:
        pair_a = (first, partner)
        pair_b = tuple(rank for rank in others if rank != partner)
        if frozenset(pair_a) not in conflicts and frozenset(pair_b) not in conflicts:
            yield pair_a, pair_b


def plan_variants(recommendations: Sequence[dict]) -> VariantPlan:
    """Choose which rank is solo and how the other four are split, or raise VariantPlanFailed.

    `recommendations` must already be a valid list (see validate_recommendation_list); only the ranks
    are checked here. The list is read, not changed.
    """
    if sorted(item["rank"] for item in recommendations) != list(RANKS):
        raise VariantPlanFailed([SpecProblem("recommendations", NOT_FIVE)])
    strategies = {item["rank"]: item.get("strategy") for item in recommendations}
    conflicts = conflict_pairs(recommendations)
    synergies = listed_pairs(recommendations, "synergiesWith")

    def preference(split: tuple[tuple[int, ...], tuple[int, ...]]) -> tuple:
        pair_a, pair_b = split
        mixes_differ = {strategies[rank] for rank in pair_a} != {strategies[rank] for rank in pair_b}
        synergy_pairs = (frozenset(pair_a) in synergies) + (frozenset(pair_b) in synergies)
        return (not mixes_differ, -synergy_pairs, pair_a, pair_b)

    for solo in RANKS:
        splits = list(_splits([rank for rank in RANKS if rank != solo], conflicts))
        if splits:
            pair_a, pair_b = min(splits, key=preference)
            return VariantPlan(
                variants=[
                    {"id": "baseline", "recommendationRanks": []},
                    {"id": "sandboxA", "recommendationRanks": list(pair_a)},
                    {"id": "sandboxB", "recommendationRanks": list(pair_b)},
                    {"id": "solo", "recommendationRanks": [solo]},
                ]
            )
    colliding = ", ".join(f"{low} and {high}" for low, high in sorted(tuple(sorted(pair)) for pair in conflicts))
    raise VariantPlanFailed([SpecProblem("recommendations", f"{NO_SPLIT}; these ranks conflict: {colliding}")])
