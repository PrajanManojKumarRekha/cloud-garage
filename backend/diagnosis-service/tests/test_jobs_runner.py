"""The in-process job runner on real storage: enqueue, confirm, run, retry, fail. PostgreSQL only (storage marker)."""

import asyncio
import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.jobs import runner as runner_module
from app.jobs.benchmark import SimulatedBenchmarkRunner
from app.jobs.messages import JobMessage
from app.jobs.runner import InProcessJobRunner, JobRefused
from app.llm.client import LlmClient
from app.llm.fallback import LlmServiceUnavailable
from app.spec.contracts import load_validator
from app.storage.benchmarks import get_benchmark_runs
from app.storage.database import create_session_factory
from app.storage.findings import get_findings
from app.storage.models import (
    BenchmarkMetricRecord, BenchmarkRunRecord, Diagnosis, DiagnosisFindingRecord, DiagnosisJob,
    DiagnosisResultRecord,
    LockedSpecRecord, RecommendationRecord, VariantCodeChangeRecord, VariantRecommendationRecord, VariantRecord,
)
from app.storage.recommendations import get_recommendations
from app.storage.results import get_diagnosis_result
from app.storage.specs import get_locked_spec
from app.storage.variants import get_variants
from test_storage import database  # noqa: F401  (module-scoped PostgreSQL fixture)

pytestmark = pytest.mark.storage

DB = "11111111-1111-4111-8111-111111111111"
API = "22222222-2222-4222-8222-222222222222"
CONTEXT = {"files": [{"path": "app/checkout.py", "content": "def checkout(): ..."}],
           "project": {"project": {"name": "shop", "description": "Flask shop on Postgres.", "architectureType": None},
                       "components": [{"id": DB, "name": "orders-db"}, {"id": API, "name": "checkout-api"}]}}
SPEC = {
    "schemaVersion": "1.0", "name": "Checkout latency", "metrics": ["latencyP95", "throughput", "errorRate"],
    "primaryMetric": {"metric": "latencyP95", "direction": "min"}, "weights": {"latencyP95": 3, "throughput": 1},
    "constraints": [{"metric": "errorRate", "operator": "lt", "threshold": 0.01}],
    "correctnessGate": [{"type": "testsPass"}, {"type": "maxErrorRate", "value": 0.01}],
    "workload": {"durationSeconds": 30, "virtualUsers": 20}, "runs": 3, "seed": 0, "unscored": [],
}
SPEC_REPLY = json.dumps(SPEC)


def recommendations_reply() -> str:
    strategies = ["batching", "pooling", "indexing", "caching", "other"]
    return json.dumps({"recommendations": [{
        "rank": rank, "title": f"Fix {rank}",
        "bottleneck": {"type": "database", "componentId": DB if rank % 2 else API},
        "rationale": "Queries run one per item.", "proposedChange": "Batch the queries.",
        "strategy": strategies[rank - 1],
        "expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": 10 * rank},
        "synergiesWith": [], "conflictsWith": [], "evidence": [],
    } for rank in range(1, 6)]})


class ScriptedClient(LlmClient):
    """Replies in order, then repeats the last; an Exception in the script is raised."""

    def __init__(self, *script):
        self.script = list(script)

    async def complete(self, prompt: str) -> str:
        step = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        if isinstance(step, Exception):
            raise step
        return step


class Clock:
    """Real time plus whatever the fake sleep has skipped, so retries are due without waiting."""

    def __init__(self):
        self.skipped = timedelta()
        self.sleeps: list[float] = []

    def __call__(self) -> datetime:
        return datetime.now(timezone.utc) + self.skipped

    async def sleep(self, seconds: float) -> None:
        self.sleeps.append(round(seconds))
        self.skipped += timedelta(seconds=seconds)


