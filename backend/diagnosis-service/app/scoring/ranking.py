"""Weighted score and Pareto membership of the scored variants.

Score: each weighted metric's median is scaled across the scored variants so the
best is 1 and the worst is 0 (all equal: 1), then the weights, divided by their
sum, combine them. The score is shown for context; it does not pick the winner.

Pareto: a scored variant is in the set unless another scored variant is at least
as good on every spec metric and strictly better on one.
"""

from collections.abc import Sequence

from app.scoring.summary import METRIC_BETTER


def _better_or_equal(metric: str, left: float, right: float) -> bool:
    return left <= right if METRIC_BETTER[metric] == "min" else left >= right


def _scaled(metric: str, value: float, values: list[float]) -> float:
    low, high = min(values), max(values)
    if low == high:
        return 1.0
    share = (value - low) / (high - low)
    return 1.0 - share if METRIC_BETTER[metric] == "min" else share


def _dominates(spec: dict, left: dict, right: dict) -> bool:
    medians = [(metric, left["metrics"][metric]["median"], right["metrics"][metric]["median"])
               for metric in spec["metrics"]]
    return (all(_better_or_equal(metric, a, b) for metric, a, b in medians)
            and any(a != b for _, a, b in medians))


def score_and_rank(spec: dict, summaries: Sequence[dict]) -> list[dict]:
    """Return new summaries in the same order; scored ones gain `score` and `inParetoSet`."""
    scored = [summary for summary in summaries if summary["disposition"] == "scored"]
    weights = spec["weights"]
    total = sum(weights.values())
    columns = {metric: [summary["metrics"][metric]["median"] for summary in scored] for metric in weights}
    ranked = []
    for summary in summaries:
        if summary["disposition"] != "scored":
            ranked.append(dict(summary))
            continue
        score = sum(weight / total * _scaled(metric, summary["metrics"][metric]["median"], columns[metric])
                    for metric, weight in weights.items())
        in_pareto = not any(_dominates(spec, other, summary) for other in scored if other is not summary)
        ranked.append({**summary, "score": score, "inParetoSet": in_pareto})
    return ranked
