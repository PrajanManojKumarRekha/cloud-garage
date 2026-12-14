"""Persist measured/simulated runs without computing scores or executing code."""

import copy
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from alembic import command
from jsonschema import ValidationError
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.spec.defaults import default_spec
from app.spec.locking import lock_spec
from app.storage.benchmarks import BenchmarkStorageError, get_benchmark_run, get_benchmark_runs, save_benchmark_run
from app.storage.models import (
    BenchmarkMetricRecord, BenchmarkRunRecord, Diagnosis, LockedSpecRecord,
    RecommendationRecord, VariantRecord, VariantRecommendationRecord,
)
from app.storage.variants import save_variants
from app.storage.recommendations import save_recommendations
from app.storage.specs import save_locked_spec
from test_recommendation_storage import PROJECT, recommendation_list
from test_storage import database, new_diagnosis, session
from test_variant_storage import plan, prepared


pytestmark = pytest.mark.storage


def run(variant="baseline", number=1):
    return {
        "variantId": variant, "runNumber": number, "seed": number - 1,
        "source": "simulated", "outcome": "ok", "metrics": {"latencyP95": 220.5},
        "correctness": [{"type": "testsPass", "passed": True},
                        {"type": "maxErrorRate", "passed": True, "observed": 0.001}],
        "startedAt": "2026-10-26T12:00:00Z", "finishedAt": "2026-10-26T12:01:00Z",
    }


def with_plan(session):
    diagnosis = prepared(session)
    save_variants(session, diagnosis.id, plan())
    return diagnosis


def test_all_variants_runs_survive_new_session(database):
    engine, _ = database
    diagnosis_id = None
    try:
        with Session(engine) as session, session.begin():
            diagnosis = with_plan(session)
            diagnosis_id = diagnosis.id
            for variant in ["baseline", "sandboxA", "sandboxB", "solo"]:
                for number in range(1, 4):
                    save_benchmark_run(session, diagnosis.id, run(variant, number))
            assert diagnosis.status == "SPEC_DRAFT"
        with Session(engine) as session:
            assert get_benchmark_run(session, diagnosis_id, "baseline", 1) == run()
            records = get_benchmark_runs(session, diagnosis_id)
            assert len(records) == 12
            assert {record["seed"] for record in records if record["runNumber"] == 2} == {1}
            assert records[0]["variantId"] == "baseline"
            assert records[-1]["variantId"] == "solo"
    finally:
        if diagnosis_id:
            with engine.begin() as connection:
                for model in [BenchmarkMetricRecord, BenchmarkRunRecord, VariantRecommendationRecord,
                              VariantRecord, RecommendationRecord, LockedSpecRecord]:
                    connection.execute(model.__table__.delete().where(model.diagnosis_id == diagnosis_id))
                connection.execute(Diagnosis.__table__.delete().where(Diagnosis.id == diagnosis_id))


def test_a_run_measured_in_a_sandbox_can_be_saved(session):
    diagnosis = with_plan(session)

    save_benchmark_run(session, diagnosis.id, {**run(), "source": "sandbox"})

    assert get_benchmark_run(session, diagnosis.id, "baseline", 1)["source"] == "sandbox"


def test_errored_run_has_no_metrics_or_correctness(session):
    diagnosis = with_plan(session)
    raw = run()
    raw.update(outcome="errored", errorMessage="Run timed out")
    del raw["metrics"], raw["correctness"]
    save_benchmark_run(session, diagnosis.id, raw)
    assert get_benchmark_run(session, diagnosis.id, "baseline", 1) == raw
    assert session.scalar(select(func.count()).select_from(BenchmarkMetricRecord)) == 0


def test_measured_run_can_fail_correctness(session):
    diagnosis = with_plan(session)
    raw = run()
    raw["correctness"][0]["passed"] = False
    save_benchmark_run(session, diagnosis.id, raw)
    assert get_benchmark_run(session, diagnosis.id, "baseline", 1) == raw


@pytest.mark.parametrize("case", ["missing", "no_spec", "no_plan"])
def test_missing_prerequisites_rejected(session, case):
    diagnosis_id = uuid4() if case == "missing" else (
        new_diagnosis(session).id if case == "no_spec" else prepared(session).id)
    with pytest.raises(BenchmarkStorageError):
        save_benchmark_run(session, diagnosis_id, run())
    assert get_benchmark_run(session, diagnosis_id, "baseline", 1) is None
    assert get_benchmark_runs(session, diagnosis_id) == []


