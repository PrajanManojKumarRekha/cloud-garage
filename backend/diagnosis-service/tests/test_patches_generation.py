"""Asking the model for each recommendation's code change, with one retry when it does not apply."""

import json

import pytest

from app.llm.client import LlmClient
from app.llm.fallback import LlmServiceUnavailable
from app.patches import NO_FILES, PatchSet, generate_patches
from app.recommendations import Component, ProjectContext, SourceFile

API = "11111111-1111-4111-8111-111111111111"
CODE = "POOL = 5\n"
PROJECT = ProjectContext(goal="faster", repo_summary="", components=[Component(API, "api", source_path="app")],
                         files=[SourceFile("app/db.py", CODE)])


def recommendation(rank: int) -> dict:
    return {"rank": rank, "title": f"Fix {rank}", "bottleneck": {"type": "database", "componentId": API},
            "rationale": "r", "proposedChange": "Raise the pool size.", "strategy": "pooling",
            "expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": 10},
            "synergiesWith": [], "conflictsWith": [], "evidence": []}


RECOMMENDATIONS = [recommendation(rank) for rank in range(1, 6)]


def patch(rank: int, search: str = "POOL = 5") -> str:
    return json.dumps({"rank": rank, "edits": [{"path": "app/db.py", "search": search, "replace": f"POOL = {rank}0"}]})


class Model(LlmClient):
    """Answers by rank (read from the prompt); each rank's replies are used in order, repeating the last."""

    def __init__(self, replies: dict[int, list]):
        self.replies = replies
        self.prompts: list[str] = []

    async def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        rank = int(prompt.split("<recommendation>\nrank: ", 1)[1][0])
        script = self.replies[rank]
        step = script.pop(0) if len(script) > 1 else script[0]
        if isinstance(step, Exception):
            raise step
        return step


@pytest.mark.asyncio
async def test_each_recommendation_gets_its_own_checked_patch():
    model = Model({rank: [patch(rank)] for rank in range(1, 6)})

    result = await generate_patches(PROJECT, RECOMMENDATIONS, model)

    assert isinstance(result, PatchSet)
    assert sorted(result.patches) == [1, 2, 3, 4, 5]
    assert result.patches[3] == json.loads(patch(3))
    assert result.failures == {}
    assert len(model.prompts) == 5


@pytest.mark.asyncio
async def test_a_patch_that_does_not_apply_is_asked_for_again_with_the_problem():
    model = Model({rank: [patch(rank)] for rank in range(1, 6)} | {2: [patch(2, "POOL = 9"), patch(2)]})

    result = await generate_patches(PROJECT, RECOMMENDATIONS, model)

    assert sorted(result.patches) == [1, 2, 3, 4, 5]
    retry = model.prompts[2]
    assert "this text is not in app/db.py" in retry and "<previous_reply>" in retry


@pytest.mark.asyncio
async def test_a_recommendation_that_never_gets_a_valid_patch_fails_alone():
    model = Model({rank: [patch(rank)] for rank in range(1, 6)} | {4: ["not json at all"]})

    result = await generate_patches(PROJECT, RECOMMENDATIONS, model)

    assert sorted(result.patches) == [1, 2, 3, 5]
    assert list(result.failures) == [4]
    assert result.failures[4][0].path == "(root)"
    assert len(model.prompts) == 6  # four first tries, and two tries for rank 4


@pytest.mark.asyncio
async def test_with_no_files_nothing_is_asked_and_every_recommendation_fails():
    model = Model({rank: [patch(rank)] for rank in range(1, 6)})
    bare = ProjectContext(goal="faster", repo_summary="", components=PROJECT.components, files=[])

    result = await generate_patches(bare, RECOMMENDATIONS, model)

    assert result.patches == {}
    assert set(result.failures) == {1, 2, 3, 4, 5}
    assert result.failures[1][0].message == NO_FILES
    assert model.prompts == []


@pytest.mark.asyncio
async def test_a_model_outage_is_not_a_bad_reply_and_reaches_the_caller():
    model = Model({rank: [LlmServiceUnavailable("all providers down")] for rank in range(1, 6)})

    with pytest.raises(LlmServiceUnavailable):
        await generate_patches(PROJECT, RECOMMENDATIONS, model)


@pytest.mark.asyncio
async def test_at_least_one_attempt_is_required():
    with pytest.raises(ValueError):
        await generate_patches(PROJECT, RECOMMENDATIONS, Model({}), max_attempts=0)
