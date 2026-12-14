"""Exercise real PostgreSQL migrations and persistence without provider calls."""

import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.storage.database import DATABASE_SCHEMA, create_database_engine, create_session_factory
from app.storage.models import Diagnosis, DiagnosisJob


pytestmark = pytest.mark.storage
SERVICE = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def database():
    url = os.environ.get("DIAGNOSIS_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set DIAGNOSIS_TEST_DATABASE_URL to an isolated PostgreSQL test database")
    parsed = make_url(url)
    if parsed.host not in {"127.0.0.1", "localhost"} or parsed.database != "garage_diagnosis_test":
        pytest.fail("Storage tests require localhost database garage_diagnosis_test")
    bootstrap_engine = create_engine(url)
    try:
        with bootstrap_engine.begin() as connection:
            connection.exec_driver_sql(f"CREATE SCHEMA IF NOT EXISTS {DATABASE_SCHEMA}")
    finally:
        bootstrap_engine.dispose()
    engine = create_database_engine(url)
    config = Config(str(SERVICE / "alembic.ini"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        command.upgrade(config, "head")
    yield engine, config
    engine.dispose()


@pytest.fixture
def session(database):
    engine, _ = database
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(bind=connection) as session:
            yield session
        if transaction.is_active:
            transaction.rollback()


def new_diagnosis(session, **values):
    row = Diagnosis(project_id=uuid4(), owner_id=uuid4(), request_payload={"goal": "Find slow queries"})
    for name, value in values.items():
        setattr(row, name, value)
    session.add(row)
    session.flush()
    return row


def new_job(session, diagnosis, **values):
    row = DiagnosisJob(diagnosis=diagnosis, retry_limit=2)
    for name, value in values.items():
        setattr(row, name, value)
    session.add(row)
    session.flush()
    return row


def test_migrations_create_tables_and_match_models(database):
    engine, config = database
    schema_tables = set(inspect(engine).get_table_names(schema=DATABASE_SCHEMA))
    assert {"diagnoses", "diagnosis_jobs", "alembic_version"} <= schema_tables
    assert inspect(engine).has_table("alembic_version", schema=DATABASE_SCHEMA)
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.check(config)


def test_save_read_relationship_and_timestamps(session):
    diagnosis = new_diagnosis(session, analysis_context={"revision": "abc123", "components": []})
    job = new_job(session, diagnosis)
    diagnosis_id, job_id = diagnosis.id, job.id
    session.expunge_all()
    saved = session.scalar(select(Diagnosis).where(Diagnosis.id == diagnosis_id))
    assert saved.request_payload == {"goal": "Find slow queries"}
    assert saved.analysis_context["revision"] == "abc123"
    assert saved.status == "SPEC_DRAFT"
    assert saved.created_at.tzinfo is not None
    assert saved.updated_at.tzinfo is not None
    assert saved.completed_at is None
    assert [job.id for job in saved.jobs] == [job_id]
    assert saved.jobs[0].project_id == saved.project_id
    assert saved.jobs[0].status == "QUEUED"
    assert saved.jobs[0].attempt_count == 0
    assert saved.jobs[0].queued_at.tzinfo is not None


def test_retry_keeps_job_id_and_allows_replacement_after_failure(session):
    diagnosis = new_diagnosis(session)
    job = new_job(session, diagnosis)
    job_id = job.id
    now = datetime.now(timezone.utc)
    job.status, job.attempt_count, job.started_at = "RUNNING", 1, now
    session.flush()
    job.status, job.error_code, job.error_message = "RETRYING", "TIMEOUT", "Provider timed out"
    job.next_retry_at = now
    session.flush()
    job.status, job.attempt_count, job.next_retry_at = "RUNNING", 2, None
    session.flush()
    job.status, job.completed_at = "FAILED", now
    session.flush()
    replacement = new_job(session, diagnosis)
    assert replacement.id != job_id
    assert session.get(DiagnosisJob, job_id).attempt_count == 2
    assert diagnosis.request_payload["goal"] == "Find slow queries"
    assert len(diagnosis.jobs) == 2


def test_database_rejects_second_active_job(session):
    diagnosis = new_diagnosis(session)
    new_job(session, diagnosis)
    with pytest.raises(IntegrityError):
        new_job(session, diagnosis)


@pytest.mark.parametrize("changes", [
    {"project_id": uuid4()},
    {"diagnosis_id": uuid4(), "project_id": uuid4()},
    {"status": "COMPLETE"},
    {"attempt_count": -1},
    {"retry_limit": -1},
    {"attempt_count": 4, "retry_limit": 2},
    {"status": "COMPLETED"},
    {"status": "RETRYING"},
    {"next_retry_at": datetime.now(timezone.utc)},
])
def test_database_rejects_invalid_job_records(session, changes):
    diagnosis = new_diagnosis(session)
    values = {"diagnosis_id": diagnosis.id, "project_id": diagnosis.project_id, "retry_limit": 2}
    values.update(changes)
    with pytest.raises(IntegrityError):
        session.execute(DiagnosisJob.__table__.insert().values(**values))


@pytest.mark.parametrize("changes", [
    {"status": "COMPLETE"},
    {"status": "COMPLETED"},
    {"completed_at": datetime.now(timezone.utc)},
    {"request_payload": []},
    {"analysis_context": []},
])
def test_database_rejects_invalid_diagnosis_records(session, changes):
    with pytest.raises(IntegrityError):
        new_diagnosis(session, **changes)


def test_completion_and_rollback(database):
    engine, _ = database
    diagnosis_id = uuid4()
    with pytest.raises(RuntimeError, match="abort transaction"):
        with Session(engine) as session, session.begin():
            diagnosis = new_diagnosis(session, id=diagnosis_id)
            job = new_job(session, diagnosis)
            moment = datetime.now(timezone.utc)
            diagnosis.status, diagnosis.completed_at = "COMPLETED", moment
            job.status, job.completed_at = "COMPLETED", moment
            session.flush()
            raise RuntimeError("abort transaction")
    with Session(engine) as session:
        assert session.get(Diagnosis, diagnosis_id) is None
        assert session.scalar(select(DiagnosisJob).where(DiagnosisJob.diagnosis_id == diagnosis_id)) is None


def test_database_updates_diagnosis_timestamp(session):
    diagnosis = new_diagnosis(session)
    before = diagnosis.updated_at
    session.execute(text("UPDATE diagnoses SET status='SPEC_LOCKED' WHERE id=:id"), {"id": diagnosis.id})
    session.refresh(diagnosis)
    assert diagnosis.updated_at > before


def test_committed_records_can_be_read_in_a_new_session(database):
    engine, _ = database
    sessions = create_session_factory(engine)
    diagnosis_id = uuid4()
    try:
        with sessions.begin() as session:
            diagnosis = new_diagnosis(session, id=diagnosis_id)
            job = new_job(session, diagnosis)
            job_id = job.id
            moment = datetime.now(timezone.utc)
            diagnosis.status, diagnosis.completed_at = "COMPLETED", moment
            job.status, job.completed_at, job.started_at, job.attempt_count = "COMPLETED", moment, moment, 1
        with sessions() as session:
            saved = session.get(Diagnosis, diagnosis_id)
            assert saved.status == "COMPLETED"
            assert saved.completed_at is not None
            assert saved.request_payload == {"goal": "Find slow queries"}
            saved_job = session.get(DiagnosisJob, job_id)
            assert saved_job.status == "COMPLETED"
            assert saved_job.diagnosis.id == saved.id
    finally:
        with engine.begin() as connection:
            connection.execute(DiagnosisJob.__table__.delete().where(DiagnosisJob.diagnosis_id == diagnosis_id))
            connection.execute(Diagnosis.__table__.delete().where(Diagnosis.id == diagnosis_id))


def test_downgrade_and_reapply_on_isolated_database(database):
    engine, config = database
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "base")
        assert "diagnoses" not in inspect(connection).get_table_names()
        assert "diagnosis_jobs" not in inspect(connection).get_table_names()
        command.upgrade(config, "head")
        assert "diagnosis_jobs" in inspect(connection).get_table_names()