@pytest.mark.parametrize("case", ["wrong_seed", "run_zero", "too_many_runs", "unknown_variant", "wrong_metric",
    "negative_metric", "nan_metric", "infinite_metric", "missing_check", "extra_check", "duplicate_check",
    "bad_time", "not_utc", "backwards_time", "wrong_source", "ok_with_error", "errored_with_metrics",
    "errored_without_error", "nan_observation"])
def test_invalid_runs_save_nothing(session, case):
    diagnosis = with_plan(session)
    raw = run()
    if case == "wrong_seed": raw["seed"] = 99
    elif case == "run_zero": raw["runNumber"] = 0
    elif case == "too_many_runs": raw.update(runNumber=4, seed=3)
    elif case == "unknown_variant": raw["variantId"] = "sandboxC"
    elif case == "wrong_metric": raw["metrics"] = {"throughput": 100}
    elif case == "negative_metric": raw["metrics"] = {"latencyP95": -1}
    elif case == "nan_metric": raw["metrics"] = {"latencyP95": float("nan")}
    elif case == "infinite_metric": raw["metrics"] = {"latencyP95": float("inf")}
    elif case == "missing_check": raw["correctness"].pop()
    elif case == "extra_check": raw["correctness"].append({"type": "responseMatchesContract", "passed": True})
    elif case == "duplicate_check": raw["correctness"].append(copy.deepcopy(raw["correctness"][0]))
    elif case == "bad_time": raw["startedAt"] = "2026-99-26T12:00:00Z"
    elif case == "not_utc": raw["startedAt"] = "2026-10-26T12:00:00"
    elif case == "backwards_time": raw["finishedAt"] = "2026-10-26T11:59:00Z"
    elif case == "wrong_source": raw["source"] = "real"
    elif case == "ok_with_error": raw["errorMessage"] = "contradictory"
    elif case == "errored_with_metrics": raw.update(outcome="errored", errorMessage="timeout")
    elif case == "errored_without_error":
        raw["outcome"] = "errored"
        del raw["metrics"], raw["correctness"]
    else: raw["correctness"][1]["observed"] = float("nan")
    with pytest.raises((BenchmarkStorageError, ValidationError, ValueError)):
        save_benchmark_run(session, diagnosis.id, raw)
    assert get_benchmark_runs(session, diagnosis.id) == []


def test_duplicate_does_not_replace_evidence(session):
    diagnosis = with_plan(session)
    save_benchmark_run(session, diagnosis.id, run())
    changed = run()
    changed["metrics"]["latencyP95"] = 999
    with pytest.raises(BenchmarkStorageError, match="already"):
        save_benchmark_run(session, diagnosis.id, changed)
    assert get_benchmark_run(session, diagnosis.id, "baseline", 1) == run()


def test_direct_run_cannot_reference_another_diagnosiss_variant(session):
    with_plan(session)
    other = new_diagnosis(session)
    with pytest.raises(IntegrityError):
        session.execute(BenchmarkRunRecord.__table__.insert().values(
            diagnosis_id=other.id, variant_id="baseline", run_number=1, seed=0,
            source="simulated", outcome="errored", error_message="timeout",
            started_at=run()["startedAt"], finished_at=run()["finishedAt"],
        ))


def test_metrics_cannot_attach_to_an_errored_run(session):
    diagnosis = with_plan(session)
    raw = run()
    raw.update(outcome="errored", errorMessage="timeout")
    del raw["metrics"], raw["correctness"]
    save_benchmark_run(session, diagnosis.id, raw)
    with pytest.raises(IntegrityError):
        session.execute(BenchmarkMetricRecord.__table__.insert().values(
            diagnosis_id=diagnosis.id, variant_id="baseline", run_number=1,
            metric_name="latencyP95", value=1,
        ))


