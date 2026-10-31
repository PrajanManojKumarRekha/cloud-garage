"""Summarise one variant's benchmark runs as a DiagnosisResult variant summary.

The disposition is decided in this order (the contract checks insufficient runs
first, since constraints cannot be judged without them):

1. notBenchmarked: it failed the gate before any benchmark ran, or a sandbox could not run it (with the reason).
2. insufficientRuns: fewer than 3 runs finished with outcome ok.
3. failedCorrectness: any ok run failed any gate check.
4. violatedConstraint: a median breaks one of the spec's constraints.
5. scored: everything else.

Median and sample variance are taken across the ok runs only.
"""

import operator
import statistics
from collections.abc import Sequence

MIN_OK_RUNS = 3

METRIC_BETTER: dict[str, str] = {
    "latencyP50": "min",
    "latencyP95": "min",
    "latencyP99": "min",
    "errorRate": "min",
    "throughput": "max",
}

_OPERATORS = {"lt": operator.lt, "lte": operator.le, "gt": operator.gt, "gte": operator.ge}


def _gate_order(spec: dict, failed: set[str]) -> list[str]:
    """The failed check types in the order the spec's gate lists them, each once."""
    ordered: list[str] = []
    for check in spec["correctnessGate"]:
        if check["type"] in failed and check["type"] not in ordered:
            ordered.append(check["type"])
    return ordered


def _metric_stats(spec: dict, ok_runs: list[dict]) -> dict[str, dict]:
    stats = {}
    for name in spec["metrics"]:
        values = [run["metrics"][name] for run in ok_runs]
        stats[name] = {"median": statistics.median(values), "variance": statistics.variance(values)}
    return stats


def summarize_variant(
    spec: dict, variant_id: str, runs: Sequence[dict], failed_before_run: Sequence[str] = (),
    not_benchmarked_reason: str | None = None,
) -> dict:
    """Return the variant summary without `score` or `inParetoSet`; those need every variant.

    `runs` are this variant's records only and must already have passed check_runs.
    `failed_before_run` are gate checks it failed before any benchmark ran.
    """
    if not_benchmarked_reason:
        return {"variantId": variant_id, "disposition": "notBenchmarked", "runCount": 0,
                "notBenchmarkedReason": not_benchmarked_reason}
    if failed_before_run:
        return {"variantId": variant_id, "disposition": "notBenchmarked", "runCount": 0,
                "failedChecks": _gate_order(spec, set(failed_before_run))}
    ok_runs = [run for run in runs if run["outcome"] == "ok"]
    summary = {"variantId": variant_id, "runCount": len(ok_runs)}
    if len(ok_runs) < MIN_OK_RUNS:
        return {**summary, "disposition": "insufficientRuns"}
    failed = {check["type"] for run in ok_runs for check in run["correctness"] if not check["passed"]}
    if failed:
        return {**summary, "disposition": "failedCorrectness", "failedChecks": _gate_order(spec, failed)}
    metrics = _metric_stats(spec, ok_runs)
    violated = [
        {**constraint, "observed": metrics[constraint["metric"]]["median"]}
        for constraint in spec["constraints"]
        if not _OPERATORS[constraint["operator"]](metrics[constraint["metric"]]["median"], constraint["threshold"])
    ]
    if violated:
        return {**summary, "disposition": "violatedConstraint", "violatedConstraints": violated, "metrics": metrics}
    return {**summary, "disposition": "scored", "metrics": metrics}
