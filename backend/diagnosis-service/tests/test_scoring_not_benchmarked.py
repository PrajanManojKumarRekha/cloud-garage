"""Variants a sandbox could not run are reported with the reason, and the others are still scored."""

from datetime import datetime, timezone

import pytest

from app.scoring import ScoringInputInvalid, score_variants
from app.spec import lock_spec
from app.spec.contracts import load_validator
from app.spec.defaults import default_spec

LOCKED = lock_spec(default_spec(), lambda: datetime(2026, 10, 30, 12, tzinfo=timezone.utc))
RESULT = load_validator("diagnosis-result.schema.json")


def runs(variant: str, latency: float) -> list[dict]:
    # The default spec: 3 runs, seed 0, metric latencyP95, gate testsPass + maxErrorRate.
    return [{"variantId": variant, "runNumber": n, "seed": n - 1, "source": "sandbox", "outcome": "ok",
             "metrics": {"latencyP95": latency + n / 10},
             "correctness": [{"type": "testsPass", "passed": True},
                             {"type": "maxErrorRate", "passed": True, "observed": 0.0}],
             "startedAt": "2026-10-30T12:00:00Z", "finishedAt": "2026-10-30T12:00:30Z"} for n in (1, 2, 3)]


MEASURED = runs("baseline", 400) + runs("sandboxA", 150) + runs("solo", 300)


def test_a_variant_that_could_not_run_says_why_and_the_rest_are_scored():
    result = score_variants(LOCKED, MEASURED, not_benchmarked={"sandboxB": "buildFailed"})

    by_variant = {summary["variantId"]: summary for summary in result["variants"]}
    assert by_variant["sandboxB"] == {"variantId": "sandboxB", "disposition": "notBenchmarked", "runCount": 0,
                                      "notBenchmarkedReason": "buildFailed"}
    assert {by_variant[v]["disposition"] for v in ("baseline", "sandboxA", "solo")} == {"scored"}
    assert (result["source"], result["decision"]) == ("sandbox", {"result": "winner", "variantIds": ["sandboxA"]})
    RESULT.validate(result)


@pytest.mark.parametrize("not_benchmarked, runs_given, message", [
    ({"sandboxB": "tooSlow"}, MEASURED,
     "'tooSlow' is not one of: patchDidNotApply, buildFailed, sandboxFailed"),
    ({"sandboxA": "buildFailed"}, MEASURED, "sandboxA has benchmark runs, so it cannot have been left unrun"),
    ({"sandboxC": "buildFailed"}, MEASURED, "'sandboxC' is not a variant"),
], ids=["unknown reason", "has runs", "unknown variant"])
def test_a_reason_that_does_not_fit_is_refused(not_benchmarked, runs_given, message):
    with pytest.raises(ScoringInputInvalid) as raised:
        score_variants(LOCKED, runs_given, not_benchmarked=not_benchmarked)

    assert [(p.path, p.message) for p in raised.value.problems] == [
        (f"not_benchmarked.{next(iter(not_benchmarked))}", message)]


def test_a_variant_cannot_both_fail_the_gate_and_be_left_unrun():
    with pytest.raises(ScoringInputInvalid) as raised:
        score_variants(LOCKED, MEASURED, failed_before_run={"sandboxB": ["testsPass"]},
                       not_benchmarked={"sandboxB": "buildFailed"})

    assert ("not_benchmarked.sandboxB", "sandboxB already failed the gate before running") in [
        (p.path, p.message) for p in raised.value.problems]
