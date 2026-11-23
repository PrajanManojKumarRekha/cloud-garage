"""The commit a diagnosis was benchmarked on: saved by the sandbox run, shown in the result. PostgreSQL only."""

import pytest
from alembic import command
from jsonschema import ValidationError
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from app.spec.contracts import load_validator
from app.storage.database import DATABASE_SCHEMA
from app.storage.models import DiagnosisSourceRecord
from app.storage.results import complete_diagnosis, get_diagnosis_result
from app.storage.sources import MAX_REF_CHARS, get_repository_source, record_repository_source
from test_evidence_storage import diagnose
from test_jobs_runner import factory  # noqa: F401  (fixture)
from test_result_storage import ready
from test_storage import database, new_diagnosis, session  # noqa: F401  (PostgreSQL fixtures)

pytestmark = pytest.mark.storage

SHA = "7fd1a60b01f91b314f59955a4e4d4e80d8edf11d"
OTHER_SHA = "24266f66df3988c2a9a99ccc9b6efc0d4b14f873"
SNAPSHOT = {"commitSha": SHA, "ref": "main", "provider": "github"}


def count(session, diagnosis_id) -> int:
    return session.scalar(select(func.count()).select_from(DiagnosisSourceRecord).where(
        DiagnosisSourceRecord.diagnosis_id == diagnosis_id))


def test_the_recorded_commit_is_read_back(session):
    diagnosis = new_diagnosis(session)

    record_repository_source(session, diagnosis.id, commit_sha=SHA, ref="main", provider="github")

    assert get_repository_source(session, diagnosis.id) == SNAPSHOT


def test_nothing_recorded_reads_as_nothing(session):
    assert get_repository_source(session, new_diagnosis(session).id) is None


def test_a_retried_job_replaces_what_the_first_attempt_recorded(session):
    diagnosis = new_diagnosis(session)
    record_repository_source(session, diagnosis.id, commit_sha=SHA, ref="main", provider="github")

    record_repository_source(session, diagnosis.id, commit_sha=OTHER_SHA, ref="develop", provider="bitbucket")
    session.expire_all()

    assert get_repository_source(session, diagnosis.id) == {
        "commitSha": OTHER_SHA, "ref": "develop", "provider": "bitbucket"}
    assert count(session, diagnosis.id) == 1


def test_an_older_service_that_names_no_commit_still_records_the_ref(session):
    diagnosis = new_diagnosis(session)

    record_repository_source(session, diagnosis.id, commit_sha=None, ref="main", provider=None)

    assert get_repository_source(session, diagnosis.id) == {"ref": "main"}


def test_a_row_with_nothing_in_it_reads_as_nothing(session):
    diagnosis = new_diagnosis(session)

    record_repository_source(session, diagnosis.id, commit_sha=None, ref=None, provider=None)

    assert get_repository_source(session, diagnosis.id) is None


def test_a_very_long_ref_is_cut_to_fit(session):
    diagnosis = new_diagnosis(session)

    record_repository_source(session, diagnosis.id, commit_sha=SHA, ref="b" * 400, provider="github")

    assert len(get_repository_source(session, diagnosis.id)["ref"]) == MAX_REF_CHARS


@pytest.mark.parametrize("values", [
    {"commit_sha": "abc", "ref": "main", "provider": "github"},
    {"commit_sha": SHA.upper(), "ref": "main", "provider": "github"},
    {"commit_sha": SHA, "ref": "main", "provider": "gitlab"},
], ids=["short commit", "upper-case commit", "unknown provider"])
def test_the_database_refuses_a_commit_or_provider_that_cannot_be_right(session, values):
    diagnosis = new_diagnosis(session)

    with pytest.raises(IntegrityError):
        with session.begin_nested():
            record_repository_source(session, diagnosis.id, **values)


def test_deleting_a_diagnosis_takes_its_record_with_it(session):
    diagnosis = new_diagnosis(session)
    record_repository_source(session, diagnosis.id, commit_sha=SHA, ref="main", provider="github")
    diagnosis_id = diagnosis.id

    session.delete(diagnosis)
    session.flush()

    assert count(session, diagnosis_id) == 0


@pytest.mark.asyncio
async def test_a_sandbox_result_shows_the_commit_it_was_measured_on(factory):  # noqa: F811
    diagnosis_id = await diagnose(factory)
    with factory[0].begin() as session:
        record_repository_source(session, diagnosis_id, commit_sha=SHA, ref="main", provider="github")

    with factory[0]() as session:
        result = get_diagnosis_result(session, diagnosis_id)

    assert result["source"] == "sandbox"
    assert result["repositorySnapshot"] == SNAPSHOT
    load_validator("diagnosis-result.schema.json").validate(result)


@pytest.mark.asyncio
async def test_a_sandbox_result_with_nothing_recorded_has_no_snapshot(factory):  # noqa: F811
    diagnosis_id = await diagnose(factory)

    with factory[0]() as session:
        result = get_diagnosis_result(session, diagnosis_id)

    assert result["source"] == "sandbox"
    assert "repositorySnapshot" not in result


def test_a_result_that_was_not_measured_in_a_sandbox_never_shows_one(session):
    diagnosis, job, raw = ready(session)
    complete_diagnosis(session, diagnosis.id, job.id, raw)
    record_repository_source(session, diagnosis.id, commit_sha=SHA, ref="main", provider="github")

    result = get_diagnosis_result(session, diagnosis.id)

    assert result["source"] == "simulated"
    assert "repositorySnapshot" not in result


@pytest.mark.parametrize("snapshot, valid", [
    (SNAPSHOT, True),
    ({"ref": "main"}, True),
    ({"commitSha": SHA}, True),
    ({"commitSha": SHA[:39]}, False),
    ({"commitSha": SHA.upper()}, False),
    ({"provider": "gitlab"}, False),
    ({"ref": ""}, False),
    ({}, False),
    ({**SNAPSHOT, "code": "def f(): ..."}, False),
], ids=["complete", "only a ref", "only a commit", "short commit", "upper-case commit", "unknown provider",
        "empty ref", "empty", "extra field"])
def test_the_result_contract_accepts_only_a_snapshot_that_can_be_right(session, snapshot, valid):
    _, _, raw = ready(session)
    validator = load_validator("diagnosis-result.schema.json")

    if valid:
        validator.validate({**raw, "repositorySnapshot": snapshot})
    else:
        with pytest.raises(ValidationError):
            validator.validate({**raw, "repositorySnapshot": snapshot})


def test_a_result_without_a_snapshot_is_still_valid(session):
    _, _, raw = ready(session)

    load_validator("diagnosis-result.schema.json").validate(raw)


def test_migration_0012_upgrades_and_downgrades_cleanly(database):  # noqa: F811
    engine, config = database
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "0011_findings_share_keys")
        assert not inspect(connection).has_table("diagnosis_sources", schema=DATABASE_SCHEMA)
        command.upgrade(config, "head")
        assert inspect(connection).has_table("diagnosis_sources", schema=DATABASE_SCHEMA)
        command.check(config)
