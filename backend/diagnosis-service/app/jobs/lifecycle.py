"""Status rules for diagnosis jobs and diagnoses, with no storage: plain values in, plain values out.

Job:       QUEUED -> RUNNING -> COMPLETED
                      RUNNING -> RETRYING -> RUNNING   (only for failures that may pass)
                      RUNNING -> FAILED                (final; it fails the diagnosis, so a rerun is a new diagnosis)
Diagnosis: SPEC_DRAFT -> SPEC_LOCKED -> RUNNING -> COMPLETED, and any of the first three -> FAILED.

`attempt_count` goes up when an attempt starts; `started_at` is the first start only;
`retry_limit` is how many extra attempts follow the first (2 means 3 attempts).
"""

from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from sqlalchemy.exc import IntegrityError, OperationalError

from app.jobs.context import InvalidContext
from app.llm.fallback import LlmServiceUnavailable
from app.recommendations import RecommendationsFailed
from app.sandbox.errors import (
    RepositoryNeedsReconnect, RepositoryRefNotFound, RepositoryTooLarge, SandboxFailed, SandboxUnavailable,
)
from app.scoring import ScoringInputInvalid
from app.spec import GoalTooLong, SpecCompilationFailed, SpecHashMismatch
from app.storage.benchmarks import BenchmarkStorageError
from app.storage.recommendations import InvalidRecommendations, RecommendationStorageError
from app.storage.results import ResultStorageError
from app.storage.variants import VariantStorageError
from app.variants import VariantPlanFailed

DEFAULT_RETRY_LIMIT = 2
RETRY_DELAYS = (timedelta(seconds=30), timedelta(seconds=120))

JOB_TRANSITIONS: dict[str, set[str]] = {
    "QUEUED": {"RUNNING"},
    "RUNNING": {"COMPLETED", "RETRYING", "FAILED"},
    "RETRYING": {"RUNNING"},
    "COMPLETED": set(),
    "FAILED": set(),
}
DIAGNOSIS_TRANSITIONS: dict[str, set[str]] = {
    "SPEC_DRAFT": {"SPEC_LOCKED", "FAILED"},
    "SPEC_LOCKED": {"RUNNING", "FAILED"},
    "RUNNING": {"COMPLETED", "FAILED"},
    "COMPLETED": set(),
    "FAILED": set(),
}


class TransitionNotAllowed(Exception):
    """A status change the rules do not allow."""


class JobNotAllowed(Exception):
    """No job can run for a diagnosis in its current state."""


@dataclass(frozen=True)
class JobState:
    """The job columns the rules read and write (see app/storage/models.py DiagnosisJob)."""

    status: str
    attempt_count: int
    retry_limit: int
    started_at: datetime | None = None
    completed_at: datetime | None = None
    next_retry_at: datetime | None = None
    error_code: str | None = None
    error_message: str | None = None


@dataclass(frozen=True)
class Failure:
    """A sanitized failure: a short category, our own sentence, and whether trying again may help."""

    code: str
    message: str
    retryable: bool


def _move(job: JobState, target: str) -> None:
    if target not in JOB_TRANSITIONS[job.status]:
        raise TransitionNotAllowed(f"a {job.status} job cannot become {target}")


def new_job(retry_limit: int = DEFAULT_RETRY_LIMIT) -> JobState:
    return JobState(status="QUEUED", attempt_count=0, retry_limit=retry_limit)


def start_attempt(job: JobState, now: datetime) -> JobState:
    _move(job, "RUNNING")
    if job.status == "RETRYING" and now < job.next_retry_at:
        raise TransitionNotAllowed(f"this job is not due to retry until {job.next_retry_at.isoformat()}")
    return replace(job, status="RUNNING", attempt_count=job.attempt_count + 1, started_at=job.started_at or now,
                   next_retry_at=None, error_code=None, error_message=None)


def complete(job: JobState, now: datetime) -> JobState:
    _move(job, "COMPLETED")
    return replace(job, status="COMPLETED", completed_at=now)


