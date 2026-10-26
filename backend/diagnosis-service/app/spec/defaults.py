"""The spec offered when a goal is too vague to turn into one."""

import copy

# PLACEHOLDER VALUES: the team still has to confirm them.
# Chosen so far: p95 latency as the primary metric, 3 runs, and a correctness
# gate of testsPass plus a max error rate. The error-rate limit, workload,
# weights and seed below are stand-ins until the team decides.
_DEFAULT_SPEC = {
    "schemaVersion": "1.0",
    "name": "Default benchmark: p95 latency",
    "metrics": ["latencyP95"],
    "primaryMetric": {"metric": "latencyP95", "direction": "min"},
    "weights": {"latencyP95": 1},
    "constraints": [],
    "correctnessGate": [{"type": "testsPass"}, {"type": "maxErrorRate", "value": 0.01}],
    "workload": {"durationSeconds": 60, "virtualUsers": 10},
    "runs": 3,
    "seed": 0,
    "unscored": [],
}


def default_spec() -> dict:
    """Return a fresh copy of the default benchmark spec."""
    return copy.deepcopy(_DEFAULT_SPEC)
