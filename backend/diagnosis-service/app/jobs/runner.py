"""Run diagnosis jobs in-process on top of the storage helpers (app/storage), with retries.

SCRUM-33's endpoints call `enqueue` (after creating a diagnosis) or `confirm_spec` (when the
user confirms the draft) inside their own transaction, commit, then start
`run_until_settled(message.job_id)` in the background. `resume_jobs` picks up queued and
retrying jobs after a restart. A refused call raises JobRefused, which the endpoint reports as 409.

Storage is synchronous, so each database step runs in a worker thread as its own short
transaction; the model calls happen between them. Starting an attempt is committed first,
so the attempt counts even if the process stops. The whole result of runExperiment
(recommendations, variants, every run, the final result) is saved in one transaction, so a
failure saves none of it and a retry never saves twice. An attempt cancelled by shutdown (a
deploy or restart) puts its job back to RETRYING, due now and not counted, so redelivery
resumes it. A job left RUNNING by a process that was killed outright is not recovered here.
"""

import asyncio
import copy
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.jobs.benchmark import BenchmarkRunner
from app.jobs.context import goal_from_request, project_context_from_json
from app.jobs.lifecycle import (
    DEFAULT_RETRY_LIMIT, DIAGNOSIS_TRANSITIONS, Failure, JobNotAllowed, JobState, after_failure, after_interruption,
    classify, complete, diagnosis_transition, job_kind, start_attempt,
)
from app.jobs.messages import JobMessage
from app.jobs.pipeline import ExperimentOutcome, SandboxJob, SandboxRunner, draft_spec, run_experiment
from app.llm.client import LlmClient
from app.recommendations import ProjectContext
from app.recommendations.findings import find_evidence
from app.sandbox.errors import SandboxFailed, SandboxUnavailable
from app.spec import LockedSpec, lock_spec, utc_now
from app.storage.benchmarks import save_benchmark_run
from app.storage.code_changes import save_code_changes
from app.storage.findings import save_findings
from app.storage.models import Diagnosis, DiagnosisJob
from app.storage.recommendations import save_recommendations
from app.storage.results import complete_diagnosis
from app.storage.specs import get_locked_spec, save_locked_spec
from app.storage.variants import save_variants

logger = logging.getLogger(__name__)
ACTIVE = ("QUEUED", "RUNNING", "RETRYING")
STARTABLE = ("QUEUED", "RETRYING")
NOT_RESUMABLE = Failure("internal", "The diagnosis is no longer in a state this job can run in.", False)
JOB_FIELDS = ("status", "attempt_count", "retry_limit", "started_at", "completed_at", "next_retry_at",
              "error_code", "error_message")


class JobRefused(Exception):
    """The diagnosis cannot take this job now (missing, busy, finished, or not waiting for confirmation)."""


@dataclass(frozen=True)
class _Claim:
    kind: str
    diagnosis_id: UUID
    project_id: UUID
    owner_id: UUID
    request: object
    context: object
    locked: LockedSpec | None


def _state(job: DiagnosisJob) -> JobState:
    return JobState(**{name: getattr(job, name) for name in JOB_FIELDS})


def _apply(job: DiagnosisJob, state: JobState) -> None:
    for name in JOB_FIELDS:
        setattr(job, name, getattr(state, name))


def _locked_row(session: Session, model, row_id: UUID, *, skip_locked: bool = False):
    return session.scalar(select(model).where(model.id == row_id).with_for_update(skip_locked=skip_locked))


def _kind_to_resume(diagnosis: Diagnosis) -> str | None:
    """The kind of an existing job; unlike job_kind, a RUNNING diagnosis is a runExperiment being retried."""
    if diagnosis.status == "SPEC_DRAFT" and diagnosis.draft_spec_payload is None:
        return "draftSpec"
    if diagnosis.status in ("SPEC_LOCKED", "RUNNING"):
        return "runExperiment"
    return None


