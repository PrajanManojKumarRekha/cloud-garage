"""Persist a complete four-variant experiment plan, without planning or execution."""

import copy
from uuid import uuid4

import pytest
from alembic import command
from jsonschema import ValidationError
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.storage.models import Diagnosis, LockedSpecRecord, RecommendationRecord, VariantRecord, VariantRecommendationRecord
from app.storage.recommendations import save_recommendations
from app.storage.variants import VariantStorageError, get_variants, save_variants
from test_recommendation_storage import PROJECT, prepare, recommendation_list
from test_storage import database, new_diagnosis, session


pytestmark = pytest.mark.storage


def plan():
    return [
        {"id": "baseline", "recommendationRanks": []},
        {"id": "sandboxA", "recommendationRanks": [1, 3]},
        {"id": "sandboxB", "recommendationRanks": [2, 4]},
        {"id": "solo", "recommendationRanks": [5]},
    ]


def prepared(session, raw=None):
    diagnosis, locked = prepare(session)
    save_recommendations(session, diagnosis.id, raw or recommendation_list(), PROJECT, spec_hash=locked.spec_hash)
    return diagnosis


def test_plan_survives_commit_and_new_session(database):
    engine, _ = database
    diagnosis_id = None
    raw = plan()[::-1]
    raw[2]["recommendationRanks"].reverse()
    try:
        with Session(engine) as session, session.begin():
            diagnosis = prepared(session)
            diagnosis_id = diagnosis.id
            save_variants(session, diagnosis.id, raw)
            assert diagnosis.status == "SPEC_DRAFT"
        with Session(engine) as session:
            assert get_variants(session, diagnosis_id) == plan()
            assert len(session.get(Diagnosis, diagnosis_id).variants) == 4
            assert session.scalar(select(func.count()).select_from(VariantRecommendationRecord).where(
                VariantRecommendationRecord.diagnosis_id == diagnosis_id)) == 5
            baseline = session.get(VariantRecord, (diagnosis_id, "baseline"))
            assert baseline.recommendation_links == []
    finally:
        if diagnosis_id:
            with engine.begin() as connection:
                for model in [VariantRecommendationRecord, VariantRecord, RecommendationRecord, LockedSpecRecord]:
                    connection.execute(model.__table__.delete().where(model.diagnosis_id == diagnosis_id))
                connection.execute(Diagnosis.__table__.delete().where(Diagnosis.id == diagnosis_id))


@pytest.mark.parametrize("case", ["missing", "no_spec", "no_recommendations"])
def test_missing_prerequisites_rejected(session, case):
    if case == "missing":
        diagnosis_id = uuid4()
    elif case == "no_spec":
        diagnosis_id = new_diagnosis(session).id
    else:
        diagnosis_id = prepare(session)[0].id
    with pytest.raises(VariantStorageError):
        save_variants(session, diagnosis_id, plan())
    assert get_variants(session, diagnosis_id) is None


@pytest.mark.parametrize("case", ["missing_variant", "duplicate_variant", "unknown_variant", "baseline_changed",
                                    "a_too_small", "solo_too_large", "repeated_rank", "duplicate_in_group", "unknown_rank"])
def test_invalid_plan_saves_nothing(session, case):
    diagnosis = prepared(session)
    raw = plan()
    if case == "missing_variant":
        raw.pop()
    elif case == "duplicate_variant":
        raw[3] = copy.deepcopy(raw[1])
    elif case == "unknown_variant":
        raw[3]["id"] = "sandboxC"
    elif case == "baseline_changed":
        raw[0]["recommendationRanks"] = [1]
    elif case == "a_too_small":
        raw[1]["recommendationRanks"] = [1]
    elif case == "solo_too_large":
        raw[3]["recommendationRanks"] = [3, 5]
    elif case == "repeated_rank":
        raw[2]["recommendationRanks"] = [3, 4]
    elif case == "duplicate_in_group":
        raw[1]["recommendationRanks"] = [1, 1]
    else:
        raw[3]["recommendationRanks"] = [6]
    with pytest.raises((VariantStorageError, ValidationError)):
        save_variants(session, diagnosis.id, raw)
    assert get_variants(session, diagnosis.id) is None


@pytest.mark.parametrize("direction", ["forward", "reverse"])
def test_conflicts_rejected_even_if_only_one_side_lists_them(session, direction):
    raw = recommendation_list()
    source, target = (0, 3) if direction == "forward" else (3, 0)
    raw["recommendations"][source]["conflictsWith"] = [target + 1]
    diagnosis = prepared(session, raw)
    grouped = plan()
    grouped[1]["recommendationRanks"] = [1, 4]
    grouped[2]["recommendationRanks"] = [2, 3]
    with pytest.raises(VariantStorageError, match="conflict"):
        save_variants(session, diagnosis.id, grouped)
    assert get_variants(session, diagnosis.id) is None


