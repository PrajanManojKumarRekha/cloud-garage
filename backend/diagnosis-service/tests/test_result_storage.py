"""Final result persistence/completion; scoring values are supplied fixtures."""

import copy
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from alembic import command
from jsonschema import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.storage.benchmarks import save_benchmark_run
from app.storage.models import (
    BenchmarkMetricRecord, BenchmarkRunRecord, Diagnosis, DiagnosisJob, DiagnosisResultRecord,
    LockedSpecRecord, RecommendationRecord, VariantRecord, VariantRecommendationRecord,
)
from app.storage.results import ResultStorageError, complete_diagnosis, get_diagnosis_result
from app.storage.specs import get_locked_spec
from test_benchmark_storage import run, with_plan
from test_storage import database, new_diagnosis, new_job, session

pytestmark = pytest.mark.storage
VARIANTS = ["baseline", "sandboxA", "sandboxB", "solo"]


def ready(session, decision="winner"):
    diagnosis = with_plan(session)
    diagnosis.status = "RUNNING"
    job = new_job(session, diagnosis, status="RUNNING", attempt_count=1,
                started_at=datetime(2026, 10, 26, 11, tzinfo=timezone.utc))
    summaries = []
    for variant in VARIANTS:
        count = 0 if decision == "noValidVariant" else 3
        for number in range(1, count + 1):
            save_benchmark_run(session, diagnosis.id, run(variant, number))
        summary = {"variantId": variant, "runCount": count}
        if count:
            summary.update(disposition="scored", metrics={"latencyP95": {"median": 220.5, "variance": 0}},
                        score=1, inParetoSet=True)
        else:
            summary.update(disposition="notBenchmarked", failedChecks=["testsPass"])
        summaries.append(summary)
    result = {
        "specHash": get_locked_spec(session, diagnosis.id).spec_hash,
        "source": "simulated", "workloadKind": "synthetic", "runsPerVariant": 3,
        "variants": summaries,
        "decision": {"result": decision, "variantIds": {
            "winner": ["sandboxA"], "tie": ["sandboxA", "sandboxB"], "noValidVariant": [],
        }[decision]},
        "explanation": "Fixture decision from the scoring engine.",
    }
    return diagnosis, job, result


def cleanup(session, diagnosis_id):
    for model in [DiagnosisResultRecord, BenchmarkMetricRecord, BenchmarkRunRecord,
                VariantRecommendationRecord, VariantRecord, RecommendationRecord, LockedSpecRecord, DiagnosisJob]:
        session.execute(model.__table__.delete().where(model.diagnosis_id == diagnosis_id))
    session.execute(Diagnosis.__table__.delete().where(Diagnosis.id == diagnosis_id))


@pytest.mark.parametrize("decision", ["winner", "tie", "noValidVariant"])
def test_result_survives_commit_and_new_session(database, decision):
    engine, _ = database
    diagnosis_id = None
    try:
        with Session(engine) as session, session.begin():
            diagnosis, job, raw = ready(session, decision)
            diagnosis_id, job_id = diagnosis.id, job.id
            record = complete_diagnosis(session, diagnosis_id, job_id, raw)
            assert record.created_at.tzinfo is not None
            assert diagnosis.status == job.status == "COMPLETED"
            assert diagnosis.completed_at == job.completed_at
        with Session(engine) as session:
            assert get_diagnosis_result(session, diagnosis_id) == raw
            saved = session.get(Diagnosis, diagnosis_id)
            assert saved.result.payload == raw
            assert session.get(DiagnosisJob, job_id).completed_at == saved.completed_at
    finally:
        if diagnosis_id:
            with Session(engine) as session, session.begin():
                cleanup(session, diagnosis_id)


@pytest.mark.parametrize("case", ["wrong_hash", "wrong_runs", "missing_variant", "wrong_count",
    "selected_unscored", "no_valid_with_scored", "nonfinite", "wrong_metric", "unknown_check",
    "not_benchmarked_with_errored", "wrong_source", "missing_explanation"])
