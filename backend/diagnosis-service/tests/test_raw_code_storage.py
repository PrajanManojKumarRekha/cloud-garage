"""Removing stored repository code, against a real PostgreSQL database (see test_storage.py)."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import delete, select, text

from app.api.raw_code import purge_raw_code, purge_stale_raw_code
from app.storage.database import create_session_factory
from app.storage.models import Diagnosis
from test_storage import database  # noqa: F401  (fixture)

pytestmark = pytest.mark.storage

CODE = "def secret_algorithm(): return 42  # proprietary"


def context(files=None, **extra):
    base = {
        "files": [{"path": "src/app.py", "content": CODE}] if files is None else files,
        "project": {"project": {"name": "shop"}, "components": [{"id": "c1", "name": "api"}]},
        "filesRead": [{"repositoryId": "r1", "paths": ["src/app.py"]}],
        "warnings": ["Possible secrets were removed from 1 file before analysis."],
    }
    base.update(extra)
    return base


@pytest.fixture
def store(database):  # noqa: F811
    engine, _ = database
    factory = create_session_factory(engine)
    made = []

    def add(status="COMPLETED", analysis_context=None, updated_ago=None):
        row = Diagnosis(project_id=uuid4(), owner_id=uuid4(), request_payload={"goal": "Find slow queries"})
        row.status = status
        row.analysis_context = analysis_context
        if status == "COMPLETED":
            row.completed_at = datetime.now(timezone.utc)
        if updated_ago is not None:
            row.updated_at = datetime.now(timezone.utc) - updated_ago
        with factory() as session:
            session.add(row)
            session.commit()
            made.append(row.id)
        return row.id

    def read(diagnosis_id):
        with factory() as session:
            return session.get(Diagnosis, diagnosis_id).analysis_context

    def stored_text(diagnosis_id):
        with factory() as session:
            return session.execute(
                text("SELECT analysis_context::text FROM diagnoses WHERE id = :id"), {"id": diagnosis_id}
            ).scalar()

    yield factory, add, read, stored_text
    with factory() as session:
        session.execute(delete(Diagnosis).where(Diagnosis.id.in_(made)))
        session.commit()


@pytest.mark.parametrize("status", ["COMPLETED", "FAILED"])
def test_a_finished_diagnosis_loses_the_file_contents_and_keeps_everything_else(store, status):
    factory, add, read, stored_text = store
    diagnosis_id = add(status, context())

    assert purge_raw_code(factory, diagnosis_id) == 1

    kept = read(diagnosis_id)
    assert kept["files"] == []
    assert kept["project"] == context()["project"]
    assert kept["filesRead"] == context()["filesRead"]
    assert kept["warnings"] == context()["warnings"]
    assert CODE not in stored_text(diagnosis_id)


@pytest.mark.parametrize("status", ["SPEC_DRAFT", "SPEC_LOCKED", "RUNNING"])
def test_a_diagnosis_that_is_still_in_progress_keeps_its_files(store, status):
    factory, add, read, _ = store
    diagnosis_id = add(status, context())

    assert purge_raw_code(factory, diagnosis_id) == 0
    assert read(diagnosis_id)["files"][0]["content"] == CODE


def test_only_the_named_diagnosis_is_touched(store):
    factory, add, read, _ = store
    target, other = add("COMPLETED", context()), add("COMPLETED", context())

    purge_raw_code(factory, target)

    assert read(target)["files"] == []
    assert read(other)["files"][0]["content"] == CODE


def test_purging_twice_or_with_nothing_stored_changes_nothing(store):
    factory, add, read, _ = store
    first = add("COMPLETED", context())
    purge_raw_code(factory, first)

    assert purge_raw_code(factory, first) == 0
    for odd in (None, {}, {"project": {}}, {"files": []}, {"files": "not a list"}, {"files": None}):
        diagnosis_id = add("COMPLETED", odd)
        assert purge_raw_code(factory, diagnosis_id) == 0
        assert read(diagnosis_id) == odd


def test_the_sweep_empties_every_finished_diagnosis(store):
    factory, add, read, _ = store
    ids = [add("COMPLETED", context()), add("FAILED", context())]

    assert purge_stale_raw_code(factory) >= 2

    assert all(read(i)["files"] == [] for i in ids)


def test_the_sweep_leaves_a_recent_run_alone(store):
    factory, add, read, _ = store
    running = add("RUNNING", context())

    purge_stale_raw_code(factory)

    assert read(running)["files"][0]["content"] == CODE


@pytest.mark.parametrize("status", ["SPEC_LOCKED", "RUNNING"])
def test_the_sweep_empties_a_run_that_was_interrupted_long_ago(store, status):
    factory, add, read, stored_text = store
    stuck = add(status, context(), updated_ago=timedelta(hours=2))

    assert purge_stale_raw_code(factory) >= 1

    assert read(stuck)["files"] == []
    assert CODE not in stored_text(stuck)
    assert read(stuck)["project"] == context()["project"]


def test_the_sweep_uses_the_time_it_is_given(store):
    factory, add, read, _ = store
    running = add("RUNNING", context())

    purge_stale_raw_code(factory, now=datetime.now(timezone.utc) + timedelta(minutes=59))
    assert read(running)["files"] != []

    purge_stale_raw_code(factory, now=datetime.now(timezone.utc) + timedelta(hours=1, minutes=1))
    assert read(running)["files"] == []


def test_the_sweep_ignores_rows_it_cannot_use(store):
    factory, add, read, _ = store
    odd = [add("COMPLETED", None), add("COMPLETED", {"files": "x"}), add("FAILED", {"project": {}})]

    purge_stale_raw_code(factory)

    assert read(odd[1]) == {"files": "x"} and read(odd[2]) == {"project": {}}


def test_purging_does_not_change_the_diagnosis_itself(store):
    factory, add, _, _ = store
    diagnosis_id = add("COMPLETED", context())
    with factory() as session:
        before = session.get(Diagnosis, diagnosis_id)
        values = (before.status, before.completed_at, before.request_payload, before.draft_spec_payload)

    purge_raw_code(factory, diagnosis_id)

    with factory() as session:
        after = session.get(Diagnosis, diagnosis_id)
        assert (after.status, after.completed_at, after.request_payload, after.draft_spec_payload) == values