def test_existing_plan_is_not_replaced_and_input_is_not_shared(session):
    diagnosis = prepared(session)
    raw = plan()
    save_variants(session, diagnosis.id, raw)
    raw[1]["recommendationRanks"] = [4, 5]
    with pytest.raises(VariantStorageError, match="already"):
        save_variants(session, diagnosis.id, plan())
    assert get_variants(session, diagnosis.id) == plan()


def test_same_variant_names_allowed_for_different_diagnoses(session):
    for _ in range(2):
        diagnosis = prepared(session)
        save_variants(session, diagnosis.id, plan())
        assert get_variants(session, diagnosis.id) == plan()


@pytest.mark.parametrize("case", ["missing_variant", "foreign_diagnosis", "baseline", "duplicate_rank"])
def test_database_rejects_invalid_links(session, case):
    diagnosis = prepared(session)
    if case != "missing_variant":
        session.add(VariantRecord(diagnosis_id=diagnosis.id, variant_id="baseline" if case == "baseline" else "sandboxA"))
        session.flush()
    values = dict(diagnosis_id=diagnosis.id, variant_id="baseline" if case == "baseline" else "sandboxA", rank=1)
    if case == "foreign_diagnosis":
        other = prepared(session)
        values["diagnosis_id"] = other.id  # That diagnosis has no matching variant.
    if case == "duplicate_rank":
        session.execute(VariantRecommendationRecord.__table__.insert().values(**values))
    with pytest.raises(IntegrityError):
        session.execute(VariantRecommendationRecord.__table__.insert().values(**values))


def test_direct_variant_requires_locked_spec(session):
    diagnosis = new_diagnosis(session)
    with pytest.raises(IntegrityError):
        session.execute(VariantRecord.__table__.insert().values(diagnosis_id=diagnosis.id, variant_id="baseline"))


def test_insert_failure_undoes_variants_and_links(session):
    diagnosis = prepared(session)
    session.execute(text("""
        CREATE FUNCTION test_reject_solo_link() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF NEW.rank = 5 THEN RAISE EXCEPTION 'test link failure' USING ERRCODE='23514'; END IF;
            RETURN NEW;
        END; $$
    """))
    session.execute(text("""
        CREATE TRIGGER test_fail_solo BEFORE INSERT ON variant_recommendations
        FOR EACH ROW EXECUTE FUNCTION test_reject_solo_link()
    """))
    with pytest.raises(IntegrityError, match="test link failure"):
        save_variants(session, diagnosis.id, plan())
    assert get_variants(session, diagnosis.id) is None
    assert session.scalar(select(func.count()).select_from(VariantRecommendationRecord)) == 0
    assert session.get(Diagnosis, diagnosis.id) is not None


def test_outer_rollback_removes_saved_plan(database):
    engine, _ = database
    diagnosis_id = None
    with pytest.raises(RuntimeError, match="cancel"):
        with Session(engine) as session, session.begin():
            diagnosis = prepared(session)
            diagnosis_id = diagnosis.id
            save_variants(session, diagnosis.id, plan())
            raise RuntimeError("cancel")
    with Session(engine) as session:
        assert get_variants(session, diagnosis_id) is None
        assert session.get(Diagnosis, diagnosis_id) is None


def test_partial_raw_plan_is_rejected_on_read(session):
    diagnosis = prepared(session)
    session.add(VariantRecord(diagnosis_id=diagnosis.id, variant_id="baseline"))
    session.flush()
    with pytest.raises(VariantStorageError):
        get_variants(session, diagnosis.id)


def test_upgrade_preserves_recommendations(database):
    engine, config = database
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "0003_recommendations")
        with Session(bind=connection) as session:
            diagnosis = prepared(session)
            diagnosis_id = diagnosis.id
            command.upgrade(config, "head")
            assert session.scalar(select(func.count()).select_from(RecommendationRecord).where(
                RecommendationRecord.diagnosis_id == diagnosis_id)) == 5
            command.check(config)
            save_variants(session, diagnosis_id, plan())
            assert get_variants(session, diagnosis_id) == plan()
            for model in [VariantRecommendationRecord, VariantRecord, RecommendationRecord, LockedSpecRecord]:
                session.execute(model.__table__.delete().where(model.diagnosis_id == diagnosis_id))
            session.execute(Diagnosis.__table__.delete().where(Diagnosis.id == diagnosis_id))