class LateFinishRunner(SimulatedBenchmarkRunner):
    """Runs scoring accepts but storage refuses (finishedAt before startedAt)."""

    async def run(self, locked, variants, recommendations):
        runs = await super().run(locked, variants, recommendations)
        for run in runs:
            run["startedAt"], run["finishedAt"] = run["finishedAt"], run["startedAt"]
        return runs


@pytest.fixture
def factory(database):  # noqa: F811
    engine, _ = database
    created: list = []
    yield create_session_factory(engine), created
    with Session(engine) as session, session.begin():
        for model in (DiagnosisFindingRecord, DiagnosisResultRecord, BenchmarkMetricRecord, BenchmarkRunRecord,
                      VariantCodeChangeRecord, VariantRecommendationRecord, VariantRecord, RecommendationRecord, LockedSpecRecord, DiagnosisJob):
            session.execute(model.__table__.delete().where(model.diagnosis_id.in_(created)))
        session.execute(Diagnosis.__table__.delete().where(Diagnosis.id.in_(created)))


def new_diagnosis(factory, *, goal="make checkout faster", context=CONTEXT):
    sessions, created = factory
    with sessions.begin() as session:
        row = Diagnosis(project_id=uuid4(), owner_id=uuid4(), request_payload={"goal": goal}, analysis_context=context)
        session.add(row)
        session.flush()
        created.append(row.id)
        return row.id


def runner_for(factory, *replies, benchmark=None, clock=None):
    clock = clock or Clock()
    return InProcessJobRunner(factory[0], ScriptedClient(*replies), benchmark or SimulatedBenchmarkRunner(clock=clock),
                              clock=clock, sleep=clock.sleep), clock


def enqueue(factory, runner, diagnosis_id):
    with factory[0].begin() as session:
        return runner.enqueue(session, diagnosis_id)


def confirm(factory, runner, diagnosis_id):
    with factory[0].begin() as session:
        return runner.confirm_spec(session, diagnosis_id)


def load(factory, diagnosis_id):
    with factory[0]() as session:
        diagnosis = session.get(Diagnosis, diagnosis_id)
        jobs = session.scalars(select(DiagnosisJob).where(DiagnosisJob.diagnosis_id == diagnosis_id)
                               .order_by(DiagnosisJob.queued_at)).all()
        return diagnosis, jobs


def test_enqueue_creates_a_queued_draft_job(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)

    message = enqueue(factory, runner, diagnosis_id)

    _, jobs = load(factory, diagnosis_id)
    assert (message.kind, message.diagnosis_id, message.job_id) == ("draftSpec", diagnosis_id, jobs[0].id)
    assert (jobs[0].status, jobs[0].attempt_count, jobs[0].retry_limit) == ("QUEUED", 0, 2)


def test_a_second_active_job_is_refused(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)
    enqueue(factory, runner, diagnosis_id)

    with pytest.raises(JobRefused, match="active job"):
        enqueue(factory, runner, diagnosis_id)


def test_enqueue_for_a_missing_diagnosis_is_refused(factory):
    runner, _ = runner_for(factory, SPEC_REPLY)

    with pytest.raises(JobRefused, match="no diagnosis"):
        enqueue(factory, runner, uuid4())


@pytest.mark.asyncio
async def test_the_draft_job_stores_the_draft_and_waits_for_confirmation(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)
    message = enqueue(factory, runner, diagnosis_id)

    state = await runner.run_until_settled(message.job_id)

    diagnosis, jobs = load(factory, diagnosis_id)
    assert state.status == "COMPLETED"
    assert (diagnosis.status, diagnosis.draft_spec_payload) == ("SPEC_DRAFT", SPEC)
    assert (jobs[0].status, jobs[0].attempt_count) == ("COMPLETED", 1)
    assert jobs[0].started_at is not None and jobs[0].completed_at is not None
    with pytest.raises(JobRefused, match="confirm"):
        enqueue(factory, runner, diagnosis_id)


