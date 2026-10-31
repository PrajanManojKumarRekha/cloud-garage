"""Applying a recommendation's exact edits to the files the model was shown."""

from app.patches.edits import apply_edits
from app.spec.validation import SpecProblem

FILES = {"app/orders.py": "def load(ids):\n    for i in ids:\n        db.execute(q, i)\n", "app/db.py": "POOL = 5\n"}


def problems(edits: list[dict]) -> list[tuple[str, str]]:
    return [(p.path, p.message) for p in apply_edits(FILES, edits)[1]]


def test_a_replace_swaps_the_one_place_the_text_appears():
    files, found = apply_edits(FILES, [{"path": "app/db.py", "search": "POOL = 5", "replace": "POOL = 20"}])

    assert found == []
    assert files == {**FILES, "app/db.py": "POOL = 20\n"}


def test_edits_apply_in_order_so_a_later_edit_sees_an_earlier_one():
    files, found = apply_edits(FILES, [
        {"path": "app/db.py", "search": "POOL = 5", "replace": "POOL = 20"},
        {"path": "app/db.py", "search": "POOL = 20", "replace": "POOL = 30"},
    ])

    assert (found, files["app/db.py"]) == ([], "POOL = 30\n")


def test_an_empty_replacement_deletes_the_text():
    files, _ = apply_edits(FILES, [{"path": "app/db.py", "search": "POOL = 5\n", "replace": ""}])

    assert files["app/db.py"] == ""


def test_a_create_adds_a_new_file_that_later_edits_can_change():
    files, found = apply_edits(FILES, [
        {"path": "migrations/0002.sql", "create": "CREATE INDEX a;\n"},
        {"path": "migrations/0002.sql", "search": "a;", "replace": "orders_customer ON orders (customer_id);"},
    ])

    assert found == []
    assert files["migrations/0002.sql"] == "CREATE INDEX orders_customer ON orders (customer_id);\n"


def test_the_files_passed_in_are_never_changed():
    before = dict(FILES)

    apply_edits(FILES, [{"path": "app/db.py", "search": "POOL = 5", "replace": "POOL = 20"}])

    assert FILES == before


def test_text_that_is_not_in_the_file_is_a_problem():
    assert problems([{"path": "app/db.py", "search": "POOL = 6", "replace": "x"}]) == [
        ("edits[0].search", "this text is not in app/db.py; copy it exactly from the file shown")]


def test_text_that_appears_more_than_once_is_a_problem():
    edits = [{"path": "app/orders.py", "search": "i", "replace": "x"}]

    assert problems(edits) == [("edits[0].search", "this text appears 5 times in app/orders.py; include enough "
                                                    "surrounding lines that it appears exactly once")]


def test_a_file_the_model_was_not_shown_cannot_be_replaced_in():
    assert problems([{"path": "app/other.py", "search": "x", "replace": "y"}]) == [
        ("edits[0].path", "app/other.py was not shown, so it cannot be edited; edit only the files shown")]


def test_creating_a_file_that_exists_is_a_problem():
    assert problems([{"path": "app/db.py", "create": "POOL = 1\n"}]) == [
        ("edits[0].path", "app/db.py already exists; change it with a replace edit")]


def test_every_problem_is_reported_and_no_files_are_returned():
    files, found = apply_edits(FILES, [
        {"path": "app/db.py", "search": "nope", "replace": "x"},
        {"path": "app/db.py", "search": "POOL = 5", "replace": "POOL = 20"},
        {"path": "app/db.py", "create": ""},
    ])

    assert files is None
    assert [p.path for p in found] == ["edits[0].search", "edits[2].path"]
    assert all(isinstance(p, SpecProblem) for p in found)
