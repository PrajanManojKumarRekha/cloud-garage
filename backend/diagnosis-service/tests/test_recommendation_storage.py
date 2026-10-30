"""Store a complete recommendation list against a confirmed spec in PostgreSQL."""

import copy
from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest
from alembic import command
from jsonschema import ValidationError
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.recommendations.context import Component, ProjectContext
from app.spec.defaults import default_spec
from app.spec.locking import lock_spec
from app.storage.models import Diagnosis, LockedSpecRecord, RecommendationRecord
from app.storage.recommendations import (
    InvalidRecommendations, RecommendationStorageError, get_recommendations, save_recommendations,
)
from app.storage.specs import save_locked_spec
from test_storage import database, new_diagnosis, session


pytestmark = pytest.mark.storage
COMPONENT = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
PROJECT = ProjectContext(goal="Reduce latency", repo_summary="Shop", files=[],
                         components=[Component(id=COMPONENT, name="database")])


def recommendation_list():
    return {"recommendations": [{
        "rank": rank, "title": f"Improvement {rank}",
        "bottleneck": {"type": "database", "componentId": COMPONENT},
        "rationale": "Queries are slow", "proposedChange": "Add an index",
        "strategy": "indexing", "expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": 10},
        "synergiesWith": [], "conflictsWith": [], "evidence": [],
    } for rank in range(1, 6)]}


def prepare(session):
    diagnosis = new_diagnosis(session)
    locked = lock_spec(default_spec(), lambda: datetime(2026, 10, 26, 12, tzinfo=timezone.utc))
    save_locked_spec(session, diagnosis.id, locked)
    return diagnosis, locked


def test_committed_list_survives_new_session(database):
    engine, _ = database
    diagnosis_id = None
    raw = recommendation_list()
    raw["recommendations"].reverse()
    try:
        with Session(engine) as session, session.begin():
            diagnosis, locked = prepare(session)
            diagnosis_id = diagnosis.id
            save_recommendations(session, diagnosis.id, raw, PROJECT, spec_hash=locked.spec_hash)
            assert diagnosis.status == "SPEC_DRAFT"
        with Session(engine) as session:
            assert get_recommendations(session, diagnosis_id) == recommendation_list()
            assert len(session.get(Diagnosis, diagnosis_id).recommendations) == 5
            rows = session.scalars(select(RecommendationRecord).where(
                RecommendationRecord.diagnosis_id == diagnosis_id)).all()
            assert all(row.component_id == UUID(COMPONENT) and row.bottleneck_type == "database" for row in rows)
    finally:
        if diagnosis_id is not None:
            with engine.begin() as connection:
                connection.execute(RecommendationRecord.__table__.delete().where(RecommendationRecord.diagnosis_id == diagnosis_id))
                connection.execute(LockedSpecRecord.__table__.delete().where(LockedSpecRecord.diagnosis_id == diagnosis_id))
                connection.execute(Diagnosis.__table__.delete().where(Diagnosis.id == diagnosis_id))


def test_missing_diagnosis_or_locked_spec_is_rejected(session):
    for diagnosis_id in [uuid4(), new_diagnosis(session).id]:
        with pytest.raises(RecommendationStorageError, match="locked spec"):
            save_recommendations(session, diagnosis_id, recommendation_list(), PROJECT, spec_hash="sha256:" + "a" * 64)
    assert get_recommendations(session, uuid4()) is None


def test_different_source_spec_is_rejected(session):
    diagnosis, _ = prepare(session)
    with pytest.raises(RecommendationStorageError, match="hash"):
        save_recommendations(session, diagnosis.id, recommendation_list(), PROJECT, spec_hash="sha256:" + "a" * 64)
    assert get_recommendations(session, diagnosis.id) is None


@pytest.mark.parametrize("case", ["too_few", "too_many", "duplicate_rank", "unknown_component", "unmeasured_metric", "self_conflict", "empty_title"])
def test_invalid_list_saves_nothing(session, case):
    diagnosis, locked = prepare(session)
    raw = recommendation_list()
    first = raw["recommendations"][0]
    if case == "too_few":
        raw["recommendations"].pop()
    elif case == "too_many":
        raw["recommendations"].append(copy.deepcopy(first))
    elif case == "duplicate_rank":
        first["rank"] = 2
    elif case == "unknown_component":
        first["bottleneck"]["componentId"] = str(uuid4())
    elif case == "unmeasured_metric":
        first["expectedGain"]["metric"] = "throughput"
    elif case == "self_conflict":
        first["conflictsWith"] = [1]
    else:
        first["title"] = ""
    with pytest.raises(InvalidRecommendations) as error:
        save_recommendations(session, diagnosis.id, raw, PROJECT, spec_hash=locked.spec_hash)
    assert error.value.problems
    assert get_recommendations(session, diagnosis.id) is None


def test_second_save_cannot_replace_existing_findings(session):
    diagnosis, locked = prepare(session)
    save_recommendations(session, diagnosis.id, recommendation_list(), PROJECT, spec_hash=locked.spec_hash)
    changed = recommendation_list()
    changed["recommendations"][0]["title"] = "Replacement"
    with pytest.raises(RecommendationStorageError, match="already"):
        save_recommendations(session, diagnosis.id, changed, PROJECT, spec_hash=locked.spec_hash)
    assert get_recommendations(session, diagnosis.id) == recommendation_list()


