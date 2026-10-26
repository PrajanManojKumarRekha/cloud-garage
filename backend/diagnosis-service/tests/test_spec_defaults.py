"""The default spec offered for vague goals."""

from datetime import datetime, timezone

from app.spec.defaults import default_spec
from app.spec.locking import lock_spec, verify_lock
from app.spec.validation import validate_spec


def test_default_spec_satisfies_the_contract():
    assert validate_spec(default_spec()) == []


def test_default_spec_uses_the_agreed_choices():
    spec = default_spec()

    assert spec["primaryMetric"] == {"metric": "latencyP95", "direction": "min"}
    assert spec["runs"] == 3
    gate_types = [check["type"] for check in spec["correctnessGate"]]
    assert gate_types == ["testsPass", "maxErrorRate"]


def test_each_call_returns_an_independent_copy():
    first = default_spec()
    first["weights"]["latencyP95"] = 99
    first["correctnessGate"].clear()

    second = default_spec()

    assert second["weights"]["latencyP95"] == 1
    assert len(second["correctnessGate"]) == 2


def test_default_spec_can_be_locked():
    locked = lock_spec(default_spec(), lambda: datetime(2026, 10, 25, 12, 0, 0, tzinfo=timezone.utc))

    verify_lock(locked)
    assert locked.spec == default_spec()
