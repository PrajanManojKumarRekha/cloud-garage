"""generate_recommendations: ask the model, check the reply, retry with the problems, give up after three."""

import dataclasses
import json
from datetime import datetime, timezone

import pytest

from app.llm.client import LlmClient
from app.llm.fallback import FallbackLlmClient, LlmServiceUnavailable
from app.recommendations import (
    BadComponents,
    Component,
    ProjectContext,
    RecommendationResult,
    RecommendationsFailed,
    SourceFile,
    generate_recommendations,
)
from app.recommendations.prompting import MAX_FILE_CHARS, MAX_TOTAL_FILE_CHARS
from app.spec import GoalTooLong, SpecHashMismatch, lock_spec
from app.spec.contracts import ContractsNotFound
from app.spec.prompting import MAX_GOAL_CHARS

COMPONENT_A = "11111111-1111-4111-8111-111111111111"
COMPONENT_B = "22222222-2222-4222-8222-222222222222"

SPEC = {
    "schemaVersion": "1.0",
    "name": "Checkout latency",
    "metrics": ["latencyP95"],
    "primaryMetric": {"metric": "latencyP95", "direction": "min"},
    "weights": {"latencyP95": 1},
    "constraints": [],
    "correctnessGate": [{"type": "testsPass"}],
    "workload": {"durationSeconds": 60, "virtualUsers": 10},
    "runs": 3,
    "seed": 0,
    "unscored": [],
}
TWO_METRIC_SPEC = {**SPEC, "metrics": ["latencyP95", "errorRate"], "weights": {"latencyP95": 1, "errorRate": 0.5}}


def clock() -> datetime:
    return datetime(2026, 10, 26, 12, 0, 0, tzinfo=timezone.utc)


LOCKED = lock_spec(SPEC, clock)
LOCKED_TWO = lock_spec(TWO_METRIC_SPEC, clock)


def project(goal="make checkout faster", components=None, files=()) -> ProjectContext:
    if components is None:
        components = [Component(COMPONENT_A, "checkout-db"), Component(COMPONENT_B, "cart-api")]
    return ProjectContext(goal=goal, repo_summary="A small shop.", files=list(files), components=list(components))


def good_recommendations() -> list[dict]:
    return [
        {
            "rank": rank,
            "title": f"Fix number {rank}",
            "bottleneck": {"type": "database", "componentId": COMPONENT_A if rank % 2 else COMPONENT_B},
            "rationale": "Queries run one at a time and the pool is exhausted.",
            "proposedChange": "Share a connection pool across requests.",
            "strategy": "pooling",
            "expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": 25},
            "synergiesWith": [],
            "conflictsWith": [],
            "evidence": [],
        }
        for rank in range(1, 6)
    ]


def reply(recommendations: list[dict] | None = None) -> str:
    return json.dumps({"recommendations": good_recommendations() if recommendations is None else recommendations})


def reply_with_unmeasured_metric(metric: str = "throughput") -> str:
    recommendations = good_recommendations()
    recommendations[2]["expectedGain"]["metric"] = metric
    return reply(recommendations)


class ScriptedClient(LlmClient):
    """Replies in order, then repeats the last; an Exception in the script is raised. Records every prompt."""

    def __init__(self, *script: str | Exception, name: str = "scripted") -> None:
        self.provider_name = name
        self.prompts: list[str] = []
        self._script = list(script)

    async def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        step = self._script.pop(0) if len(self._script) > 1 else self._script[0]
        if isinstance(step, Exception):
            raise step
        return step


async def run(client: LlmClient, locked=LOCKED, context: ProjectContext | None = None, **kwargs):
    return await generate_recommendations(locked, context or project(), client, **kwargs)


# --- the spec's metrics ------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_a_metric_the_spec_does_not_measure_is_sent_back_to_the_model():
    client = ScriptedClient(reply_with_unmeasured_metric("throughput"), reply())

    result = await run(client)

    assert len(client.prompts) == 2
    assert "Problems found:" not in client.prompts[0]
    assert (
        "- recommendations[2].expectedGain.metric: 'throughput' is not one of the measured metrics (latencyP95)"
        in client.prompts[1]
    )
    assert result.attempts == 2
    assert result.spec_hash == LOCKED.spec_hash
    assert [item["rank"] for item in result.recommendations] == [1, 2, 3, 4, 5]


