"""The plain Python types that describe a project to the recommendation step."""

import dataclasses

import pytest

from app.recommendations import Component, ProjectContext, SourceFile


def test_project_context_holds_goal_summary_files_and_components():
    component = Component(id="11111111-1111-4111-8111-111111111111", name="checkout-db")
    source = SourceFile(path="app/db.py", content="pool = None\n")

    context = ProjectContext(goal="make checkout faster", repo_summary="A shop.", files=[source], components=[component])

    assert context.goal == "make checkout faster"
    assert context.repo_summary == "A shop."
    assert context.files == [source]
    assert context.components == [component]


def test_types_are_immutable():
    component = Component(id="11111111-1111-4111-8111-111111111111", name="checkout-db")

    with pytest.raises(dataclasses.FrozenInstanceError):
        component.name = "other"