@pytest.mark.asyncio
async def test_duplicate_delivery_of_a_completed_job_does_not_start_another_attempt(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)
    message = enqueue(factory, runner, diagnosis_id)

    first = await runner.run_until_settled(message.job_id)
    duplicate = await runner.run_until_settled(message.job_id)

    _, jobs = load(factory, diagnosis_id)
    assert first.status == duplicate.status == "COMPLETED"
    assert jobs[0].attempt_count == 1


@pytest.mark.asyncio
async def test_confirm_locks_the_draft_and_queues_the_experiment(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)
    await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)

    message = confirm(factory, runner, diagnosis_id)

    diagnosis, jobs = load(factory, diagnosis_id)
    with factory[0]() as session:
        locked = get_locked_spec(session, diagnosis_id)
    assert message.kind == "runExperiment" and message.job_id == jobs[1].id
    assert diagnosis.status == "SPEC_LOCKED" and locked.spec == SPEC
    assert jobs[1].status == "QUEUED"


@pytest.mark.asyncio
async def test_confirm_is_refused_without_a_draft_or_twice(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)

    with pytest.raises(JobRefused, match="draft"):
        confirm(factory, runner, diagnosis_id)
    await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)
    confirm(factory, runner, diagnosis_id)
    with pytest.raises(JobRefused):
        confirm(factory, runner, diagnosis_id)

    diagnosis, jobs = load(factory, diagnosis_id)
    assert diagnosis.status == "SPEC_LOCKED" and len(jobs) == 2


@pytest.mark.asyncio
async def test_a_full_diagnosis_runs_from_goal_to_saved_result(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY, recommendations_reply())
    await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)

    state = await runner.run_until_settled(confirm(factory, runner, diagnosis_id).job_id)

    diagnosis, jobs = load(factory, diagnosis_id)
    with factory[0]() as session:
        result = get_diagnosis_result(session, diagnosis_id)
        saved_recommendations = get_recommendations(session, diagnosis_id)
        variants = get_variants(session, diagnosis_id)
        runs = get_benchmark_runs(session, diagnosis_id)
    assert state.status == "COMPLETED"
    assert diagnosis.status == "COMPLETED" and diagnosis.completed_at is not None
    assert [job.status for job in jobs] == ["COMPLETED", "COMPLETED"]
    assert list(load_validator("diagnosis-result.schema.json").iter_errors(result)) == []
    assert result["source"] == "simulated" and result["decision"]["result"] in {"winner", "tie"}
    assert len(saved_recommendations["recommendations"]) == 5 and len(variants) == 4 and len(runs) == 12


LOOP_CODE = "def checkout(cursor, ids):\n    for item in ids:\n        cursor.execute('select 1')\n"


@pytest.mark.asyncio
async def test_a_completed_diagnosis_saves_the_findings_it_detected(factory):
    context = {**CONTEXT, "files": [{"path": "app/checkout.py", "content": LOOP_CODE}]}
    diagnosis_id = new_diagnosis(factory, context=context)
    runner, _ = runner_for(factory, SPEC_REPLY, recommendations_reply())
    await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)

    state = await runner.run_until_settled(confirm(factory, runner, diagnosis_id).job_id)

    with factory[0]() as session:
        findings = get_findings(session, diagnosis_id)
    assert state.status == "COMPLETED"
    assert [(f.key, f.kind) for f in findings] == [("app/checkout.py:3", "queryInLoop")]


@pytest.mark.asyncio
async def test_a_diagnosis_with_nothing_to_find_saves_no_findings(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY, recommendations_reply())
    await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)
    await runner.run_until_settled(confirm(factory, runner, diagnosis_id).job_id)

    with factory[0]() as session:
        assert get_findings(session, diagnosis_id) == []


@pytest.mark.asyncio
async def test_a_provider_outage_is_retried_then_completes(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, clock = runner_for(factory, LlmServiceUnavailable("down"), SPEC_REPLY)

    state = await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)

    _, jobs = load(factory, diagnosis_id)
    assert (state.status, jobs[0].attempt_count, jobs[0].error_code) == ("COMPLETED", 2, None)
    assert clock.sleeps == [30]


