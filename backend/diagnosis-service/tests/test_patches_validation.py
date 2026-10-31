"""Checking a model-written patch: the contract first, then whether its edits apply to the files shown."""

import pytest

from app.patches.validation import validate_patch

SHOWN = {"app/db.py": "POOL = 5\n"}
EDIT = {"path": "app/db.py", "search": "POOL = 5", "replace": "POOL = 20"}


def problems(raw: object, rank: int = 2) -> list[tuple[str, str]]:
    return [(p.path, p.message) for p in validate_patch(raw, rank, SHOWN)]


def test_a_patch_whose_edits_apply_is_valid():
    assert problems({"rank": 2, "edits": [EDIT]}) == []


@pytest.mark.parametrize("raw, expected", [
    ([EDIT], [("(root)", "must be an object")]),
    ({"rank": 2}, [("edits", "'edits' is a required property")]),
    ({"rank": 2, "edits": []}, [("edits", "must have at least 1 item")]),
    ({"rank": 2, "edits": [EDIT], "diff": "x"}, [("diff", "'diff' is not an allowed property")]),
    ({"rank": 2, "edits": [{"path": "app/db.py", "search": "POOL = 5"}]},
     [("edits[0]", "must be a replace edit {path, search, replace} or a create edit {path, create}")]),
    ({"rank": 2, "edits": [{"path": "../db.py", "create": "x"}]},
     [("edits[0]", "must be a replace edit {path, search, replace} or a create edit {path, create}")]),
], ids=["not an object", "no edits", "empty edits", "unknown field", "replace without replacement", "unsafe path"])
def test_contract_problems_are_reported_in_plain_words(raw, expected):
    assert problems(raw) == expected


def test_the_rank_must_be_the_recommendation_s_own():
    assert problems({"rank": 3, "edits": [EDIT]}) == [
        ("rank", "must be 2, the rank of the recommendation this change is for (got 3)")]


def test_edit_problems_are_reported_once_the_contract_is_met():
    assert problems({"rank": 2, "edits": [dict(EDIT, search="POOL = 9")]}) == [
        ("edits[0].search", "this text is not in app/db.py; copy it exactly from the file shown")]


def test_edits_are_not_tried_while_the_contract_is_broken():
    raw = {"rank": 2, "edits": [dict(EDIT, search="POOL = 9")], "extra": 1}

    assert [path for path, _ in problems(raw)] == ["extra"]
