"""Variants with several recommendations: a patch that no longer applies after the earlier ones is asked for again."""

import json

import pytest

from app.patches import rebase_variant_patches
from test_patches_generation import PROJECT as ONE_FILE, Model, recommendation

from app.recommendations import ProjectContext, SourceFile

CODE = "POOL = 5\nTIMEOUT = 1\n"
PROJECT = ProjectContext(goal=ONE_FILE.goal, repo_summary="", components=ONE_FILE.components,
                         files=[SourceFile("app/db.py", CODE)])
RECOMMENDATIONS = [recommendation(rank) for rank in range(1, 6)]


def edit(rank: int, search: str, replace: str) -> dict:
    return {"rank": rank, "edits": [{"path": "app/db.py", "search": search, "replace": replace}]}


def variant(variant_id: str, *ranks: int) -> dict:
    return {"id": variant_id, "recommendationRanks": list(ranks)}


@pytest.mark.asyncio
async def test_a_later_patch_that_collides_is_rebased_on_the_earlier_ones():
    patches = {4: edit(4, "POOL = 5", "POOL = 40"), 5: edit(5, "POOL = 5", "POOL = 50")}  # both edit one line
    rebased = edit(5, "POOL = 40", "POOL = 40\nREUSE = True")
    model = Model({5: [json.dumps(rebased)]})

    result = await rebase_variant_patches(PROJECT, RECOMMENDATIONS, [variant("sandboxB", 4, 5)], patches, model)

    assert result == {"sandboxB": {5: rebased}}
    assert len(model.prompts) == 1
    prompt = model.prompts[0]
    assert "POOL = 40" in prompt  # the file as it is after rank 4's change
    assert "recommendation 4" in prompt


@pytest.mark.asyncio
async def test_patches_that_apply_one_after_another_need_no_model_call():
    patches = {1: edit(1, "POOL = 5", "POOL = 10"), 2: edit(2, "POOL = 5", "POOL = 20"),
               3: edit(3, "TIMEOUT = 1", "TIMEOUT = 3")}
    model = Model({})

    variants = [variant("baseline"), variant("sandboxA", 2, 3), variant("solo", 1)]
    result = await rebase_variant_patches(PROJECT, RECOMMENDATIONS, variants, patches, model)

    assert result == {}
    assert model.prompts == []


@pytest.mark.asyncio
async def test_a_rebase_that_never_applies_leaves_the_variant_to_fail_as_before():
    patches = {4: edit(4, "POOL = 5", "POOL = 40"), 5: edit(5, "POOL = 5", "POOL = 50")}
    model = Model({5: [json.dumps(edit(5, "POOL = 5", "POOL = 50"))]})  # still quotes the old text

    result = await rebase_variant_patches(PROJECT, RECOMMENDATIONS, [variant("sandboxB", 4, 5)], patches, model,
                                          max_attempts=2)

    assert result == {}
    assert len(model.prompts) == 2
    assert "this text is not in app/db.py" in model.prompts[1]


@pytest.mark.asyncio
async def test_a_variant_missing_a_patch_is_left_alone():
    patches = {5: edit(5, "POOL = 5", "POOL = 50")}  # rank 4 got no patch: the workspace reports it
    model = Model({})

    result = await rebase_variant_patches(PROJECT, RECOMMENDATIONS, [variant("sandboxB", 4, 5)], patches, model)

    assert result == {}
    assert model.prompts == []