class InProcessJobRunner:
    def __init__(
        self,
        session_factory: sessionmaker,
        llm: LlmClient,
        benchmark_runner: BenchmarkRunner | None,
        *,
        clock: Callable[[], datetime] = utc_now,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        retry_limit: int = DEFAULT_RETRY_LIMIT,
        contracts_dir: Path | None = None,
        sandbox_runner: SandboxRunner | None = None,
    ) -> None:
        self.sessions = session_factory
        self.llm = llm
        self.benchmark_runner = benchmark_runner
        self.clock = clock
        self.sleep = sleep
        self.retry_limit = retry_limit
        self.contracts_dir = contracts_dir
        self.sandbox_runner = sandbox_runner

    # Called by endpoints inside their transaction; the caller commits.

    def enqueue(self, session: Session, diagnosis_id: UUID) -> JobMessage:
        """Queue the next job for a diagnosis: draftSpec before a draft exists, runExperiment once locked."""
        diagnosis = _locked_row(session, Diagnosis, diagnosis_id)
        if diagnosis is None:
            raise JobRefused("there is no diagnosis with this id")
        try:
            kind = job_kind(diagnosis.status, diagnosis.draft_spec_payload is not None)
        except JobNotAllowed as error:
            raise JobRefused(str(error)) from error
        active = session.scalar(select(DiagnosisJob.id).where(
            DiagnosisJob.diagnosis_id == diagnosis_id, DiagnosisJob.status.in_(ACTIVE)).limit(1))
        if active is not None:
            raise JobRefused("this diagnosis already has an active job")
        job = DiagnosisJob(diagnosis_id=diagnosis.id, project_id=diagnosis.project_id, retry_limit=self.retry_limit)
        session.add(job)
        session.flush()
        return JobMessage(job.id, diagnosis.id, kind)

    def confirm_spec(self, session: Session, diagnosis_id: UUID) -> JobMessage:
        """Lock the user's confirmed draft, mark the diagnosis SPEC_LOCKED, and queue runExperiment."""
        diagnosis = _locked_row(session, Diagnosis, diagnosis_id)
        if diagnosis is None:
            raise JobRefused("there is no diagnosis with this id")
        if diagnosis.status != "SPEC_DRAFT" or diagnosis.draft_spec_payload is None:
            raise JobRefused("only a diagnosis with a spec draft waiting for confirmation can be confirmed")
        locked = lock_spec(diagnosis.draft_spec_payload, self.clock, self.contracts_dir)
        save_locked_spec(session, diagnosis.id, locked, self.contracts_dir)
        diagnosis.status = diagnosis_transition(diagnosis.status, "SPEC_LOCKED")
        session.flush()
        return self.enqueue(session, diagnosis.id)

    # Background execution.

    async def run_job(self, job_id: UUID) -> JobState:
        """Run one attempt if the job is due and not taken by another worker; return the job's state."""
        try:
            claim = await asyncio.to_thread(self._claim, job_id)
        except Exception as error:
            failure = classify(error)
            logger.warning("Diagnosis job %s claim failed: %s (%s)", job_id, failure.code, type(error).__name__)
            return await asyncio.to_thread(self._record_claim_failure, job_id, failure)
        if claim is None:
            return await asyncio.to_thread(self._read, job_id)
        try:
            goal = goal_from_request(claim.request)
            if claim.kind == "draftSpec":
                spec = await draft_spec(goal, self.llm, benchmark=isinstance(claim.request.get("sandbox"), dict))
                return await asyncio.to_thread(self._finish_draft, job_id, spec)
            context = project_context_from_json(goal, claim.context)
            outcome = await run_experiment(claim.locked, context, self.llm, self.benchmark_runner,
                                           self._sandbox_job(claim))
            return await asyncio.to_thread(self._finish_experiment, job_id, claim.diagnosis_id, outcome, context)
        except asyncio.CancelledError:
            # The service is stopping (a deploy or restart). Left RUNNING, the job could never be claimed again, so
            # hand it back for the broker's redelivery to resume. Written directly: this task is being cancelled.
            logger.warning("Diagnosis job %s was interrupted by shutdown; it will resume on redelivery.", job_id)
            self._record_interruption(job_id)
            raise
        except Exception as error:
            failure = classify(error)
            if isinstance(error, (SandboxFailed, SandboxUnavailable)):
                # The user sees only the generic message, so keep the reason here. Sandbox messages are written by
                # this service and never carry a credential.
                logger.warning("Diagnosis job %s attempt failed: %s (%s): %s", job_id, failure.code,
                               type(error).__name__, error)
            else:
                logger.warning("Diagnosis job %s attempt failed: %s (%s)", job_id, failure.code, type(error).__name__)
            return await asyncio.to_thread(self._record_failure, job_id, failure)

    def _sandbox_job(self, claim: _Claim) -> SandboxJob | None:
        """Real benchmarking only with a sandbox runner configured and a target given with the goal."""
        target = claim.request.get("sandbox") if isinstance(claim.request, dict) else None
        if self.sandbox_runner is None or not isinstance(target, dict):
            return None
        return SandboxJob(self.sandbox_runner, claim.diagnosis_id, claim.project_id, claim.owner_id, target)

    async def run_until_settled(self, job_id: UUID) -> JobState:
        """Run attempts, waiting out each retry delay, until the job is no longer RETRYING.

        A retry that is already due but could not start (another worker holds the job) is left to that
        worker: this returns at once rather than trying again in a loop.
        """
        while True:
            state = await self.run_job(job_id)
            if state.status != "RETRYING":
                return state
            wait = (state.next_retry_at - self.clock()).total_seconds()
            if wait <= 0:
                return state
            await self.sleep(wait)

    async def resume_jobs(self) -> list[JobState]:
        """After a restart: settle every queued or retrying job, oldest first.

        It waits out retry delays, so start it as a background task rather than awaiting it at startup.
        One job's error is logged and does not stop the others.
        """
        job_ids = await asyncio.to_thread(self._resumable)
        states = []
        for job_id in job_ids:
            try:
                states.append(await self.run_until_settled(job_id))
            except Exception as error:
                logger.error("Diagnosis job %s could not be resumed (%s)", job_id, type(error).__name__)
        return states

    async def validate_message(self, message: JobMessage) -> None:
        """Ensure a queue message refers to the persisted job and diagnosis it claims to run."""
        await asyncio.to_thread(self._validate_message, message)

    def pending_messages(self) -> list[JobMessage]:
        """Return persisted queued/retrying jobs for Service Bus dispatch recovery."""
        with self.sessions() as session:
            jobs = session.scalars(
                select(DiagnosisJob)
                .where(DiagnosisJob.status.in_(STARTABLE))
                .order_by(DiagnosisJob.queued_at)
            ).all()
            messages: list[JobMessage] = []
            for job in jobs:
                diagnosis = session.get(Diagnosis, job.diagnosis_id)
                kind = _kind_to_resume(diagnosis) if diagnosis is not None else None
                messages.append(JobMessage(job.id, job.diagnosis_id, kind or "draftSpec"))
            return messages

    # Database steps, each one transaction, run in a worker thread.

    def _resumable(self) -> list[UUID]:
        with self.sessions() as session:
            return list(session.scalars(select(DiagnosisJob.id).where(DiagnosisJob.status.in_(STARTABLE))
                                        .order_by(DiagnosisJob.queued_at)))

    def _validate_message(self, message: JobMessage) -> None:
        with self.sessions() as session:
            job = session.get(DiagnosisJob, message.job_id)
            if job is None or job.diagnosis_id != message.diagnosis_id:
                raise JobRefused("the queue message does not match a persisted diagnosis job")
            diagnosis = session.get(Diagnosis, job.diagnosis_id)
            if job.status in ACTIVE and diagnosis is not None:
                expected_kind = _kind_to_resume(diagnosis)
                if expected_kind is not None and message.kind != expected_kind:
                    raise JobRefused("the queue message kind does not match the persisted diagnosis state")

    def _read(self, job_id: UUID) -> JobState:
        with self.sessions() as session:
            job = session.get(DiagnosisJob, job_id)
            if job is None:
                raise JobRefused("there is no job with this id")
            return _state(job)

    def _claim(self, job_id: UUID) -> _Claim | None:
        with self.sessions.begin() as session:
            job = _locked_row(session, DiagnosisJob, job_id, skip_locked=True)
            now = self.clock()
            if job is None or job.status not in STARTABLE or (job.status == "RETRYING" and job.next_retry_at > now):
                return None
            diagnosis = _locked_row(session, Diagnosis, job.diagnosis_id)
            kind = _kind_to_resume(diagnosis)
            if kind is None:
                _apply(job, after_failure(start_attempt(_state(job), now), NOT_RESUMABLE, now))
                return None
            _apply(job, start_attempt(_state(job), now))
            if kind == "runExperiment" and diagnosis.status == "SPEC_LOCKED":
                diagnosis.status = diagnosis_transition(diagnosis.status, "RUNNING")
            locked = get_locked_spec(session, diagnosis.id, self.contracts_dir) if kind == "runExperiment" else None
            return _Claim(kind, diagnosis.id, diagnosis.project_id, diagnosis.owner_id,
                          copy.deepcopy(diagnosis.request_payload),
                          copy.deepcopy(diagnosis.analysis_context), locked)

    def _finish_draft(self, job_id: UUID, spec: dict) -> JobState:
        with self.sessions.begin() as session:
            job = _locked_row(session, DiagnosisJob, job_id)
            diagnosis = _locked_row(session, Diagnosis, job.diagnosis_id)
            diagnosis.draft_spec_payload = spec
            state = complete(_state(job), self.clock())
            _apply(job, state)
            return state

    def _finish_experiment(self, job_id: UUID, diagnosis_id: UUID, outcome: ExperimentOutcome,
                           context: ProjectContext) -> JobState:
        with self.sessions.begin() as session:
            save_recommendations(session, diagnosis_id, {"recommendations": outcome.recommendations.recommendations},
                                 context, spec_hash=outcome.recommendations.spec_hash, contracts_dir=self.contracts_dir)
            save_findings(session, diagnosis_id, find_evidence(context))
            save_variants(session, diagnosis_id, outcome.variants, self.contracts_dir)
            save_code_changes(session, diagnosis_id, outcome.code_changes)
            for run in outcome.runs:
                save_benchmark_run(session, diagnosis_id, run, self.contracts_dir)
            complete_diagnosis(session, diagnosis_id, job_id, outcome.result, self.contracts_dir)
            return _state(session.get(DiagnosisJob, job_id))

    def _record_failure(self, job_id: UUID, failure: Failure) -> JobState:
        with self.sessions.begin() as session:
            job = _locked_row(session, DiagnosisJob, job_id)
            state = after_failure(_state(job), failure, self.clock())
            _apply(job, state)
            if state.status == "FAILED":
                _fail_diagnosis(session, job.diagnosis_id)
            return state

    def _record_interruption(self, job_id: UUID) -> None:
        with self.sessions.begin() as session:
            job = _locked_row(session, DiagnosisJob, job_id)
            if job is not None and job.status == "RUNNING":
                _apply(job, after_interruption(_state(job), self.clock()))

    def _record_claim_failure(self, job_id: UUID, failure: Failure) -> JobState:
        """The claim itself failed and was rolled back: count it as an attempt that failed."""
        with self.sessions.begin() as session:
            job = _locked_row(session, DiagnosisJob, job_id)
            if job is None:
                raise JobRefused("there is no job with this id")
            now = self.clock()
            if job.status not in STARTABLE or (job.status == "RETRYING" and job.next_retry_at > now):
                return _state(job)
            state = after_failure(start_attempt(_state(job), now), failure, now)
            _apply(job, state)
            if state.status == "FAILED":
                _fail_diagnosis(session, job.diagnosis_id)
            return state


def _fail_diagnosis(session: Session, diagnosis_id: UUID) -> None:
    diagnosis = _locked_row(session, Diagnosis, diagnosis_id)
    if "FAILED" in DIAGNOSIS_TRANSITIONS[diagnosis.status]:
        diagnosis.status = diagnosis_transition(diagnosis.status, "FAILED")