@pytest.mark.asyncio
async def test_a_retry_does_not_start_before_its_time(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, LlmServiceUnavailable("down"), SPEC_REPLY)
    job_id = enqueue(factory, runner, diagnosis_id).job_id

    first = await runner.run_job(job_id)
    again = await runner.run_job(job_id)

    assert (first.status, first.attempt_count) == ("RETRYING", 1)
    assert (again.status, again.attempt_count, again.next_retry_at) == ("RETRYING", 1, first.next_retry_at)


@pytest.mark.asyncio
async def test_three_outages_fail_the_job_and_the_diagnosis_with_nothing_saved(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, clock = runner_for(factory, SPEC_REPLY, LlmServiceUnavailable("down"))
    await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)

    state = await runner.run_until_settled(confirm(factory, runner, diagnosis_id).job_id)

    diagnosis, jobs = load(factory, diagnosis_id)
    with factory[0]() as session:
        assert get_recommendations(session, diagnosis_id) is None
    assert (state.status, jobs[1].attempt_count, jobs[1].error_code) == ("FAILED", 3, "llm_unavailable")
    assert jobs[1].error_message == "The language model providers were unavailable."
    assert diagnosis.status == "FAILED"
    assert clock.sleeps == [30, 120]


@pytest.mark.asyncio
async def test_a_spec_that_never_compiles_fails_at_once(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, clock = runner_for(factory, json.dumps({**SPEC, "runs": 2}))

    state = await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)

    diagnosis, jobs = load(factory, diagnosis_id)
    assert (state.status, jobs[0].attempt_count, jobs[0].error_code) == ("FAILED", 1, "spec_failed")
    assert diagnosis.status == "FAILED" and clock.sleeps == []


@pytest.mark.asyncio
async def test_a_missing_goal_fails_as_bad_context(factory):
    diagnosis_id = new_diagnosis(factory, goal="  ")
    runner, _ = runner_for(factory, SPEC_REPLY)

    state = await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)

    assert (state.status, state.error_code) == ("FAILED", "bad_context")


@pytest.mark.asyncio
async def test_a_bad_analysis_context_fails_the_experiment_as_bad_context(factory):
    diagnosis_id = new_diagnosis(factory, context={"files": "nope"})
    runner, _ = runner_for(factory, SPEC_REPLY, recommendations_reply())
    await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)

    state = await runner.run_until_settled(confirm(factory, runner, diagnosis_id).job_id)

    assert (state.status, state.error_code) == ("FAILED", "bad_context")
    assert load(factory, diagnosis_id)[0].status == "FAILED"


@pytest.mark.asyncio
async def test_storage_refusing_part_of_the_result_saves_none_of_it(factory):
    diagnosis_id = new_diagnosis(factory)
    clock = Clock()
    runner, _ = runner_for(factory, SPEC_REPLY, recommendations_reply(), benchmark=LateFinishRunner(clock=clock),
                           clock=clock)
    await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)

    state = await runner.run_until_settled(confirm(factory, runner, diagnosis_id).job_id)

    with factory[0]() as session:
        assert get_recommendations(session, diagnosis_id) is None
        assert get_benchmark_runs(session, diagnosis_id) == []
        assert get_findings(session, diagnosis_id) == []
    assert (state.status, state.error_code) == ("FAILED", "storage_rejected")


@pytest.mark.asyncio
async def test_a_job_locked_by_another_worker_is_not_started(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)
    job_id = enqueue(factory, runner, diagnosis_id).job_id

    with factory[0].begin() as other:
        other.scalar(select(DiagnosisJob).where(DiagnosisJob.id == job_id).with_for_update())
        state = await runner.run_job(job_id)

    assert (state.status, state.attempt_count) == ("QUEUED", 0)