@pytest.mark.asyncio
async def test_every_metric_the_spec_measures_is_accepted_not_just_the_primary_one():
    recommendations = good_recommendations()
    recommendations[1]["expectedGain"]["metric"] = "errorRate"
    client = ScriptedClient(reply(recommendations))

    result = await run(client, locked=LOCKED_TWO)

    assert result.attempts == 1
    assert len(client.prompts) == 1


@pytest.mark.asyncio
async def test_a_metric_measured_by_another_spec_is_not_accepted():
    recommendations = good_recommendations()
    recommendations[1]["expectedGain"]["metric"] = "errorRate"
    client = ScriptedClient(reply(recommendations), reply())

    result = await run(client, locked=LOCKED)

    assert result.attempts == 2


# --- the result ----------------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_a_valid_first_reply_is_returned_after_one_attempt():
    client = ScriptedClient(reply())

    result = await run(client)

    assert isinstance(result, RecommendationResult)
    assert result.recommendations == good_recommendations()
    assert result.attempts == 1
    assert result.spec_hash == LOCKED.spec_hash
    assert result.omitted_paths == () and result.clipped_paths == ()
    assert len(client.prompts) == 1


@pytest.mark.asyncio
async def test_the_result_is_sorted_by_rank_however_the_model_ordered_the_list():
    shuffled = [good_recommendations()[index] for index in (2, 0, 4, 1, 3)]
    client = ScriptedClient(reply(shuffled))

    result = await run(client)

    assert [item["rank"] for item in result.recommendations] == [1, 2, 3, 4, 5]
    assert result.recommendations == good_recommendations()
    assert result.attempts == 1


@pytest.mark.asyncio
async def test_the_result_says_which_files_the_model_was_not_shown_in_full():
    files = [SourceFile("app/long.py", "a" * (MAX_FILE_CHARS + 1))]
    last = MAX_TOTAL_FILE_CHARS // MAX_FILE_CHARS
    files += [SourceFile(f"app/f{n}.py", "x" * MAX_FILE_CHARS) for n in range(last + 1)]
    client = ScriptedClient(reply())

    result = await run(client, context=project(files=files))

    assert result.clipped_paths == ("app/long.py",)
    assert result.omitted_paths
    assert result.omitted_paths[-1] == f"app/f{last}.py"


# --- retrying ------------------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_the_retry_prompt_is_the_first_prompt_plus_the_reply_and_its_problems():
    bad = reply_with_unmeasured_metric()
    client = ScriptedClient(bad, reply())

    await run(client)

    assert client.prompts[1].startswith(client.prompts[0])
    assert f"<previous_reply>\n{bad}\n</previous_reply>" in client.prompts[1]


@pytest.mark.asyncio
async def test_a_later_attempt_can_succeed():
    client = ScriptedClient(reply_with_unmeasured_metric(), "not json at all", reply())

    result = await run(client)

    assert result.attempts == 3
    assert len(client.prompts) == 3


@pytest.mark.asyncio
async def test_it_gives_up_after_three_bad_replies_and_lists_the_last_problems():
    client = ScriptedClient(reply_with_unmeasured_metric("throughput"))

    with pytest.raises(RecommendationsFailed) as raised:
        await run(client)

    assert raised.value.attempts == 3
    assert len(client.prompts) == 3
    assert [problem.path for problem in raised.value.problems] == ["recommendations[2].expectedGain.metric"]
    message = str(raised.value)
    assert "No valid recommendation list after 3 attempts" in message
    assert "- recommendations[2].expectedGain.metric: 'throughput' is not one of the measured metrics" in message


@pytest.mark.asyncio
async def test_the_attempt_limit_can_be_changed():
    client = ScriptedClient(reply_with_unmeasured_metric())

    with pytest.raises(RecommendationsFailed, match=r"after 1 attempt\.") as raised:
        await run(client, max_attempts=1)

    assert raised.value.attempts == 1
    assert len(client.prompts) == 1


