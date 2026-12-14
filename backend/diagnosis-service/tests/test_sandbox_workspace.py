"""One copy of the repository per variant, with that variant's recommendations applied in rank order."""

import os

import pytest

from app.sandbox.workspace import Workspace, build_workspaces

ORDERS = "def load(ids):\r\n    for i in ids:\r\n        db.execute(q, i)\r\n"
VARIANTS = [{"id": "baseline", "recommendationRanks": []}, {"id": "sandboxA", "recommendationRanks": [2, 1]},
            {"id": "sandboxB", "recommendationRanks": [3]}, {"id": "solo", "recommendationRanks": [1]}]


def replace(rank: int, path: str, search: str, new: str) -> dict:
    return {"rank": rank, "edits": [{"path": path, "search": search, "replace": new}]}


PATCHES = {
    1: replace(1, "app/db.py", "POOL = 5", "POOL = 20"),
    2: {"rank": 2, "edits": [{"path": "app/orders.py", "search": "    for i in ids:\r\n        db.execute(q, i)",
                              "replace": "    db.execute_many(q, ids)"},
                             {"path": "migrations/0002_index.sql", "create": "CREATE INDEX ON orders (customer_id);\n"}]},
    3: replace(3, "app/db.py", "POOL = 5", "POOL = 50"),
}


@pytest.fixture
def snapshot(tmp_path):
    root = tmp_path / "snapshot"
    (root / "app").mkdir(parents=True)
    (root / "app" / "db.py").write_text("POOL = 5\n")
    with open(root / "app" / "orders.py", "w", newline="") as handle:
        handle.write(ORDERS)
    return root


def build(snapshot, patches=PATCHES, variants=VARIANTS) -> dict[str, Workspace]:
    return build_workspaces(snapshot, variants, patches, snapshot.parent / "workspaces")


def read(path) -> str:
    with open(path, newline="") as handle:
        return handle.read()


def test_each_variant_gets_its_own_copy_with_its_recommendations_applied(snapshot):
    spaces = build(snapshot)

    assert {v: s.status for v, s in spaces.items()} == {
        "baseline": "ready", "sandboxA": "ready", "sandboxB": "ready", "solo": "ready"}
    assert read(spaces["baseline"].path / "app" / "db.py") == "POOL = 5\n"
    assert read(spaces["sandboxA"].path / "app" / "db.py") == "POOL = 20\n"
    assert read(spaces["sandboxA"].path / "app" / "orders.py") == "def load(ids):\r\n    db.execute_many(q, ids)\r\n"
    assert read(spaces["sandboxA"].path / "migrations" / "0002_index.sql").startswith("CREATE INDEX")
    assert read(spaces["sandboxB"].path / "app" / "db.py") == "POOL = 50\n"
    assert not (spaces["solo"].path / "migrations").exists()
    assert len({s.path for s in spaces.values()}) == 4


def test_the_snapshot_itself_is_never_changed(snapshot):
    build(snapshot)

    assert read(snapshot / "app" / "db.py") == "POOL = 5\n"
    assert read(snapshot / "app" / "orders.py") == ORDERS
    assert not (snapshot / "migrations").exists()


def test_ranks_apply_in_ascending_order_whatever_order_the_variant_lists_them(snapshot):
    patches = {1: replace(1, "app/db.py", "POOL = 5", "POOL = 6"), 2: replace(2, "app/db.py", "POOL = 6", "POOL = 7")}
    spaces = build(snapshot, patches, [{"id": "sandboxA", "recommendationRanks": [2, 1]}])

    assert read(spaces["sandboxA"].path / "app" / "db.py") == "POOL = 7\n"


def test_a_recommendation_without_a_code_change_makes_only_its_variants_unusable(snapshot):
    spaces = build(snapshot, {1: PATCHES[1], 2: PATCHES[2]})

    assert (spaces["sandboxB"].status, spaces["sandboxB"].detail) == (
        "patchDidNotApply", "recommendation 3 has no code change")
    assert spaces["baseline"].status == spaces["sandboxA"].status == spaces["solo"].status == "ready"
    assert not spaces["sandboxB"].path.exists()


def test_two_recommendations_that_change_the_same_text_conflict(snapshot):
    patches = {1: PATCHES[1], 2: replace(2, "app/db.py", "POOL = 5", "POOL = 9")}
    spaces = build(snapshot, patches, [{"id": "sandboxA", "recommendationRanks": [1, 2]}])

    assert spaces["sandboxA"].status == "patchDidNotApply"
    assert spaces["sandboxA"].detail == ("recommendation 2: edits[0].search: this text is not in app/db.py; "
                                         "copy it exactly from the file shown")


