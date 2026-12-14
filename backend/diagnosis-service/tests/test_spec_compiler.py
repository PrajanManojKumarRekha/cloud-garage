"""Compiling a goal into a locked spec with a model that may need several tries."""

import json
from datetime import datetime, timezone

import pytest

from app.llm.client import LlmClient
from app.llm.fallback import LlmServiceUnavailable
from app.llm.mock import MockLlmClient
from app.spec.compiler import CompileResult, SpecCompilationFailed, compile_spec
from app.spec.defaults import default_spec
from app.spec.locking import verify_lock
from app.spec.prompting import MAX_GOAL_CHARS, GoalTooLong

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


class ScriptedLlm(LlmClient):
    """Replies in order, then repeats the last one; an Exception in the script is raised."""

    def __init__(self, *replies: str | Exception) -> None:
        self._replies = list(replies)
        self.prompts: list[str] = []

    async def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        reply = self._replies.pop(0) if len(self._replies) > 1 else self._replies[0]
        if isinstance(reply, Exception):
            raise reply
        return reply


@pytest.mark.asyncio
async def test_good_reply_is_locked_on_the_first_attempt():
    result = await compile_spec(GOAL, MockLlmClient(GOOD_REPLY), clock)

    assert isinstance(result, CompileResult)
    assert result.locked.spec == GOOD
    assert result.locked.locked_at == "2026-10-25T12:00:00Z"
    assert (result.is_default, result.vague_reason, result.attempts) == (False, None, 1)
    verify_lock(result.locked)


@pytest.mark.asyncio
async def test_reply_with_chatter_and_a_fence_is_still_read():
    reply = f"Here you go:\n```json\n{GOOD_REPLY}\n```\nAnything else?"

    result = await compile_spec(GOAL, MockLlmClient(reply), clock)

    assert result.locked.spec == GOOD


@pytest.mark.asyncio
async def test_unmeasurable_asks_stay_in_unscored():
    reply = json.dumps({**GOOD, "unscored": ["keep the code maintainable"]})

    result = await compile_spec("faster and more maintainable", MockLlmClient(reply), clock)

    assert result.locked.spec["unscored"] == ["keep the code maintainable"]


@pytest.mark.asyncio
async def test_invalid_reply_is_sent_back_with_its_problems_and_the_next_one_is_used():
    llm = ScriptedLlm(TOO_FEW_RUNS, GOOD_REPLY)

    result = await compile_spec(GOAL, llm, clock)

    assert result.locked.spec == GOOD
    assert result.attempts == 2
    assert len(llm.prompts) == 2
    assert "Your previous reply was not accepted" not in llm.prompts[0]
    assert "- runs: must be at least 3 (got 2)" in llm.prompts[1]
    assert TOO_FEW_RUNS in llm.prompts[1]
    assert GOAL in llm.prompts[1]


@pytest.mark.asyncio
async def test_cross_field_problem_is_sent_back_too():
    bad = json.dumps({**GOOD, "primaryMetric": {"metric": "throughput", "direction": "max"}})
    llm = ScriptedLlm(bad, GOOD_REPLY)

    await compile_spec(GOAL, llm, clock)

    assert "- primaryMetric.metric: 'throughput' is not one of the measured metrics" in llm.prompts[1]


@pytest.mark.asyncio
async def test_reply_that_is_not_json_is_sent_back_and_retried():
    llm = ScriptedLlm("I'm sorry, I can't do that.", GOOD_REPLY)

    result = await compile_spec(GOAL, llm, clock)

    assert result.attempts == 2
    assert "- (root): no JSON object found" in llm.prompts[1]


@pytest.mark.asyncio
async def test_gives_up_after_the_attempt_limit_with_the_last_problems():
    llm = ScriptedLlm(TOO_FEW_RUNS)

    with pytest.raises(SpecCompilationFailed) as raised:
        await compile_spec(GOAL, llm, clock)

    assert len(llm.prompts) == 3
    assert raised.value.attempts == 3
    assert [problem.path for problem in raised.value.problems] == ["runs"]
    assert "3 attempts" in str(raised.value)
    assert "- runs: must be at least 3 (got 2)" in str(raised.value)


