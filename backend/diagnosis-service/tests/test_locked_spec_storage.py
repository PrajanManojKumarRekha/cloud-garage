"""Persist confirmed specs without changing their contract or fingerprint."""

import copy
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from alembic import command
from jsonschema import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.spec.contracts import load_validator
from app.spec.defaults import default_spec
from app.spec.locking import LockedSpec, SpecHashMismatch, hash_spec, lock_spec, verify_lock
from app.spec.validation import SpecValidationError
from app.storage.models import Diagnosis, LockedSpecRecord
from app.storage.specs import get_locked_spec, save_locked_spec
from test_storage import database, new_diagnosis, session  # Shared PostgreSQL fixtures.


pytestmark = pytest.mark.storage


def confirmed_spec():
    # Default settings are used as test data, not automatically confirmed for users.
    return lock_spec(default_spec(), lambda: datetime(2026, 10, 26, 12, 0, tzinfo=timezone.utc))


def test_locked_spec_survives_commit_and_new_session(database):
    engine, _ = database
    diagnosis_id = uuid4()
    original = confirmed_spec()
    try:
        with Session(engine) as session, session.begin():
            diagnosis = new_diagnosis(session, id=diagnosis_id)
            save_locked_spec(session, diagnosis.id, original)
            assert diagnosis.status == "SPEC_DRAFT"  # Confirmation workflow owns status changes.
        with Session(engine) as session:
            retrieved = get_locked_spec(session, diagnosis_id)
            assert retrieved.to_dict() == original.to_dict()
            verify_lock(retrieved)
            load_validator("locked-benchmark-spec.schema.json").validate(retrieved.to_dict())
            assert session.get(Diagnosis, diagnosis_id).locked_spec.spec_hash == original.spec_hash
    finally:
        with engine.begin() as connection:
            connection.execute(LockedSpecRecord.__table__.delete().where(LockedSpecRecord.diagnosis_id == diagnosis_id))
            connection.execute(Diagnosis.__table__.delete().where(Diagnosis.id == diagnosis_id))


def test_missing_spec_returns_none(session):
    assert get_locked_spec(session, new_diagnosis(session).id) is None
    assert get_locked_spec(session, uuid4()) is None


def test_spec_requires_an_existing_diagnosis(session):
    with pytest.raises(IntegrityError):
        save_locked_spec(session, uuid4(), confirmed_spec())


def test_diagnosis_cannot_have_two_locked_specs(session):
    diagnosis = new_diagnosis(session)
    save_locked_spec(session, diagnosis.id, confirmed_spec())
    session.expunge_all()
    with pytest.raises(IntegrityError):
        save_locked_spec(session, diagnosis.id, confirmed_spec())


def test_different_diagnoses_can_share_a_spec_hash(session):
    locked = confirmed_spec()
    first, second = new_diagnosis(session), new_diagnosis(session)
    save_locked_spec(session, first.id, locked)
    save_locked_spec(session, second.id, locked)
    assert get_locked_spec(session, first.id).spec_hash == get_locked_spec(session, second.id).spec_hash


def test_mismatched_hash_is_rejected_before_writing(session):
    diagnosis = new_diagnosis(session)
    locked = confirmed_spec()
    tampered = copy.deepcopy(locked.spec)
    tampered["seed"] += 1
    with pytest.raises(SpecHashMismatch):
        save_locked_spec(session, diagnosis.id, LockedSpec(tampered, locked.spec_hash, locked.locked_at))
    assert get_locked_spec(session, diagnosis.id) is None


@pytest.mark.parametrize("locked_at", ["not-a-date", "2026-99-26T12:00:00Z", "2026-10-26T12:00:00"])
def test_invalid_confirmation_time_is_rejected(session, locked_at):
    diagnosis = new_diagnosis(session)
    locked = confirmed_spec()
    with pytest.raises((ValidationError, ValueError)):
        save_locked_spec(session, diagnosis.id, LockedSpec(locked.spec, locked.spec_hash, locked_at))
    assert get_locked_spec(session, diagnosis.id) is None


def test_invalid_spec_shape_is_rejected(session):
    diagnosis = new_diagnosis(session)
    invalid = {**default_spec(), "runs": 2}
    with pytest.raises(ValidationError):
        save_locked_spec(session, diagnosis.id, LockedSpec(invalid, hash_spec(invalid), confirmed_spec().locked_at))
    assert get_locked_spec(session, diagnosis.id) is None


