"""A diagnosis that nothing benchmarked: an honest "not measured" result instead of numbers."""

import copy
from datetime import datetime, timezone

import pytest
from jsonschema import ValidationError

from app.scoring import NOT_MEASURED, not_measured_result
from app.spec import lock_spec
from app.spec.contracts import load_validator

SPEC = {
    "schemaVersion": "1.0", "name": "Checkout latency", "metrics": ["latencyP95", "errorRate"],
    "primaryMetric": {"metric": "latencyP95", "direction": "min"}, "weights": {"latencyP95": 1},
    "constraints": [], "correctnessGate": [{"type": "testsPass"}],
    "workload": {"durationSeconds": 30, "virtualUsers": 10}, "runs": 4, "seed": 1, "unscored": [],
}
LOCKED = lock_spec(SPEC, lambda: datetime(2026, 10, 29, 12, tzinfo=timezone.utc))
VALIDATOR = load_validator("diagnosis-result.schema.json")


def result() -> dict:
    return not_measured_result(LOCKED)


def test_the_result_says_nothing_was_measured():
    assert result() == {
        "specHash": LOCKED.spec_hash,
        "source": "none",
        "workloadKind": "synthetic",
        "runsPerVariant": 4,
        "variants": [{"variantId": variant, "disposition": "notMeasured", "runCount": 0}
                     for variant in ("baseline", "sandboxA", "sandboxB", "solo")],
        "decision": {"result": "notMeasured", "variantIds": []},
        "explanation": NOT_MEASURED,
    }


def test_the_explanation_says_the_gains_are_estimates():
    assert "not measured" in NOT_MEASURED
    assert "estimates" in NOT_MEASURED


def test_the_result_follows_the_contract():
    VALIDATOR.validate(result())


def test_each_call_returns_a_fresh_result():
    first = result()
    first["variants"][0]["runCount"] = 3

    assert result()["variants"][0]["runCount"] == 0


def change(edit) -> dict:
    raw = copy.deepcopy(result())
    edit(raw)
    return raw


@pytest.mark.parametrize("raw", [
    change(lambda r: r.update(decision={"result": "winner", "variantIds": ["baseline"]})),
    change(lambda r: r.update(decision={"result": "noValidVariant", "variantIds": []})),
    change(lambda r: r.update(decision={"result": "notMeasured", "variantIds": ["baseline"]})),
    change(lambda r: r.update(source="simulated")),
    change(lambda r: r["variants"][0].update(disposition="notBenchmarked", failedChecks=["testsPass"])),
    change(lambda r: r["variants"][0].update(runCount=3)),
    change(lambda r: r["variants"][0].update(metrics={"latencyP95": {"median": 1, "variance": 0}})),
    change(lambda r: r["variants"][0].update(failedChecks=["testsPass"])),
    change(lambda r: r["variants"][0].update(score=1)),
], ids=["winner", "noValidVariant", "picks a variant", "simulated source", "other disposition", "runs",
        "metrics", "failed checks", "score"])
def test_the_contract_refuses_a_mixed_or_measured_looking_result(raw):
    with pytest.raises(ValidationError):
        VALIDATOR.validate(raw)


def test_a_measured_result_cannot_claim_a_variant_was_not_measured():
    measured = {
        "specHash": LOCKED.spec_hash, "source": "simulated", "workloadKind": "synthetic", "runsPerVariant": 4,
        "variants": [{"variantId": "baseline", "disposition": "notMeasured", "runCount": 0}] + [
            {"variantId": variant, "disposition": "insufficientRuns", "runCount": 0}
            for variant in ("sandboxA", "sandboxB", "solo")],
        "decision": {"result": "noValidVariant", "variantIds": []},
        "explanation": "Nothing scored.",
    }

    with pytest.raises(ValidationError):
        VALIDATOR.validate(measured)
    measured["variants"][0]["disposition"] = "insufficientRuns"
    VALIDATOR.validate(measured)