def test_same_ranks_and_bottlenecks_allowed_across_diagnoses(session):
    for _ in range(2):
        diagnosis, locked = prepare(session)
        save_recommendations(session, diagnosis.id, recommendation_list(), PROJECT, spec_hash=locked.spec_hash)
    assert session.scalar(select(func.count()).select_from(RecommendationRecord)) == 10


def test_input_is_copied_and_component_case_is_preserved(session):
    diagnosis, locked = prepare(session)
    raw = recommendation_list()
    raw["recommendations"][0]["bottleneck"]["componentId"] = COMPONENT.upper()
    save_recommendations(session, diagnosis.id, raw, PROJECT, spec_hash=locked.spec_hash)
    raw["recommendations"][0]["title"] = "Changed later"
    stored = get_recommendations(session, diagnosis.id)
    assert stored["recommendations"][0]["title"] == "Improvement 1"
    assert stored["recommendations"][0]["bottleneck"]["componentId"] == COMPONENT.upper()


@pytest.mark.parametrize("change", ["rank", "type", "component", "missing_component"])
def test_database_rejects_mismatched_lookup_fields(session, change):
    diagnosis, _ = prepare(session)
    payload = recommendation_list()["recommendations"][0]
    values = dict(diagnosis_id=diagnosis.id, rank=1, payload=payload,
                  bottleneck_type="database", component_id=UUID(COMPONENT))
    if change == "rank":
        values["rank"] = 2
    elif change == "type":
        values["bottleneck_type"] = "cpu"
    elif change == "component":
        values["component_id"] = uuid4()
    else:
        del payload["bottleneck"]["componentId"]
    with pytest.raises(IntegrityError):
        session.execute(RecommendationRecord.__table__.insert().values(**values))


def test_database_requires_locked_spec_even_for_direct_insert(session):
    diagnosis = new_diagnosis(session)
    with pytest.raises(IntegrityError):
        session.execute(RecommendationRecord.__table__.insert().values(
            diagnosis_id=diagnosis.id, rank=1, payload=recommendation_list()["recommendations"][0],
            bottleneck_type="database", component_id=UUID(COMPONENT),
        ))


def test_insert_failure_leaves_no_partial_list(session):
    diagnosis, locked = prepare(session)
    session.execute(text("""
        CREATE FUNCTION test_reject_last_recommendation() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF NEW.rank = 5 THEN RAISE EXCEPTION 'test insert failure' USING ERRCODE='23514'; END IF;
            RETURN NEW;
        END; $$
    """))
    session.execute(text("""
        CREATE TRIGGER test_fail_last BEFORE INSERT ON recommendations
        FOR EACH ROW EXECUTE FUNCTION test_reject_last_recommendation()
    """))
    with pytest.raises(IntegrityError, match="test insert failure"):
        save_recommendations(session, diagnosis.id, recommendation_list(), PROJECT, spec_hash=locked.spec_hash)
    assert get_recommendations(session, diagnosis.id) is None
    assert session.get(Diagnosis, diagnosis.id) is not None
    # The surrounding fixture transaction rolls back the test-only trigger/function.


def test_outer_transaction_can_undo_successful_save(database):
    engine, _ = database
    diagnosis_id = None
    with pytest.raises(RuntimeError, match="cancel"):
        with Session(engine) as session, session.begin():
            diagnosis, locked = prepare(session)
            diagnosis_id = diagnosis.id
            save_recommendations(session, diagnosis.id, recommendation_list(), PROJECT, spec_hash=locked.spec_hash)
            raise RuntimeError("cancel")
    with Session(engine) as session:
        assert get_recommendations(session, diagnosis_id) is None
        assert session.get(Diagnosis, diagnosis_id) is None


def test_partial_raw_list_is_not_returned_as_valid(session):
    diagnosis, _ = prepare(session)
    session.add(RecommendationRecord(diagnosis_id=diagnosis.id, rank=1,
        payload=recommendation_list()["recommendations"][0], bottleneck_type="database", component_id=UUID(COMPONENT)))
    session.flush()
    with pytest.raises(ValidationError):
        get_recommendations(session, diagnosis.id)


def test_upgrade_from_locked_spec_migration_preserves_records(database):
    engine, config = database
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "0002_locked_specs")
        diagnosis_id = uuid4()
        locked = lock_spec(default_spec())
        connection.execute(Diagnosis.__table__.insert().values(id=diagnosis_id, project_id=uuid4(), owner_id=uuid4(), request_payload={"goal": "existing"}))
        connection.execute(LockedSpecRecord.__table__.insert().values(diagnosis_id=diagnosis_id, spec_payload=locked.spec, spec_hash=locked.spec_hash, locked_at=datetime.fromisoformat(locked.locked_at)))
        command.upgrade(config, "head")
        assert connection.scalar(select(LockedSpecRecord.spec_hash).where(LockedSpecRecord.diagnosis_id == diagnosis_id)) == locked.spec_hash
        command.check(config)
        connection.execute(LockedSpecRecord.__table__.delete().where(LockedSpecRecord.diagnosis_id == diagnosis_id))
        connection.execute(Diagnosis.__table__.delete().where(Diagnosis.id == diagnosis_id))
