"""compile_spec through the real fallback client, with two fake providers behind it."""

import json
from datetime import datetime, timezone

import pytest

from app.llm.client import LlmClient
from app.llm.fallback import FallbackLlmClient, LlmServiceUnavailable
from app.spec.compiler import SpecCompilationFailed, compile_spec

GOOD = {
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
GOOD_REPLY = json.dumps(GOOD)
TOO_FEW_RUNS = json.dumps({**GOOD, "runs": 2})
GOAL = "make checkout faster under load"


def clock() -> datetime:
    return datetime(2026, 10, 25, 12, 0, 0, tzinfo=timezone.utc)


class FakeProvider(LlmClient):
    """Replies in order, then repeats the last; an Exception in the script is raised."""

    def __init__(self, name: str, *script: str | Exception) -> None:
        self.provider_name = name
        self._script = list(script)
        self.call_count = 0

    async def complete(self, prompt: str) -> str:
        self.call_count += 1
        step = self._script.pop(0) if len(self._script) > 1 else self._script[0]
        if isinstance(step, Exception):
            raise step
        return step


def fallback(primary: FakeProvider, secondary: FakeProvider) -> FallbackLlmClient:
    return FallbackLlmClient(primary=primary, secondary=secondary, timeout_per_provider=5, timeout_overall=10)


@pytest.mark.asyncio
async def test_secondary_provider_supplies_the_spec_when_the_primary_is_down():
    gemini = FakeProvider("gemini", ConnectionError("connection refused"))
    openai = FakeProvider("openai", GOOD_REPLY)
    client = fallback(gemini, openai)

    result = await compile_spec(GOAL, client, clock)

    assert result.locked.spec == GOOD
    assert (result.is_default, result.attempts) == (False, 1)
    assert (gemini.call_count, openai.call_count) == (1, 1)
    assert client.last_provider_used == "openai"


@pytest.mark.asyncio
async def test_a_bad_reply_retries_through_the_primary_without_using_the_secondary():
    gemini = FakeProvider("gemini", TOO_FEW_RUNS, GOOD_REPLY)
    openai = FakeProvider("openai", GOOD_REPLY)
    client = fallback(gemini, openai)

    result = await compile_spec(GOAL, client, clock)

    assert result.attempts == 2
    assert (gemini.call_count, openai.call_count) == (2, 0)
    assert client.last_provider_used == "gemini"


@pytest.mark.asyncio
async def test_each_attempt_goes_through_the_fallback_again():
    gemini = FakeProvider("gemini", Exception("HTTP 503: unavailable"))
    openai = FakeProvider("openai", TOO_FEW_RUNS, GOOD_REPLY)

    result = await compile_spec(GOAL, fallback(gemini, openai), clock)

    assert result.locked.spec == GOOD
    assert result.attempts == 2
    assert (gemini.call_count, openai.call_count) == (2, 2)


@pytest.mark.asyncio
async def test_both_providers_down_goes_straight_up_and_is_not_retried():
    gemini = FakeProvider("gemini", ConnectionError("connection refused"))
    openai = FakeProvider("openai", Exception("HTTP 500: server error"))

    with pytest.raises(LlmServiceUnavailable) as raised:
        await compile_spec(GOAL, fallback(gemini, openai), clock)

    assert not isinstance(raised.value, SpecCompilationFailed)
    assert (gemini.call_count, openai.call_count) == (1, 1)


@pytest.mark.asyncio
async def test_bad_credentials_on_the_primary_go_straight_up_without_trying_the_secondary():
    gemini = FakeProvider("gemini", ValueError("HTTP 401: Unauthorized"))
    openai = FakeProvider("openai", GOOD_REPLY)

    with pytest.raises(ValueError, match="401"):
        await compile_spec(GOAL, fallback(gemini, openai), clock)

    assert (gemini.call_count, openai.call_count) == (1, 0)


@pytest.mark.asyncio
async def test_both_providers_giving_bad_specs_ends_in_a_compilation_failure():
    gemini = FakeProvider("gemini", Exception("HTTP 503: unavailable"))
    openai = FakeProvider("openai", TOO_FEW_RUNS)

    with pytest.raises(SpecCompilationFailed) as raised:
        await compile_spec(GOAL, fallback(gemini, openai), clock)

    assert raised.value.attempts == 3
    assert [problem.path for problem in raised.value.problems] == ["runs"]
    assert (gemini.call_count, openai.call_count) == (3, 3)
