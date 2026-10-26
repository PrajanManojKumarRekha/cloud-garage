"""Locking a confirmed benchmark spec."""

import copy
import re
from datetime import datetime, timedelta, timezone

import pytest

from app.spec.contracts import load_validator
from app.spec.locking import LockedSpec, SpecHashMismatch, lock_spec, verify_lock
from app.spec.validation import SpecValidationError

SPEC = {
    "schemaVersion": "1.0",
    "name": "Checkout latency",
    "metrics": ["latencyP95", "errorRate"],
    "primaryMetric": {"metric": "latencyP95", "direction": "min"},
    "weights": {"latencyP95": 1, "errorRate": 0.5},
    "constraints": [{"metric": "errorRate", "operator": "lt", "threshold": 0.01}],
    "correctnessGate": [{"type": "testsPass"}, {"type": "maxErrorRate", "value": 0.01}],
    "workload": {"durationSeconds": 60, "virtualUsers": 10},
    "runs": 3,
    "seed": 0,
    "unscored": [],
}

# The RFC 8785 form of SPEC, written by hand (keys sorted, no whitespace, 0.5 and 1
# as plain numbers) and confirmed against a separate canonicalizer (Node) and the
# rfc8785 library. Its SHA-256 below came from `shasum -a 256` and `openssl dgst`,
# not from this project's code.
CANONICAL_SPEC = (
    '{"constraints":[{"metric":"errorRate","operator":"lt","threshold":0.01}],'
    '"correctnessGate":[{"type":"testsPass"},{"type":"maxErrorRate","value":0.01}],'
    '"metrics":["latencyP95","errorRate"],"name":"Checkout latency",'
    '"primaryMetric":{"direction":"min","metric":"latencyP95"},"runs":3,'
    '"schemaVersion":"1.0","seed":0,"unscored":[],'
    '"weights":{"errorRate":0.5,"latencyP95":1},'
    '"workload":{"durationSeconds":60,"virtualUsers":10}}'
)
CANONICAL_SPEC_SHA256 = "sha256:0cd33300650d5c0af9c8d1f61d6ee0a1cfd0ae91853200745ba71640c187c1f2"


def fixed_clock() -> datetime:
    return datetime(2026, 10, 25, 12, 0, 0, tzinfo=timezone.utc)


def test_spec_hash_matches_a_hash_computed_outside_the_code():
    locked = lock_spec(SPEC, fixed_clock)

    assert locked.spec_hash == CANONICAL_SPEC_SHA256


def test_key_order_does_not_change_the_hash():
    reordered = dict(reversed(list(SPEC.items())))

    assert list(reordered) != list(SPEC)
    assert lock_spec(reordered, fixed_clock).spec_hash == CANONICAL_SPEC_SHA256


def test_one_and_one_point_zero_hash_the_same():
    spec = {**SPEC, "weights": {"latencyP95": 1.0, "errorRate": 0.5}}

    assert lock_spec(spec, fixed_clock).spec_hash == CANONICAL_SPEC_SHA256


def test_lock_time_is_not_part_of_the_hash():
    later = lambda: fixed_clock() + timedelta(days=1)  # noqa: E731

    first = lock_spec(SPEC, fixed_clock)
    second = lock_spec(SPEC, later)

    assert first.spec_hash == second.spec_hash
    assert first.locked_at != second.locked_at


def test_lock_time_is_utc_with_a_trailing_z():
    locked = lock_spec(SPEC, fixed_clock)

    assert locked.locked_at == "2026-10-25T12:00:00Z"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", locked.locked_at)


def test_lock_time_from_another_timezone_is_converted_to_utc():
    india = timezone(timedelta(hours=5, minutes=30))

    locked = lock_spec(SPEC, lambda: datetime(2026, 10, 25, 17, 30, 0, tzinfo=india))

    assert locked.locked_at == "2026-10-25T12:00:00Z"


def test_clock_without_a_timezone_is_rejected():
    with pytest.raises(ValueError, match="timezone"):
        lock_spec(SPEC, lambda: datetime(2026, 10, 25, 12, 0, 0))


def test_editing_the_original_dict_does_not_change_the_locked_spec():
    spec = copy.deepcopy(SPEC)
    locked = lock_spec(spec, fixed_clock)

    spec["weights"]["latencyP95"] = 99
    spec["metrics"].append("throughput")

    assert locked.spec == SPEC
    assert locked.spec_hash == CANONICAL_SPEC_SHA256


def test_invalid_spec_is_refused():
    with pytest.raises(SpecValidationError) as raised:
        lock_spec({**SPEC, "runs": 2}, fixed_clock)

    assert [problem.path for problem in raised.value.problems] == ["runs"]


def test_locked_record_matches_the_locked_spec_schema():
    record = lock_spec(SPEC, fixed_clock).to_dict()

    assert list(load_validator("locked-benchmark-spec.schema.json").iter_errors(record)) == []
    assert record == {"spec": SPEC, "specHash": CANONICAL_SPEC_SHA256, "lockedAt": "2026-10-25T12:00:00Z"}


def test_locked_record_survives_a_round_trip_through_json_form():
    locked = lock_spec(SPEC, fixed_clock)

    assert LockedSpec.from_dict(locked.to_dict()) == locked


def test_untouched_record_verifies():
    verify_lock(lock_spec(SPEC, fixed_clock))


def test_verify_fails_clearly_when_the_spec_was_edited():
    record = lock_spec(SPEC, fixed_clock).to_dict()
    record["spec"]["weights"]["latencyP95"] = 99

    with pytest.raises(SpecHashMismatch) as raised:
        verify_lock(LockedSpec.from_dict(record))

    text = str(raised.value)
    assert "edited after it was locked" in text
    assert CANONICAL_SPEC_SHA256 in text


def test_verify_fails_when_a_locked_spec_is_changed_in_place():
    locked = lock_spec(SPEC, fixed_clock)
    locked.spec["seed"] = 7

    with pytest.raises(SpecHashMismatch):
        verify_lock(locked)