def test_bad_result_leaves_everything_unfinished(session, case):
    diagnosis, job, raw = ready(session)
    if case == "wrong_hash": raw["specHash"] = "sha256:" + "0" * 64
    elif case == "wrong_runs": raw["runsPerVariant"] = 4
    elif case == "missing_variant": raw["variants"].pop()
    elif case == "wrong_count": raw["variants"][0]["runCount"] = 4
    elif case == "selected_unscored":
        raw["variants"][1] = {"variantId": "sandboxA", "runCount": 3,
                              "disposition": "failedCorrectness", "failedChecks": ["testsPass"]}
    elif case == "no_valid_with_scored": raw["decision"] = {"result": "noValidVariant", "variantIds": []}
    elif case == "nonfinite": raw["variants"][0]["score"] = float("nan")
    elif case == "wrong_metric": raw["variants"][0]["metrics"] = {"throughput": {"median": 1, "variance": 0}}
    elif case == "unknown_check":
        raw["variants"][0] = {"variantId": "baseline", "runCount": 3,
                              "disposition": "failedCorrectness", "failedChecks": ["responseMatchesContract"]}
    elif case == "not_benchmarked_with_errored":
        diagnosis, job, raw = ready(session, "noValidVariant")
        failed = run()
        failed.update(outcome="errored", errorMessage="Timeout")
        del failed["metrics"], failed["correctness"]
        save_benchmark_run(session, diagnosis.id, failed)
    elif case == "wrong_source": raw["source"] = "real"
    else: del raw["explanation"]
    with pytest.raises((ResultStorageError, ValidationError)):
        complete_diagnosis(session, diagnosis.id, job.id, raw)
    assert get_diagnosis_result(session, diagnosis.id) is None
    assert diagnosis.status == job.status == "RUNNING"
    assert diagnosis.completed_at is job.completed_at is None


@pytest.mark.parametrize("case", ["no_diagnosis", "no_job", "other_job", "queued_job", "failed_job",
    "draft_diagnosis", "failed_diagnosis", "no_start", "no_attempt", "future_start"])
def test_invalid_completion_state_rejected(session, case):
    diagnosis, job, raw = ready(session)
    diagnosis_id, job_id = diagnosis.id, job.id
    if case == "no_diagnosis": diagnosis_id = uuid4()
    elif case == "no_job": job_id = uuid4()
    elif case == "other_job": job_id = new_job(session, new_diagnosis(session)).id
    elif case == "queued_job": job.status = "QUEUED"
    elif case == "failed_job": job.status, job.completed_at = "FAILED", datetime.now(timezone.utc)
    elif case == "draft_diagnosis": diagnosis.status = "SPEC_DRAFT"
    elif case == "failed_diagnosis": diagnosis.status = "FAILED"
    elif case == "no_start": job.started_at = None
    elif case == "no_attempt": job.attempt_count = 0
    else: job.started_at = datetime(2099, 1, 1, tzinfo=timezone.utc)
    with pytest.raises(ResultStorageError):
        complete_diagnosis(session, diagnosis_id, job_id, raw)
    assert session.get(DiagnosisResultRecord, diagnosis.id) is None


def test_missing_spec_rejected(session):
    diagnosis = new_diagnosis(session, status="RUNNING")
    job = new_job(session, diagnosis, status="RUNNING", attempt_count=1, started_at=datetime.now(timezone.utc))
    _, _, raw = ready(session)
    with pytest.raises(ResultStorageError, match="locked spec"):
        complete_diagnosis(session, diagnosis.id, job.id, raw)


def test_duplicate_and_mutation_protection(session):
    diagnosis, job, raw = ready(session)
    expected = copy.deepcopy(raw)
    complete_diagnosis(session, diagnosis.id, job.id, raw)
    raw["decision"]["variantIds"].clear()
    saved = get_diagnosis_result(session, diagnosis.id)
    saved["variants"].clear()
    with pytest.raises(ResultStorageError, match="already"):
        complete_diagnosis(session, diagnosis.id, job.id, expected)
    assert get_diagnosis_result(session, diagnosis.id) == expected