def test_a_variant_s_own_rebased_patch_is_used_instead_of_the_shared_one(snapshot):
    patches = {1: PATCHES[1], 2: replace(2, "app/db.py", "POOL = 5", "POOL = 9")}
    rebased = {"sandboxA": {2: replace(2, "app/db.py", "POOL = 20", "POOL = 20\nREUSE = True")}}
    variants = [{"id": "sandboxA", "recommendationRanks": [1, 2]}, {"id": "solo", "recommendationRanks": [2]}]

    spaces = build_workspaces(snapshot, variants, patches, snapshot.parent / "workspaces", variant_patches=rebased)

    assert spaces["sandboxA"].status == "ready"
    assert read(spaces["sandboxA"].path / "app" / "db.py") == "POOL = 20\nREUSE = True\n"
    assert read(spaces["solo"].path / "app" / "db.py") == "POOL = 9\n"  # other variants keep the shared patch


def test_creating_a_file_that_exists_in_the_repository_is_refused(snapshot):
    spaces = build(snapshot, {1: {"rank": 1, "edits": [{"path": "app/db.py", "create": "POOL = 1\n"}]}},
                   [{"id": "solo", "recommendationRanks": [1]}])

    assert spaces["solo"].status == "patchDidNotApply"
    assert "already exists" in spaces["solo"].detail


def test_an_edit_through_a_symbolic_link_is_refused_and_nothing_outside_changes(snapshot, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "db.py").write_text("POOL = 5\n")
    os.symlink(outside, snapshot / "linked")
    patches = {1: replace(1, "linked/db.py", "POOL = 5", "POOL = 666")}

    spaces = build(snapshot, patches, [{"id": "solo", "recommendationRanks": [1]}])

    assert (spaces["solo"].status, spaces["solo"].detail) == (
        "patchDidNotApply", "recommendation 1: linked/db.py goes through a symbolic link, so it is not edited")
    assert (outside / "db.py").read_text() == "POOL = 5\n"


def test_a_file_that_is_not_utf8_text_is_not_edited(snapshot):
    (snapshot / "app" / "logo.bin").write_bytes(b"\xff\xfe\x00binary")
    spaces = build(snapshot, {1: replace(1, "app/logo.bin", "binary", "x")}, [{"id": "solo", "recommendationRanks": [1]}])

    assert (spaces["solo"].status, spaces["solo"].detail) == (
        "patchDidNotApply", "recommendation 1: app/logo.bin is not UTF-8 text, so it is not edited")


def test_a_create_under_an_existing_file_is_refused(snapshot):
    spaces = build(snapshot, {1: {"rank": 1, "edits": [{"path": "app/db.py/extra.py", "create": "x"}]}},
                   [{"id": "solo", "recommendationRanks": [1]}])

    assert spaces["solo"].status == "patchDidNotApply"
    assert "app/db.py/extra.py" in spaces["solo"].detail


def test_the_workspaces_folder_must_be_new(snapshot):
    (snapshot.parent / "workspaces").mkdir()

    with pytest.raises(ValueError, match="already exists"):
        build(snapshot)


REPO = "8212dd6e-6daf-4631-a31a-6a553ceabef0"


def test_paths_prefixed_with_the_benchmarked_repository_s_id_apply_to_its_files(snapshot):
    # With two or more repositories linked, the model is shown "<repository id>/<path>" so paths cannot clash.
    patches = {1: replace(1, f"{REPO}/app/db.py", "POOL = 5", "POOL = 20")}
    spaces = build_workspaces(snapshot, [{"id": "solo", "recommendationRanks": [1]}], patches,
                              snapshot.parent / "workspaces", repository_id=REPO)

    assert spaces["solo"].status == "ready", spaces["solo"].detail
    assert read(spaces["solo"].path / "app" / "db.py") == "POOL = 20\n"
    assert not (spaces["solo"].path / REPO).exists()


def test_an_edit_to_another_linked_repository_is_refused(snapshot):
    patches = {1: replace(1, "19f0d9dd-35fe-4f98-a762-1583d7eb139f/app/db.py", "POOL = 5", "POOL = 20")}
    spaces = build_workspaces(snapshot, [{"id": "solo", "recommendationRanks": [1]}], patches,
                              snapshot.parent / "workspaces", repository_id=REPO)

    assert spaces["solo"].status == "patchDidNotApply"