class HangingClient(LlmClient):
    """A model call that never returns, like one in flight when the service is stopped for a deploy."""

    def __init__(self):
        self.started = asyncio.Event()

    async def complete(self, prompt: str) -> str:
        self.started.set()
        await asyncio.Event().wait()


@pytest.mark.asyncio
async def test_an_attempt_stopped_by_shutdown_is_resumed_by_the_next_delivery(factory):
    diagnosis_id = new_diagnosis(factory)
    clock = Clock()
    hanging = HangingClient()
    stopping = InProcessJobRunner(factory[0], hanging, SimulatedBenchmarkRunner(clock=clock), clock=clock,
                                  sleep=clock.sleep)
    job_id = enqueue(factory, stopping, diagnosis_id).job_id
    attempt = asyncio.create_task(stopping.run_job(job_id))
    await asyncio.wait_for(hanging.started.wait(), timeout=10)

    attempt.cancel()
    with pytest.raises(asyncio.CancelledError):
        await attempt

    _, jobs = load(factory, diagnosis_id)
    assert (jobs[0].status, jobs[0].attempt_count, jobs[0].error_code) == ("RETRYING", 0, None)
    assert jobs[0].next_retry_at <= clock()
    resuming, _ = runner_for(factory, SPEC_REPLY, clock=clock)
    state = await resuming.run_until_settled(job_id)
    assert (state.status, state.attempt_count) == ("COMPLETED", 1)


@pytest.mark.asyncio
async def test_a_finished_job_is_left_alone(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)
    job_id = enqueue(factory, runner, diagnosis_id).job_id
    await runner.run_until_settled(job_id)

    state = await runner.run_job(job_id)

    assert (state.status, state.attempt_count) == ("COMPLETED", 1)


@pytest.mark.asyncio
async def test_repeated_delivery_of_a_completed_job_does_not_repeat_work(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)
    message = enqueue(factory, runner, diagnosis_id)

    await runner.validate_message(message)
    await runner.run_until_settled(message.job_id)
    await runner.validate_message(message)
    state = await runner.run_until_settled(message.job_id)

    assert (state.status, state.attempt_count) == ("COMPLETED", 1)


def test_pending_messages_recover_persisted_queue_entries(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)
    original = enqueue(factory, runner, diagnosis_id)

    assert runner.pending_messages() == [original]


@pytest.mark.asyncio
async def test_queue_message_cannot_run_a_different_diagnosis(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)
    message = enqueue(factory, runner, diagnosis_id)

    with pytest.raises(JobRefused, match="does not match"):
        await runner.validate_message(JobMessage(message.job_id, uuid4(), message.kind))


@pytest.mark.asyncio
async def test_queue_message_kind_must_match_an_active_job(factory):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)
    message = enqueue(factory, runner, diagnosis_id)

    with pytest.raises(JobRefused, match="kind does not match"):
        await runner.validate_message(JobMessage(message.job_id, diagnosis_id, "runExperiment"))


def stuck_retrying_job(factory, **diagnosis_values):
    """A RETRYING job already due, for a diagnosis built directly in the database."""
    sessions, created = factory
    past = datetime.now(timezone.utc) - timedelta(minutes=5)
    with sessions.begin() as session:
        diagnosis = Diagnosis(project_id=uuid4(), owner_id=uuid4(), request_payload={"goal": "faster"},
                              analysis_context=CONTEXT, **diagnosis_values)
        session.add(diagnosis)
        session.flush()
        created.append(diagnosis.id)
        job = DiagnosisJob(diagnosis_id=diagnosis.id, project_id=diagnosis.project_id, retry_limit=2,
                           status="RETRYING", attempt_count=1, started_at=past, next_retry_at=past,
                           error_code="llm_unavailable", error_message="The language model providers were unavailable.")
        session.add(job)
        session.flush()
        return diagnosis.id, job.id