def test_cross_field_spec_errors_are_rejected(session):
    diagnosis = new_diagnosis(session)
    invalid = {**default_spec(), "weights": {"throughput": 1}}
    with pytest.raises(SpecValidationError):
        save_locked_spec(session, diagnosis.id, LockedSpec(invalid, hash_spec(invalid), confirmed_spec().locked_at))


@pytest.mark.parametrize("assignment", [
    "spec_payload = jsonb_set(spec_payload, '{seed}', '42'::jsonb)",
    "spec_hash = 'sha256:' || repeat('a', 64)",
    "locked_at = locked_at + interval '1 second'",
])
def test_database_rejects_locked_record_edits(session, assignment):
    diagnosis = new_diagnosis(session)
    save_locked_spec(session, diagnosis.id, confirmed_spec())
    # Assignment fragments are fixed test cases, never user-supplied SQL.
    with pytest.raises(IntegrityError, match="immutable"):
        session.execute(text(f"UPDATE locked_specs SET {assignment} WHERE diagnosis_id=:id"), {"id": diagnosis.id})


def test_database_rejects_orm_updates_too(session):
    diagnosis = new_diagnosis(session)
    row = save_locked_spec(session, diagnosis.id, confirmed_spec())
    row.spec_payload = {**row.spec_payload, "seed": 42}
    with pytest.raises(IntegrityError, match="immutable"):
        session.flush()


def test_save_does_not_share_mutable_input_objects(session):
    diagnosis = new_diagnosis(session)
    original = confirmed_spec()
    row = save_locked_spec(session, diagnosis.id, original)
    original.spec["seed"] = 99
    assert row.spec_payload["seed"] == 0
    assert get_locked_spec(session, diagnosis.id).spec["seed"] == 0


def test_read_verifies_hash_even_for_records_inserted_outside_helper(session):
    diagnosis = new_diagnosis(session)
    locked = confirmed_spec()
    session.add(LockedSpecRecord(
        diagnosis_id=diagnosis.id, spec_payload=locked.spec,
        spec_hash="sha256:" + "a" * 64, locked_at=datetime.now(timezone.utc),
    ))
    session.flush()
    with pytest.raises(SpecHashMismatch):
        get_locked_spec(session, diagnosis.id)


def test_locked_spec_rolls_back_with_parent_transaction(database):
    engine, _ = database
    diagnosis_id = uuid4()
    with pytest.raises(RuntimeError, match="cancel"):
        with Session(engine) as session, session.begin():
            diagnosis = new_diagnosis(session, id=diagnosis_id)
            save_locked_spec(session, diagnosis.id, confirmed_spec())
            raise RuntimeError("cancel")
    with Session(engine) as session:
        assert session.get(Diagnosis, diagnosis_id) is None
        assert get_locked_spec(session, diagnosis_id) is None


def test_upgrade_preserves_existing_diagnosis_and_job(database):
    engine, config = database
    diagnosis_id, project_id, owner_id, job_id = uuid4(), uuid4(), uuid4(), uuid4()
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "0001_diagnosis_and_jobs")
        connection.execute(Diagnosis.__table__.insert().values(
            id=diagnosis_id, project_id=project_id, owner_id=owner_id,
            request_payload={"goal": "Existing investigation"},
        ))
        connection.execute(text("""
            INSERT INTO diagnosis_jobs (id, diagnosis_id, project_id, retry_limit)
            VALUES (:job, :diagnosis, :project, 2)
        """), {"job": job_id, "diagnosis": diagnosis_id, "project": project_id})
        command.upgrade(config, "head")
        assert connection.scalar(text("SELECT status FROM diagnoses WHERE id=:id"), {"id": diagnosis_id}) == "SPEC_DRAFT"
        assert connection.scalar(text("SELECT retry_limit FROM diagnosis_jobs WHERE id=:id"), {"id": job_id}) == 2
        command.check(config)
        connection.execute(text("DELETE FROM diagnosis_jobs WHERE id=:id"), {"id": job_id})
        connection.execute(Diagnosis.__table__.delete().where(Diagnosis.id == diagnosis_id))