def after_interruption(job: JobState, now: datetime) -> JobState:
    """RETRYING and due now: the process stopped mid-attempt (a deploy or restart), so the attempt is not counted."""
    _move(job, "RETRYING")
    return replace(job, status="RETRYING", attempt_count=max(job.attempt_count - 1, 0), next_retry_at=now)


def after_failure(job: JobState, failure: Failure, now: datetime) -> JobState:
    """RETRYING with a retry time if the failure may pass and attempts remain, otherwise FAILED."""
    _move(job, "FAILED")
    errors = {"error_code": failure.code, "error_message": failure.message}
    if failure.retryable and job.attempt_count < job.retry_limit + 1:
        delay = RETRY_DELAYS[min(job.attempt_count, len(RETRY_DELAYS)) - 1]
        return replace(job, status="RETRYING", next_retry_at=now + delay, **errors)
    return replace(job, status="FAILED", completed_at=now, next_retry_at=None, **errors)


def diagnosis_transition(current: str, target: str) -> str:
    if target not in DIAGNOSIS_TRANSITIONS[current]:
        raise TransitionNotAllowed(f"a {current} diagnosis cannot become {target}")
    return target


def job_kind(diagnosis_status: str, has_draft_spec: bool) -> str:
    """draftSpec before there is a draft; runExperiment once the spec is locked; nothing otherwise."""
    if diagnosis_status == "SPEC_DRAFT" and not has_draft_spec:
        return "draftSpec"
    if diagnosis_status == "SPEC_LOCKED":
        return "runExperiment"
    reason = "its spec draft is waiting for the user to confirm it" if diagnosis_status == "SPEC_DRAFT" \
        else f"it is {diagnosis_status}"
    raise JobNotAllowed(f"no job can run for this diagnosis: {reason}")


_FAILURES: list[tuple[tuple[type[BaseException], ...], Failure]] = [
    ((LlmServiceUnavailable,), Failure("llm_unavailable", "The language model providers were unavailable.", True)),
    ((OperationalError,), Failure("database_unavailable", "The database could not be reached.", True)),
    ((SandboxUnavailable,),
     Failure("sandbox_unavailable", "The sandbox engine or the repository could not be reached.", True)),
    # The three ways a repository can fail to download come before SandboxFailed, which they are kinds of.
    ((RepositoryNeedsReconnect,),
     Failure("repository_reconnect_needed",
             "Garage could not read your repository: reconnect your GitHub or Bitbucket account and try again.",
             False)),
    ((RepositoryRefNotFound,),
     Failure("repository_ref_not_found",
             "The repository, or the branch, tag or commit to benchmark, was not found.", False)),
    ((RepositoryTooLarge,),
     Failure("repository_too_large", "The repository is larger than the sandbox is allowed to download.", False)),
    ((SandboxFailed,),
     Failure("sandbox_failed", "The service could not be downloaded, built, started or measured in its sandbox.",
             False)),
    ((SpecCompilationFailed, GoalTooLong),
     Failure("spec_failed", "The goal could not be turned into a benchmark spec.", False)),
    ((RecommendationsFailed,),
     Failure("recommendations_failed", "The model did not return five valid recommendations.", False)),
    ((VariantPlanFailed,),
     Failure("no_variant_plan", "The recommendations could not be split into sandbox variants.", False)),
    ((ScoringInputInvalid,), Failure("scoring_input_invalid", "The benchmark results could not be scored.", False)),
    ((InvalidContext,),
     Failure("bad_context", "The diagnosis is missing its goal or project context, or they are malformed.", False)),
    ((SpecHashMismatch, BenchmarkStorageError, RecommendationStorageError, InvalidRecommendations,
      VariantStorageError, ResultStorageError, IntegrityError),
     Failure("storage_rejected", "Storage refused part of the diagnosis.", False)),
]
INTERNAL = Failure("internal", "Something went wrong inside the diagnosis service.", False)


def classify(error: BaseException) -> Failure:
    """Map an error to its category. The message is ours; the error's own text is never copied."""
    for types, failure in _FAILURES:
        if isinstance(error, types):
            return failure
    return INTERNAL
