"""Reading the stored request goal and analysis_context (written by SCRUM-32/33) into the recommendation step's input."""

import pytest

from app.jobs.context import InvalidContext, goal_from_request, project_context_from_json
from app.jobs.lifecycle import classify
from app.recommendations import Component, ProjectContext, SourceFile

DB = "11111111-1111-4111-8111-111111111111"
GOOD = {
    "repoSummary": "Flask shop on Postgres.",
    "files": [{"path": "app/checkout.py", "content": "def checkout(): ..."}],
    "components": [{"id": DB, "name": "orders-db"}],
}


def problems_of(call) -> list[tuple[str, str]]:
    with pytest.raises(InvalidContext) as caught:
        call()
    return [(p.path, p.message) for p in caught.value.problems]


def test_a_good_context_becomes_a_project_context():
    context = project_context_from_json("make checkout faster", GOOD)

    assert context == ProjectContext(
        goal="make checkout faster", repo_summary="Flask shop on Postgres.",
        files=[SourceFile("app/checkout.py", "def checkout(): ...")], components=[Component(DB, "orders-db")])


def test_no_files_is_allowed():
    assert project_context_from_json("faster", {**GOOD, "files": []}).files == []


def test_unknown_extra_fields_are_ignored():
    assert project_context_from_json("faster", {**GOOD, "projectName": "shop"}).repo_summary == GOOD["repoSummary"]


def test_every_problem_is_listed():
    bad = {"files": [{"path": "a.py"}, "b.py"], "components": [{"id": 7, "name": "db"}]}

    assert problems_of(lambda: project_context_from_json("faster", bad)) == [
        ("analysis_context.components[0].id", "must be a string"),
        ("analysis_context.files[0].content", "must be a string"),
        ("analysis_context.files[1]", "must be an object with path and content"),
        ("analysis_context.repoSummary", "must be a string"),
    ]


@pytest.mark.parametrize("data", [None, [], "context"])
def test_a_missing_or_non_object_context_is_refused(data):
    assert problems_of(lambda: project_context_from_json("faster", data)) == [
        ("analysis_context", "must be an object with repoSummary, files and components")]


def test_lists_must_be_lists():
    bad = {**GOOD, "files": "app/checkout.py", "components": {"id": DB}}

    assert problems_of(lambda: project_context_from_json("faster", bad)) == [
        ("analysis_context.components", "must be a list"),
        ("analysis_context.files", "must be a list"),
    ]


def test_the_goal_is_read_from_the_request():
    assert goal_from_request({"goal": "make checkout faster", "options": {}}) == "make checkout faster"


@pytest.mark.parametrize("payload", [{}, {"goal": ""}, {"goal": "   "}, {"goal": 5}, None])
def test_a_missing_or_empty_goal_is_refused(payload):
    assert problems_of(lambda: goal_from_request(payload)) == [("request_payload.goal", "must be a non-empty string")]


def test_a_bad_context_is_classified_as_bad_context():
    with pytest.raises(InvalidContext) as caught:
        project_context_from_json("faster", None)

    failure = classify(caught.value)
    assert (failure.code, failure.retryable) == ("bad_context", False)