def test_metric_insert_failure_undoes_run_too(session):
    diagnosis = with_plan(session)
    session.execute(text("""
        CREATE FUNCTION test_reject_metric() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN RAISE EXCEPTION 'test metric failure' USING ERRCODE='23514'; END; $$
    """))
    session.execute(text("""
        CREATE TRIGGER test_fail_metric BEFORE INSERT ON benchmark_metrics
        FOR EACH ROW EXECUTE FUNCTION test_reject_metric()
    """))
    with pytest.raises(IntegrityError, match="test metric failure"):
        save_benchmark_run(session, diagnosis.id, run())
    assert get_benchmark_runs(session, diagnosis.id) == []
    assert session.get(Diagnosis, diagnosis.id) is not None


def test_outer_rollback_removes_run(database):
    engine, _ = database
    diagnosis_id = None
    with pytest.raises(RuntimeError, match="cancel"):
        with Session(engine) as session, session.begin():
            diagnosis = with_plan(session)
            diagnosis_id = diagnosis.id
            save_benchmark_run(session, diagnosis.id, run())
            raise RuntimeError("cancel")
    with Session(engine) as session:
        assert get_benchmark_runs(session, diagnosis_id) == []


def test_returned_and_input_values_are_independent(session):
    diagnosis = with_plan(session)
    raw = run()
    save_benchmark_run(session, diagnosis.id, raw)
    raw["correctness"][0]["passed"] = False
    saved = get_benchmark_run(session, diagnosis.id, "baseline", 1)
    assert saved == run()
    saved["correctness"][0]["passed"] = False
    assert get_benchmark_run(session, diagnosis.id, "baseline", 1) == run()


def test_upgrade_preserves_variant_plan(database):
    engine, config = database
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "0004_variants")
        with Session(bind=connection) as session:
            diagnosis = with_plan(session)
            diagnosis_id = diagnosis.id
            command.upgrade(config, "head")
            command.check(config)
            save_benchmark_run(session, diagnosis.id, run())
            assert get_benchmark_run(session, diagnosis.id, "baseline", 1) == run()
            for model in [BenchmarkMetricRecord, BenchmarkRunRecord, VariantRecommendationRecord,
                          VariantRecord, RecommendationRecord, LockedSpecRecord]:
                session.execute(model.__table__.delete().where(model.diagnosis_id == diagnosis_id))
            session.execute(Diagnosis.__table__.delete().where(Diagnosis.id == diagnosis_id))


def custom_plan(session, **changes):
    diagnosis = new_diagnosis(session)
    locked = lock_spec({**default_spec(), **changes}, lambda: datetime(2026, 10, 26, 12, tzinfo=timezone.utc))
    save_locked_spec(session, diagnosis.id, locked)
    save_recommendations(session, diagnosis.id, recommendation_list(), PROJECT, spec_hash=locked.spec_hash)
    save_variants(session, diagnosis.id, plan())
    return diagnosis


@pytest.mark.parametrize("seed", [42, 2**40, 2**53 - 1])
def test_nonzero_and_large_seeds_are_preserved_across_variants(session, seed):
    diagnosis = custom_plan(session, seed=seed)
    for variant in ["baseline", "sandboxA", "sandboxB", "solo"]:
        raw = run(variant, 2)
        raw["seed"] = int(seed) + 1
        save_benchmark_run(session, diagnosis.id, raw)
        assert get_benchmark_run(session, diagnosis.id, variant, 2)["seed"] == int(seed) + 1


@pytest.mark.parametrize("value,valid", [(0, True), (1, True), (1.01, False), (-0.1, False)])
def test_error_rate_is_a_fraction(session, value, valid):
    diagnosis = custom_plan(session, metrics=["latencyP95", "errorRate"])
    raw = run()
    raw["metrics"]["errorRate"] = value
    if valid:
        save_benchmark_run(session, diagnosis.id, raw)
        assert get_benchmark_run(session, diagnosis.id, "baseline", 1)["metrics"]["errorRate"] == value
    else:
        with pytest.raises((BenchmarkStorageError, ValidationError)):
            save_benchmark_run(session, diagnosis.id, raw)
        assert get_benchmark_runs(session, diagnosis.id) == []


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity", "-1"])
def test_database_rejects_nonfinite_or_negative_measurements(session, value):
    diagnosis = with_plan(session)
    save_benchmark_run(session, diagnosis.id, run())
    with pytest.raises(IntegrityError):
        session.execute(BenchmarkMetricRecord.__table__.insert().values(
            diagnosis_id=diagnosis.id, variant_id="baseline", run_number=1,
            metric_name="errorRate", value=value,
        ))