@pytest.mark.asyncio
async def test_a_job_its_diagnosis_can_no_longer_run_is_failed_not_retried_forever(factory):
    diagnosis_id, job_id = stuck_retrying_job(factory, status="SPEC_DRAFT", draft_spec_payload=SPEC)
    runner, _ = runner_for(factory, SPEC_REPLY)

    state = await asyncio.wait_for(runner.run_until_settled(job_id), timeout=5)

    diagnosis, _ = load(factory, diagnosis_id)
    assert (state.status, state.error_code, state.attempt_count) == ("FAILED", "internal", 2)
    assert state.error_message == "The diagnosis is no longer in a state this job can run in."
    assert diagnosis.status == "SPEC_DRAFT"


@pytest.mark.asyncio
async def test_a_due_retry_held_by_another_worker_returns_instead_of_spinning(factory):
    _, job_id = stuck_retrying_job(factory, status="SPEC_DRAFT")
    runner, _ = runner_for(factory, SPEC_REPLY)

    with factory[0].begin() as other:
        other.scalar(select(DiagnosisJob).where(DiagnosisJob.id == job_id).with_for_update())
        state = await asyncio.wait_for(runner.run_until_settled(job_id), timeout=5)

    assert (state.status, state.attempt_count) == ("RETRYING", 1)


@pytest.mark.asyncio
async def test_an_error_while_claiming_is_recorded_on_the_job(factory, monkeypatch):
    diagnosis_id = new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY, recommendations_reply())
    await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)
    job_id = confirm(factory, runner, diagnosis_id).job_id

    def broken(*args, **kwargs):
        raise ValueError("stored spec no longer matches the contract")

    monkeypatch.setattr(runner_module, "get_locked_spec", broken)
    state = await asyncio.wait_for(runner.run_until_settled(job_id), timeout=5)

    diagnosis, _ = load(factory, diagnosis_id)
    assert (state.status, state.error_code, state.attempt_count) == ("FAILED", "internal", 1)
    assert diagnosis.status == "FAILED"


@pytest.mark.asyncio
async def test_a_database_outage_while_claiming_is_retried(factory, monkeypatch):
    diagnosis_id = new_diagnosis(factory)
    runner, clock = runner_for(factory, SPEC_REPLY, recommendations_reply())
    await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)
    job_id = confirm(factory, runner, diagnosis_id).job_id
    real = runner_module.get_locked_spec
    calls = []

    def flaky(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise OperationalError("SELECT", {}, Exception("connection reset"))
        return real(*args, **kwargs)

    monkeypatch.setattr(runner_module, "get_locked_spec", flaky)
    state = await asyncio.wait_for(runner.run_until_settled(job_id), timeout=5)

    assert (state.status, state.attempt_count) == ("COMPLETED", 2)
    assert clock.sleeps == [30]
    assert load(factory, diagnosis_id)[0].status == "COMPLETED"


@pytest.mark.asyncio
async def test_resume_keeps_going_when_one_job_raises(factory, monkeypatch):
    first, second = new_diagnosis(factory), new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)
    bad_job = enqueue(factory, runner, first).job_id
    enqueue(factory, runner, second)
    real = runner.run_until_settled

    async def sometimes_broken(job_id):
        if job_id == bad_job:
            raise RuntimeError("worker crashed")
        return await real(job_id)

    monkeypatch.setattr(runner, "run_until_settled", sometimes_broken)
    await runner.resume_jobs()

    assert load(factory, second)[1][0].status == "COMPLETED"


@pytest.mark.asyncio
async def test_resume_runs_queued_and_due_retrying_jobs(factory):
    first, second = new_diagnosis(factory), new_diagnosis(factory)
    runner, _ = runner_for(factory, SPEC_REPLY)
    enqueue(factory, runner, first)
    enqueue(factory, runner, second)

    finished = await runner.resume_jobs()

    assert {load(factory, d)[1][0].status for d in (first, second)} == {"COMPLETED"}
    assert len(finished) >= 2
