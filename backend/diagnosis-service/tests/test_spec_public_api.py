"""What the rest of the service can import from app.spec, and the default clock."""

import importlib
import json
from datetime import datetime, timedelta, timezone

import pytest

from app.llm.mock import MockLlmClient
from app.spec.compiler import compile_spec
from app.spec.locking import lock_spec, utc_now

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

PUBLIC_NAMES = [
    "compile_spec",
    "CompileResult",
    "SpecCompilationFailed",
    "GoalTooLong",
    "lock_spec",
    "verify_lock",
    "LockedSpec",
    "SpecHashMismatch",
    "validate_spec",
    "require_valid_spec",
    "SpecValidationError",
    "SpecProblem",
    "default_spec",
    "utc_now",
]


def seconds_from_now(moment: datetime) -> float:
    return abs((datetime.now(timezone.utc) - moment).total_seconds())


def test_utc_now_is_an_aware_utc_time():
    moment = utc_now()

    assert moment.utcoffset() == timedelta(0)
    assert seconds_from_now(moment) < 5


def test_lock_spec_uses_the_current_time_when_no_clock_is_given():
    locked = lock_spec(SPEC)

    locked_at = datetime.strptime(locked.locked_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    assert seconds_from_now(locked_at) < 5


@pytest.mark.asyncio
async def test_compile_spec_uses_the_current_time_when_no_clock_is_given():
    result = await compile_spec("make checkout faster", MockLlmClient(json.dumps(SPEC)))

    locked_at = datetime.strptime(result.locked.locked_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    assert seconds_from_now(locked_at) < 5


def test_a_clock_passed_in_still_wins():
    fixed = datetime(2026, 10, 25, 12, 0, 0, tzinfo=timezone.utc)

    assert lock_spec(SPEC, lambda: fixed).locked_at == "2026-10-25T12:00:00Z"


@pytest.mark.parametrize("name", PUBLIC_NAMES)
def test_public_names_are_importable_from_the_package(name):
    package = importlib.import_module("app.spec")

    assert hasattr(package, name)
    assert name in package.__all__