def test_completion_clears_old_failure_and_preserves_attempts(session):
    diagnosis, job, raw = ready(session)
    job.error_code, job.error_message, job.attempt_count = "TIMEOUT", "Previous attempt failed", 2
    complete_diagnosis(session, diagnosis.id, job.id, raw)
    assert (job.error_code, job.error_message, job.next_retry_at) == (None, None, None)
    assert job.attempt_count == 2


def test_failed_job_update_rolls_back_result_and_diagnosis(session):
    diagnosis, job, raw = ready(session)
    session.execute(text("""
        CREATE FUNCTION test_reject_job_completion() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF NEW.status = 'COMPLETED' THEN
                RAISE EXCEPTION 'test completion failure' USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END; $$
    """))
    session.execute(text("""
        CREATE TRIGGER test_fail_completion BEFORE UPDATE ON diagnosis_jobs
        FOR EACH ROW EXECUTE FUNCTION test_reject_job_completion()
    """))
    with pytest.raises(IntegrityError, match="test completion failure"):
        complete_diagnosis(session, diagnosis.id, job.id, raw)
    assert get_diagnosis_result(session, diagnosis.id) is None
    assert diagnosis.status == job.status == "RUNNING"
    assert diagnosis.completed_at is job.completed_at is None
    assert session.get(LockedSpecRecord, diagnosis.id) is not None


def test_outer_rollback_discards_completion(database):
    engine, _ = database
    with pytest.raises(RuntimeError, match="cancel"):
        with Session(engine) as session, session.begin():
            diagnosis, job, raw = ready(session)
            diagnosis_id = diagnosis.id
            complete_diagnosis(session, diagnosis.id, job.id, raw)
            raise RuntimeError("cancel")
    with Session(engine) as session:
        assert session.get(Diagnosis, diagnosis_id) is None
        assert get_diagnosis_result(session, diagnosis_id) is None


@pytest.mark.parametrize("changes", [{"spec_hash": "bad"}, {"payload": {}}, {"diagnosis_id": uuid4()}])
def test_direct_invalid_result_rejected(session, changes):
    diagnosis, _, raw = ready(session)
    values = {"diagnosis_id": diagnosis.id, "spec_hash": raw["specHash"], "payload": raw}
    values.update(changes)
    with pytest.raises(IntegrityError):
        session.execute(DiagnosisResultRecord.__table__.insert().values(**values))


def test_database_rejects_result_update(session):
    diagnosis, job, raw = ready(session)
    complete_diagnosis(session, diagnosis.id, job.id, raw)
    with pytest.raises(IntegrityError, match="immutable"):
        session.execute(text("UPDATE diagnosis_results SET payload = payload WHERE diagnosis_id = :id"), {"id": diagnosis.id})


def test_read_detects_inconsistent_diagnosis_state(session):
    diagnosis, job, raw = ready(session)
    complete_diagnosis(session, diagnosis.id, job.id, raw)
    diagnosis.status, diagnosis.completed_at = "FAILED", None
    session.flush()
    with pytest.raises(ResultStorageError, match="completed diagnosis"):
        get_diagnosis_result(session, diagnosis.id)


def test_upgrade_preserves_runs_and_allows_completion(database):
    engine, config = database
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "0005_benchmark_runs")
        with Session(bind=connection) as session:
            diagnosis, job, raw = ready(session)
            command.upgrade(config, "head")
            command.check(config)
            complete_diagnosis(session, diagnosis.id, job.id, raw)
            assert get_diagnosis_result(session, diagnosis.id) == raw
            cleanup(session, diagnosis.id)