@pytest.mark.asyncio
async def test_fewer_than_one_attempt_is_refused_before_the_model_is_asked():
    client = ScriptedClient(reply())

    with pytest.raises(ValueError, match="max_attempts"):
        await run(client, max_attempts=0)

    assert client.prompts == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("bad_reply", "expected"),
    [
        pytest.param(
            reply()[:60],
            "the JSON object is incomplete (the reply may have been cut off); "
            "send the whole recommendation list as one JSON object",
            id="cut off early",
        ),
        # Known limit of the extractor, shared with the spec compiler: when the cut falls after some inner objects
        # have closed, each counts as a separate object, so the model is told there are several.
        pytest.param(
            reply()[:-30],
            "the reply has 6 JSON objects; send exactly one",
            id="cut off late is read as several objects",
        ),
        pytest.param(
            "I cannot help with that.",
            "no JSON object found; send the recommendation list as one JSON object",
            id="no json",
        ),
        pytest.param(f"{reply()}\n{reply()}", "the reply has 2 JSON objects; send exactly one", id="two objects"),
        pytest.param(
            json.dumps([good_recommendations()]),
            "the reply is a list; send one JSON object, not a list",
            id="a list",
        ),
    ],
)
async def test_an_unreadable_reply_is_retried_with_words_about_the_list_not_the_spec(bad_reply, expected):
    client = ScriptedClient(bad_reply, reply())

    result = await run(client)

    assert result.attempts == 2
    assert f"- (root): {expected}" in client.prompts[1]
    assert "send the whole spec" not in client.prompts[1]
    assert "send the spec as one" not in client.prompts[1]


@pytest.mark.asyncio
async def test_a_vague_goal_reply_is_just_a_bad_reply_here():
    client = ScriptedClient(json.dumps({"vague": True, "reason": "unclear"}), reply())

    result = await run(client)

    assert result.attempts == 2
    assert "- vague: 'vague' is not an allowed property" in client.prompts[1]
    assert "- recommendations: 'recommendations' is a required property" in client.prompts[1]


# --- errors from the model ----------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [ConnectionError("down"), ValueError("bad key"), LlmServiceUnavailable("both down")])
async def test_errors_from_the_model_go_straight_up_without_a_retry(error):
    client = ScriptedClient(error)

    with pytest.raises(type(error)):
        await run(client)

    assert len(client.prompts) == 1


@pytest.mark.asyncio
async def test_a_model_error_after_a_bad_reply_is_still_not_wrapped():
    client = ScriptedClient(reply_with_unmeasured_metric(), ConnectionError("down"))

    with pytest.raises(ConnectionError):
        await run(client)

    assert len(client.prompts) == 2


@pytest.mark.asyncio
async def test_the_secondary_provider_can_supply_the_list_through_the_real_fallback_client():
    gemini = ScriptedClient(ConnectionError("connection refused"), name="gemini")
    openai = ScriptedClient(reply(), name="openai")
    client = FallbackLlmClient(primary=gemini, secondary=openai, timeout_per_provider=5, timeout_overall=10)

    result = await run(client)

    assert result.attempts == 1
    assert len(gemini.prompts) == 1 and len(openai.prompts) == 1


@pytest.mark.asyncio
async def test_both_providers_down_raises_the_services_own_error():
    gemini = ScriptedClient(ConnectionError("down"), name="gemini")
    openai = ScriptedClient(ConnectionError("down"), name="openai")
    client = FallbackLlmClient(primary=gemini, secondary=openai, timeout_per_provider=5, timeout_overall=10)

    with pytest.raises(LlmServiceUnavailable):
        await run(client)

    assert len(gemini.prompts) == 1 and len(openai.prompts) == 1


# --- things that stop it before the model is asked -----------------------------------------------


@pytest.mark.asyncio
async def test_a_spec_edited_after_locking_is_refused_before_the_model_is_asked():
    tampered = dataclasses.replace(LOCKED, spec={**LOCKED.spec, "runs": 5})
    client = ScriptedClient(reply())

    with pytest.raises(SpecHashMismatch):
        await run(client, locked=tampered)

    assert client.prompts == []


@pytest.mark.asyncio
async def test_a_goal_over_the_limit_is_refused_before_the_model_is_asked():
    client = ScriptedClient(reply())

    with pytest.raises(GoalTooLong):
        await run(client, context=project(goal="x" * (MAX_GOAL_CHARS + 1)))

    assert client.prompts == []


@pytest.mark.asyncio
async def test_a_project_without_components_is_refused_before_the_model_is_asked():
    client = ScriptedClient(reply())

    with pytest.raises(BadComponents):
        await run(client, context=project(components=[]))

    assert client.prompts == []


@pytest.mark.asyncio
async def test_a_missing_contracts_folder_is_reported_before_the_model_is_asked(tmp_path):
    client = ScriptedClient(reply())

    with pytest.raises(ContractsNotFound):
        await run(client, contracts_dir=tmp_path)

    assert client.prompts == []
