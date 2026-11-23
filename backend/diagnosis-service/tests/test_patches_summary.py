"""The per-variant change summary: counts and paths only, with the patch actually used."""

import json

from app.patches import summarize_variant_changes

CODE = "proprietary_marker = 'zzq-private-text'"
VARIANTS = [
    {"id": "baseline", "recommendationRanks": []},
    {"id": "sandboxA", "recommendationRanks": [1, 3]},
    {"id": "sandboxB", "recommendationRanks": [2]},
    {"id": "solo", "recommendationRanks": [4]},
]


def replace(path, search, new):
    return {"path": path, "search": search, "replace": new}


def patch(rank, *edits):
    return {"rank": rank, "edits": list(edits)}


def test_each_variant_and_rank_gets_one_row_and_the_baseline_none():
    patches = {1: patch(1, replace("a.py", "x", "y")), 2: patch(2, replace("b.py", "x", "y")),
               3: patch(3, replace("c.py", "x", "y")), 4: patch(4, replace("d.py", "x", "y"))}

    rows = summarize_variant_changes(VARIANTS, patches)

    assert [(row["variantId"], row["rank"]) for row in rows] == [("sandboxA", 1), ("sandboxA", 3), ("sandboxB", 2),
                                                                 ("solo", 4)]
    assert not any(row["rebased"] for row in rows)


def test_a_variants_own_rebased_patch_is_used_and_flagged_only_for_that_rank():
    shared = {1: patch(1, replace("a.py", "x", "y")), 3: patch(3, replace("a.py", "x", "z"))}
    rebased = {"sandboxA": {3: patch(3, replace("a.py", "y", "y\nz\nw"))}}

    rows = summarize_variant_changes(VARIANTS[:2], shared, rebased)

    first, second = rows
    assert (first["rank"], first["rebased"], first["files"][0]["linesAdded"]) == (1, False, 1)
    assert (second["rank"], second["rebased"], second["files"][0]["linesAdded"]) == (3, True, 3)  # the rebased text


def test_a_rebased_patch_for_one_variant_does_not_change_another_variant():
    shared = {1: patch(1, replace("a.py", "x", "y")), 3: patch(3, replace("a.py", "x", "z"))}
    rebased = {"sandboxB": {3: patch(3, replace("a.py", "y", "y\nz\nw"))}}

    rows = summarize_variant_changes(VARIANTS[:2], shared, rebased)

    assert [row["rebased"] for row in rows] == [False, False]


def test_lines_are_counted_for_replace_and_create_edits():
    edits = [replace("a.py", "one\ntwo", "one\ntwo\nthree\nfour"), {"path": "new.py", "create": "a\nb\nc\n"},
             replace("a.py", "five", "")]

    [row] = summarize_variant_changes([VARIANTS[3]], {4: patch(4, *edits)})

    assert row["files"] == [{"path": "a.py", "edits": 2, "linesAdded": 4, "linesRemoved": 3},
                            {"path": "new.py", "edits": 1, "linesAdded": 3, "linesRemoved": 0}]


def test_a_rank_without_a_patch_gets_no_row():
    rows = summarize_variant_changes(VARIANTS, {1: patch(1, replace("a.py", "x", "y"))})

    assert [(row["variantId"], row["rank"]) for row in rows] == [("sandboxA", 1)]


def test_no_patches_give_no_rows():
    assert summarize_variant_changes(VARIANTS, {}) == []


def test_no_source_text_is_kept():
    edits = [replace("a.py", CODE, CODE.upper()), {"path": "b.py", "create": CODE}]

    rows = summarize_variant_changes(VARIANTS, {4: patch(4, *edits)}, {"solo": {4: patch(4, *edits)}})

    saved = json.dumps(rows).lower()
    assert "proprietary" not in saved and "zzq" not in saved
    assert all(set(file) == {"path", "edits", "linesAdded", "linesRemoved"} for row in rows for file in row["files"])
