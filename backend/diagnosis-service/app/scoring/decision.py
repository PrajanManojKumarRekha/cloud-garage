"""Decide the outcome from the scored variants: one winner, a tie, or no valid variant.

Only the spec's primary metric decides. A variant's noise is the standard deviation
of that metric across its ok runs. Every scored variant whose median is within the
noise of the best (the larger of the two spreads, difference <= noise) ties with
it; if that leaves the best alone, it wins. The weighted score never changes the
decision. The baseline is an ordinary variant and can win.
"""

import math
from collections.abc import Sequence

VARIANT_ORDER = ("baseline", "sandboxA", "sandboxB", "solo")
NO_VALID = ("No variant could be scored: none had at least 3 good runs, passed the correctness gate "
            "and stayed within the spec's constraints, so there is no winner.")
BASELINE_WON = " No change beat the baseline."


def _ordered(summaries: Sequence[dict]) -> list[dict]:
    return sorted(summaries, key=lambda summary: VARIANT_ORDER.index(summary["variantId"]))


def decide(spec: dict, summaries: Sequence[dict]) -> tuple[dict, str]:
    """Return the DiagnosisResult `decision` and its plain-language explanation."""
    scored = [summary for summary in _ordered(summaries) if summary["disposition"] == "scored"]
    if not scored:
        return {"result": "noValidVariant", "variantIds": []}, NO_VALID
    metric = spec["primaryMetric"]["metric"]
    sign = 1 if spec["primaryMetric"]["direction"] == "min" else -1

    def median(summary: dict) -> float:
        return summary["metrics"][metric]["median"]

    def spread(summary: dict) -> float:
        return math.sqrt(summary["metrics"][metric]["variance"])

    best = min(scored, key=lambda summary: sign * median(summary))
    tied = [summary for summary in scored
            if abs(median(summary) - median(best)) <= max(spread(best), spread(summary))]
    if len(tied) > 1:
        ids = [summary["variantId"] for summary in tied]
        medians = ", ".join(f"{summary['variantId']} {median(summary):g}" for summary in tied)
        return {"result": "tie", "variantIds": ids}, (
            f"{', '.join(ids[:-1])} and {ids[-1]} tie on {metric}: their medians ({medians}) are within "
            f"the run-to-run spread of each other, so none is a clear winner.")
    winner = best["variantId"]
    rest = [summary for summary in scored if summary is not best]
    if rest:
        runner = min(rest, key=lambda summary: sign * median(summary))
        explanation = (f"{winner} wins on {metric}: median {median(best):g} against {runner['variantId']} "
                       f"{median(runner):g}, a gap larger than the run-to-run spread "
                       f"({max(spread(best), spread(runner)):g}).")
    else:
        explanation = (f"{winner} is the only variant that could be scored, so it wins on {metric} "
                       f"(median {median(best):g}).")
    if winner == "baseline":
        explanation += BASELINE_WON
    return {"result": "winner", "variantIds": [winner]}, explanation
