"""Builders for scoring tests: a valid spec, its locked form, and BenchmarkResult runs."""

from app.spec import LockedSpec, lock_spec

STARTED = "2026-10-29T10:00:00Z"
FINISHED = "2026-10-29T10:00:30Z"


def make_spec(**overrides) -> dict:
    spec = {
        "schemaVersion": "1.0",
        "name": "Checkout latency demo",
        "metrics": ["latencyP95", "throughput", "errorRate"],
        "primaryMetric": {"metric": "latencyP95", "direction": "min"},
        "weights": {"latencyP95": 3, "throughput": 2, "errorRate": 1},
        "constraints": [{"metric": "errorRate", "operator": "lt", "threshold": 0.01}],
        "correctnessGate": [{"type": "testsPass"}, {"type": "maxErrorRate", "value": 0.01}],
        "workload": {"durationSeconds": 30, "virtualUsers": 50},
        "runs": 3,
        "seed": 42,
        "unscored": [],
    }
    spec.update(overrides)
    return spec


def make_locked(spec: dict | None = None) -> LockedSpec:
    return lock_spec(spec if spec is not None else make_spec())


def make_run(
    variant_id: str,
    run_number: int,
    *,
    p95: float = 300.0,
    throughput: float = 100.0,
    error_rate: float = 0.002,
    tests_pass: bool = True,
    outcome: str = "ok",
    source: str = "simulated",
) -> dict:
    run = {
        "variantId": variant_id,
        "runNumber": run_number,
        "seed": 42 + run_number - 1,
        "source": source,
        "outcome": outcome,
        "startedAt": STARTED,
        "finishedAt": FINISHED,
    }
    if outcome == "ok":
        run["metrics"] = {"latencyP95": p95, "throughput": throughput, "errorRate": error_rate}
        run["correctness"] = [
            {"type": "testsPass", "passed": tests_pass},
            {"type": "maxErrorRate", "passed": True, "observed": error_rate},
        ]
    else:
        run["errorMessage"] = "crashed"
    return run


def all_runs(count: int = 3) -> list[dict]:
    """`count` ok runs for each of the four variants."""
    return [make_run(variant, number) for variant in ("baseline", "sandboxA", "sandboxB", "solo")
            for number in range(1, count + 1)]
