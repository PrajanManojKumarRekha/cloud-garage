"""Saved code changes are paths and counts only, enforced in Python and by the database. PostgreSQL only."""

from uuid import uuid4

import pytest
from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from app.patches import summarize_variant_changes
from app.storage.code_changes import CodeChangeStorageError, get_code_changes, save_code_changes
from app.storage.database import DATABASE_SCHEMA
from app.storage.models import VariantCodeChangeRecord
from app.storage.recommendations import save_recommendations
from app.storage.variants import save_variants
from test_recommendation_storage import PROJECT, prepare, recommendation_list
from test_storage import database, new_diagnosis, session  # noqa: F401  (fixtures)
from test_variant_storage import plan

pytestmark = pytest.mark.storage

FILES = [{"path": "app/db.py", "edits": 2, "linesAdded": 5, "linesRemoved": 3}]
ROWS = [
    {"variantId": "sandboxA", "rank": 1, "rebased": False, "files": FILES},
    {"variantId": "sandboxA", "rank": 3, "rebased": True,
     "files": [{"path": "app/new.py", "edits": 1, "linesAdded": 9, "linesRemoved": 0}]},
    {"variantId": "solo", "rank": 5, "rebased": False, "files": FILES},
]


def planned(session):
    diagnosis, locked = prepare(session)
    save_recommendations(session, diagnosis.id, recommendation_list(), PROJECT, spec_hash=locked.spec_hash)
    save_variants(session, diagnosis.id, plan())
    return diagnosis


def entry(**changes):
    return {"path": "a.py", "edits": 1, "linesAdded": 1, "linesRemoved": 0, **changes}


def test_saved_changes_are_read_back_in_variant_and_rank_order(session):
    diagnosis = planned(session)
    assert save_code_changes(session, diagnosis.id, ROWS[::-1]) == 3
    session.expire_all()
    assert get_code_changes(session, diagnosis.id) == ROWS


def test_a_diagnosis_with_no_changes_saves_none(session):
    diagnosis = planned(session)
    assert save_code_changes(session, diagnosis.id, []) == 0
    assert get_code_changes(session, diagnosis.id) == []
    assert get_code_changes(session, uuid4()) == []


def test_a_summary_of_real_edits_round_trips_without_the_code(session):
    diagnosis = planned(session)
    patches = {1: {"rank": 1, "edits": [{"path": "app/db.py", "search": "MARKER = 'proprietary'",
                                         "replace": "MARKER = 'proprietary2'"}]}}

    save_code_changes(session, diagnosis.id, summarize_variant_changes(plan(), patches))

    stored = session.execute(text("SELECT string_agg(c::text, ' ') FROM variant_code_changes c "
                                  "WHERE diagnosis_id = :id"), {"id": diagnosis.id}).scalar()
    assert "proprietary" not in stored and "MARKER" not in stored
    assert get_code_changes(session, diagnosis.id)[0]["files"] == [
        {"path": "app/db.py", "edits": 1, "linesAdded": 1, "linesRemoved": 1}]


@pytest.mark.parametrize("files", [
    [{**entry(), "code": "extra"}],
    [{"path": "a.py", "edits": 1, "linesAdded": 1}],
    [entry(path="../up/a.py")],
    [entry(path="/abs.py")],
    [entry(path="a b.py")],
    [entry(edits=-1)],
    [entry(edits="1")],
    [entry(edits=True)],
    [entry(edits=1.5)],
    [entry(path=f"{'d/' * 300}a.py")],
    [entry(path=f"f{n}.py") for n in range(51)],
    "plain text, not a list",
], ids=["extra key", "missing key", "dot dot", "absolute", "space", "negative", "string count", "bool count",
        "float count", "long path", "too many files", "not a list"])
def test_anything_but_paths_and_counts_is_refused_before_saving(session, files):
    diagnosis = planned(session)
    with pytest.raises(CodeChangeStorageError):
        save_code_changes(session, diagnosis.id, [{"variantId": "solo", "rank": 5, "rebased": False, "files": files}])


@pytest.mark.parametrize("files", [
    [{**entry(), "code": "extra"}],
    [{"path": "a.py", "edits": 1, "linesAdded": 1}],
    [entry(edits="1")],
    [entry(path=f"f{n}.py") for n in range(51)],
    entry(),
    "plain text, not a list",
], ids=["extra key", "missing key", "string count", "too many files", "object", "text"])
def test_the_database_refuses_them_too_if_the_python_check_is_bypassed(session, files):
    diagnosis = planned(session)
    session.add(VariantCodeChangeRecord(diagnosis_id=diagnosis.id, variant_id="solo", rank=5, rebased=False,
                                        files=files))
    with pytest.raises(IntegrityError):
        session.flush()


def test_changes_need_a_saved_variant_and_a_valid_rank(session):
    diagnosis = planned(session)
    with pytest.raises(IntegrityError):
        save_code_changes(session, diagnosis.id, [{"variantId": "sandboxB", "rank": 6, "rebased": False,
                                                   "files": FILES}])


def test_one_row_per_variant_and_rank(session):
    diagnosis = planned(session)
    with pytest.raises(IntegrityError):
        save_code_changes(session, diagnosis.id, [ROWS[0], ROWS[0]])


def test_migration_0010_upgrades_and_downgrades_cleanly(database):  # noqa: F811
    engine, config = database
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "0009_diagnosis_findings")
        assert not inspect(connection).has_table("variant_code_changes", schema=DATABASE_SCHEMA)
        command.upgrade(config, "head")
        assert inspect(connection).has_table("variant_code_changes", schema=DATABASE_SCHEMA)
        command.check(config)