@pytest.mark.parametrize("disposition", ["insufficientRuns", "failedCorrectness", "violatedConstraint"])
def test_nonwinning_evidence_is_preserved(session, disposition):
    diagnosis, job, raw = ready(session, "noValidVariant")
    count = 2 if disposition == "insufficientRuns" else 3
    for number in range(1, count + 1):
        measured = run("baseline", number)
        if disposition == "failedCorrectness":
            measured["correctness"][0]["passed"] = False
        save_benchmark_run(session, diagnosis.id, measured)
    summary = {"variantId": "baseline", "runCount": count, "disposition": disposition}
    if disposition == "failedCorrectness":
        summary["failedChecks"] = ["testsPass"]
    elif disposition == "violatedConstraint":
        # Constraint truth belongs to the scoring engine; this test checks
        # preservation of its contract-shaped evidence, not its calculation.
        summary.update(metrics={"latencyP95": {"median": 220.5, "variance": 0}},
                       violatedConstraints=[{"metric": "latencyP95", "operator": "lt",
                                             "threshold": 200, "observed": 220.5}])
    raw["variants"][0] = summary
    complete_diagnosis(session, diagnosis.id, job.id, raw)
    assert get_diagnosis_result(session, diagnosis.id) == raw


def test_missing_variant_plan_rejected(session):
    from test_variant_storage import prepared

    diagnosis = prepared(session)
    diagnosis.status = "RUNNING"
    job = new_job(session, diagnosis, status="RUNNING", attempt_count=1, started_at=datetime.now(timezone.utc))
    _, _, raw = ready(session)
    raw["specHash"] = get_locked_spec(session, diagnosis.id).spec_hash
    with pytest.raises(ResultStorageError, match="variant plan"):
        complete_diagnosis(session, diagnosis.id, job.id, raw)


def test_failed_result_insert_rolls_back_completion(session):
    diagnosis, job, raw = ready(session)
    session.execute(text("""
        CREATE FUNCTION test_reject_result() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'test result failure' USING ERRCODE = '23514';
        END; $$
    """))
    session.execute(text("""
        CREATE TRIGGER test_fail_result BEFORE INSERT ON diagnosis_results
        FOR EACH ROW EXECUTE FUNCTION test_reject_result()
    """))
    with pytest.raises(IntegrityError, match="test result failure"):
        complete_diagnosis(session, diagnosis.id, job.id, raw)
    assert get_diagnosis_result(session, diagnosis.id) is None
    assert diagnosis.status == job.status == "RUNNING"
    assert diagnosis.completed_at is job.completed_at is None


def not_measured(session):
    diagnosis = with_plan(session)
    diagnosis.status = "RUNNING"
    job = new_job(session, diagnosis, status="RUNNING", attempt_count=1,
                  started_at=datetime(2026, 10, 26, 11, tzinfo=timezone.utc))
    result = {
        "specHash": get_locked_spec(session, diagnosis.id).spec_hash,
        "source": "none", "workloadKind": "synthetic", "runsPerVariant": 3,
        "variants": [{"variantId": variant, "disposition": "notMeasured", "runCount": 0} for variant in VARIANTS],
        "decision": {"result": "notMeasured", "variantIds": []},
        "explanation": "Nothing benchmarked these variants.",
    }
    return diagnosis, job, result


def test_a_not_measured_result_completes_the_diagnosis(session):
    diagnosis, job, raw = not_measured(session)

    complete_diagnosis(session, diagnosis.id, job.id, raw)

    assert diagnosis.status == job.status == "COMPLETED"
    assert get_diagnosis_result(session, diagnosis.id) == raw


@pytest.mark.parametrize("outcome", ["ok", "errored"])
def test_a_not_measured_result_with_saved_runs_is_refused(session, outcome):
    diagnosis, job, raw = not_measured(session)
    saved = run()
    if outcome == "errored":
        saved.update(outcome="errored", errorMessage="Timeout")
        del saved["metrics"], saved["correctness"]
    save_benchmark_run(session, diagnosis.id, saved)

    with pytest.raises(ResultStorageError):
        complete_diagnosis(session, diagnosis.id, job.id, raw)
    assert get_diagnosis_result(session, diagnosis.id) is None
    assert diagnosis.status == job.status == "RUNNING"