@pytest.mark.asyncio
async def test_attempt_limit_is_a_parameter():
    llm = ScriptedLlm(TOO_FEW_RUNS)

    with pytest.raises(SpecCompilationFailed) as raised:
        await compile_spec(GOAL, llm, clock, max_attempts=1)

    assert len(llm.prompts) == 1
    assert raised.value.attempts == 1


@pytest.mark.asyncio
async def test_a_later_good_reply_within_the_limit_succeeds():
    llm = ScriptedLlm(TOO_FEW_RUNS, TOO_FEW_RUNS, GOOD_REPLY)

    result = await compile_spec(GOAL, llm, clock)

    assert result.attempts == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("limit", [0, -1])
async def test_attempt_limit_below_one_is_refused_before_any_call(limit):
    llm = ScriptedLlm(GOOD_REPLY)

    with pytest.raises(ValueError, match="max_attempts"):
        await compile_spec(GOAL, llm, clock, max_attempts=limit)

    assert llm.prompts == []


@pytest.mark.asyncio
async def test_vague_goal_gets_the_default_spec_for_the_user_to_confirm():
    reply = json.dumps({"vague": True, "reason": "no measurable goal"})

    result = await compile_spec("make it faster", MockLlmClient(reply), clock)

    assert result.locked.spec == default_spec()
    assert (result.is_default, result.vague_reason, result.attempts) == (True, "no measurable goal", 1)
    verify_lock(result.locked)


@pytest.mark.asyncio
async def test_vague_answer_after_a_failed_attempt_still_gives_the_default():
    llm = ScriptedLlm(TOO_FEW_RUNS, '{"vague": true}')

    result = await compile_spec("make it faster", llm, clock)

    assert (result.is_default, result.attempts) == (True, 2)
    assert result.locked.spec == default_spec()


@pytest.mark.asyncio
@pytest.mark.parametrize("goal", ["", "   ", "\n\t "])
async def test_empty_goal_gets_the_default_without_calling_the_model(goal):
    llm = ScriptedLlm(GOOD_REPLY)

    result = await compile_spec(goal, llm, clock)

    assert llm.prompts == []
    assert (result.is_default, result.attempts) == (True, 0)
    assert result.vague_reason == "no goal was given"
    assert result.locked.spec == default_spec()


@pytest.mark.asyncio
async def test_goal_over_the_limit_is_refused_before_any_call():
    llm = ScriptedLlm(GOOD_REPLY)

    with pytest.raises(GoalTooLong):
        await compile_spec("x" * (MAX_GOAL_CHARS + 1), llm, clock)

    assert llm.prompts == []


@pytest.mark.asyncio
async def test_model_failure_goes_straight_up_and_is_not_retried():
    failure = LlmServiceUnavailable("all providers are down")
    llm = ScriptedLlm(failure, GOOD_REPLY)

    with pytest.raises(LlmServiceUnavailable) as raised:
        await compile_spec(GOAL, llm, clock)

    assert raised.value is failure
    assert len(llm.prompts) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "failure",
    [RuntimeError("connection reset"), ValueError("bad credentials"), KeyError("model")],
    ids=["runtime-error", "value-error-like-a-bad-key", "key-error"],
)
async def test_model_failure_on_a_later_attempt_also_goes_straight_up(failure):
    llm = ScriptedLlm(TOO_FEW_RUNS, failure, GOOD_REPLY)

    with pytest.raises(type(failure)) as raised:
        await compile_spec(GOAL, llm, clock)

    assert raised.value is failure
    assert len(llm.prompts) == 2


@pytest.mark.asyncio
async def test_model_failure_is_not_turned_into_a_compilation_failure():
    llm = ScriptedLlm(LlmServiceUnavailable("down"))

    with pytest.raises(Exception) as raised:
        await compile_spec(GOAL, llm, clock)

    assert not isinstance(raised.value, SpecCompilationFailed)
