"""Turn a k6 summary (--summary-export) into our metrics and the spec's correctness checks.

latencyP50/P95/P99: http_req_duration p(50)/p(95)/p(99), in milliseconds. throughput: http_reqs rate, requests
per second. errorRate: http_req_failed rate, 0-1. responseMatchesContract passes only when every response had the
status its request expects (the k6 script's one check).
"""

FIGURES = {
    "latencyP50": ("http_req_duration", "p(50)"),
    "latencyP95": ("http_req_duration", "p(95)"),
    "latencyP99": ("http_req_duration", "p(99)"),
    "throughput": ("http_reqs", "rate"),
    "errorRate": ("http_req_failed", "value"),
}


class NoRequests(Exception):
    """k6 finished without completing a single request, so there is nothing to measure."""


class MissingFigure(Exception):
    """The k6 summary lacks a figure a metric or check needs."""


def _figure(summary: dict, metric: str, key: str) -> float:
    try:
        return float(summary["metrics"][metric][key])
    except (KeyError, TypeError, ValueError):
        raise MissingFigure(f"the k6 summary has no {metric} {key}") from None


def summary_to_metrics(summary: dict, metrics: list[str]) -> dict[str, float]:
    """The spec's metrics, and only those, from one run's summary."""
    if not summary.get("metrics", {}).get("http_reqs", {}).get("count"):
        raise NoRequests()
    return {metric: _figure(summary, *FIGURES[metric]) for metric in metrics}


def correctness(gate: list[dict], summary: dict, tests_exit_code: int | None) -> list[dict]:
    """One check result per gate check, in the gate's order. No test command (None) fails testsPass."""
    results = []
    for check in gate:
        kind = check["type"]
        if kind == "testsPass":
            results.append({"type": kind, "passed": tests_exit_code == 0})
        elif kind == "maxErrorRate":
            observed = _figure(summary, "http_req_failed", "value")
            results.append({"type": kind, "passed": observed <= check["value"], "observed": observed})
        elif kind == "responseMatchesContract":
            checks = summary.get("metrics", {}).get("checks", {})
            results.append({"type": kind, "passed": checks.get("fails", 1) == 0 and checks.get("passes", 0) > 0})
        else:
            raise ValueError(f"unknown correctness check {kind!r}")
    return results
