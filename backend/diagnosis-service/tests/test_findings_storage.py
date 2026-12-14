"""Saved findings keep the evidence readable after the project's code is deleted. PostgreSQL only."""

from uuid import uuid4

import pytest
from alembic import command
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.raw_code import purge_raw_code
from app.recommendations.findings import Finding
from app.storage.database import DATABASE_SCHEMA, create_session_factory
from app.storage.findings import get_findings, save_findings
from app.storage.models import Diagnosis, DiagnosisFindingRecord
from test_storage import database, new_diagnosis, session  # noqa: F401  (fixtures)

pytestmark = pytest.mark.storage

COMPONENT = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
FINDINGS = [
    Finding("public.orders(customer_id)", "unindexedForeignKey", COMPONENT,
            "foreign key (customer_id) -> customers(id) has no index that starts with these columns"),
    Finding("public.audit", "missingPrimaryKey", None, "table has no primary key column"),
    Finding("app/checkout.py:12", "queryInLoop", COMPONENT, "execute() is called inside a loop, once per item"),
]


def test_saved_findings_are_read_back_in_detected_order(session):
    diagnosis = new_diagnosis(session)
    assert save_findings(session, diagnosis.id, FINDINGS) == 3
    session.expire_all()
    assert get_findings(session, diagnosis.id) == FINDINGS


def test_a_diagnosis_with_no_findings_saves_none(session):
    diagnosis = new_diagnosis(session)
    assert save_findings(session, diagnosis.id, []) == 0
    assert get_findings(session, diagnosis.id) == []
    assert session.scalar(select(DiagnosisFindingRecord.key).where(
        DiagnosisFindingRecord.diagnosis_id == diagnosis.id)) is None


def test_findings_are_kept_per_diagnosis(session):
    first, second = new_diagnosis(session), new_diagnosis(session)
    save_findings(session, first.id, FINDINGS[:2])
    save_findings(session, second.id, FINDINGS[2:])
    assert get_findings(session, first.id) == FINDINGS[:2]
    assert get_findings(session, second.id) == FINDINGS[2:]
    assert get_findings(session, uuid4()) == []


def test_the_same_finding_twice_is_saved_once(session):
    diagnosis = new_diagnosis(session)
    assert save_findings(session, diagnosis.id, FINDINGS + FINDINGS[:1]) == 3
    assert get_findings(session, diagnosis.id) == FINDINGS


def test_findings_that_share_a_key_in_different_components_are_all_kept(session):
    other = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
    detail = "table has no primary key column"
    same_table = [Finding("public.orders", "missingPrimaryKey", COMPONENT, detail),
                  Finding("public.orders", "missingPrimaryKey", other, detail),
                  Finding("public.orders", "missingPrimaryKey", None, detail)]
    diagnosis = new_diagnosis(session)

    assert save_findings(session, diagnosis.id, same_table) == 3
    session.expire_all()

    assert get_findings(session, diagnosis.id) == same_table  # each with its own component, in detected order


def test_a_repeat_of_a_shared_key_is_still_saved_once(session):
    other = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
    detail = "table has no primary key column"
    first = Finding("public.orders", "missingPrimaryKey", COMPONENT, detail)
    second = Finding("public.orders", "missingPrimaryKey", other, detail)
    diagnosis = new_diagnosis(session)

    assert save_findings(session, diagnosis.id, [first, second, first, second]) == 2
    assert get_findings(session, diagnosis.id) == [first, second]


def test_an_unknown_kind_is_refused(session):
    diagnosis = new_diagnosis(session)
    with pytest.raises(IntegrityError):
        save_findings(session, diagnosis.id, [Finding("x", "somethingElse", None, "detail")])


def test_findings_need_an_existing_diagnosis(session):
    with pytest.raises(IntegrityError):
        save_findings(session, uuid4(), FINDINGS[:1])


def test_findings_stay_readable_after_the_code_is_deleted(database):  # noqa: F811
    engine, _ = database
    factory = create_session_factory(engine)
    code = "def secret(): return 42  # proprietary"
    with factory.begin() as session:
        row = Diagnosis(project_id=uuid4(), owner_id=uuid4(), request_payload={"goal": "faster"},
                        analysis_context={"files": [{"path": "app/checkout.py", "content": code}]},
                        status="COMPLETED", completed_at=text("clock_timestamp()"))
        session.add(row)
        session.flush()
        diagnosis_id = row.id
        save_findings(session, diagnosis_id, FINDINGS)
    try:
        assert purge_raw_code(factory, diagnosis_id) == 1
        with factory() as session:
            assert session.get(Diagnosis, diagnosis_id).analysis_context["files"] == []
            assert get_findings(session, diagnosis_id) == FINDINGS
            stored = session.execute(text("SELECT string_agg(f::text, ' ') FROM diagnosis_findings f "
                                          "WHERE diagnosis_id = :id"), {"id": diagnosis_id}).scalar()
            assert "proprietary" not in stored
    finally:
        with Session(engine) as session, session.begin():
            session.execute(DiagnosisFindingRecord.__table__.delete().where(
                DiagnosisFindingRecord.diagnosis_id == diagnosis_id))
            session.execute(Diagnosis.__table__.delete().where(Diagnosis.id == diagnosis_id))


def test_migration_0011_identifies_a_finding_by_its_place_and_can_go_back(database):  # noqa: F811
    engine, config = database
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "0010_variant_code_changes")
        assert inspect(connection).get_pk_constraint("diagnosis_findings", schema=DATABASE_SCHEMA)[
            "constrained_columns"] == ["diagnosis_id", "key"]
        command.upgrade(config, "head")
        assert inspect(connection).get_pk_constraint("diagnosis_findings", schema=DATABASE_SCHEMA)[
            "constrained_columns"] == ["diagnosis_id", "position"]
        command.check(config)


def test_migration_0009_upgrades_and_downgrades_cleanly(database):  # noqa: F811
    engine, config = database
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "0008_sandbox_resource_metadata")
        assert not inspect(connection).has_table("diagnosis_findings", schema=DATABASE_SCHEMA)
        command.upgrade(config, "head")
        assert inspect(connection).has_table("diagnosis_findings", schema=DATABASE_SCHEMA)
        command.check(config)
