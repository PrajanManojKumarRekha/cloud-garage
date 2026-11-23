"""Job and diagnosis status rules: which state may follow which, attempt counting, retries, error categories."""

from app.sandbox.errors import (
    RepositoryNeedsReconnect, RepositoryRefNotFound, RepositoryTooLarge, SandboxFailed, SandboxUnavailable,
)
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError, OperationalError

from app.jobs.lifecycle import (
    DIAGNOSIS_TRANSITIONS,
    JOB_TRANSITIONS,
    Failure,
    JobNotAllowed,
    TransitionNotAllowed,
    after_failure,
    classify,
    complete,
    diagnosis_transition,
    job_kind,
    new_job,
    start_attempt,
)
from app.llm.fallback import LlmServiceUnavailable
from app.recommendations import RecommendationsFailed
from app.scoring import ScoringInputInvalid
from app.spec import GoalTooLong, SpecCompilationFailed, SpecHashMismatch, SpecProblem
from app.storage.benchmarks import BenchmarkStorageError
from app.storage.results import ResultStorageError
from app.variants import VariantPlanFailed

T0 = datetime(2026, 10, 29, 12, 0, tzinfo=timezone.utc)
OUTAGE = Failure("llm_unavailable", "The language model providers were unavailable.", retryable=True)
FATAL = Failure("spec_failed", "The goal could not be turned into a benchmark spec.", retryable=False)


def test_a_new_job_is_queued_with_no_attempts():
    job = new_job()

    assert (job.status, job.attempt_count, job.retry_limit) == ("QUEUED", 0, 2)
    assert job.started_at is job.completed_at is job.next_retry_at is job.error_code is None


def test_starting_counts_the_attempt_and_sets_started_at_once():
    first = start_attempt(new_job(), T0)
    retrying = after_failure(first, OUTAGE, T0 + timedelta(seconds=5))
    second = start_attempt(retrying, T0 + timedelta(minutes=5))

    assert (first.status, first.attempt_count, first.started_at) == ("RUNNING", 1, T0)
    assert (second.status, second.attempt_count, second.started_at) == ("RUNNING", 2, T0)
    assert second.next_retry_at is None and second.error_code is None


def test_retry_limit_two_allows_three_attempts_and_the_third_failure_is_final():
    job = new_job(retry_limit=2)
    now = T0
    statuses = []
    for _ in range(3):
        job = start_attempt(job, now)
        job = after_failure(job, OUTAGE, now)
        statuses.append(job.status)
        now = (job.next_retry_at or now) + timedelta(seconds=1)

    assert statuses == ["RETRYING", "RETRYING", "FAILED"]
    assert job.attempt_count == 3
    assert job.completed_at is not None and job.next_retry_at is None
    assert (job.error_code, job.error_message) == (OUTAGE.code, OUTAGE.message)


def test_retry_delays_are_30_then_120_seconds():
    first = after_failure(start_attempt(new_job(), T0), OUTAGE, T0)
    second = after_failure(start_attempt(first, first.next_retry_at), OUTAGE, first.next_retry_at)

    assert first.next_retry_at == T0 + timedelta(seconds=30)
    assert second.next_retry_at == first.next_retry_at + timedelta(seconds=120)


def test_retry_limit_zero_means_one_attempt():
    job = after_failure(start_attempt(new_job(retry_limit=0), T0), OUTAGE, T0)

    assert job.status == "FAILED"


def test_a_failure_that_cannot_pass_is_final_at_once():
    job = after_failure(start_attempt(new_job(), T0), FATAL, T0)

    assert (job.status, job.error_code, job.completed_at, job.next_retry_at) == ("FAILED", "spec_failed", T0, None)


def test_a_retrying_job_cannot_start_before_its_retry_time():
    retrying = after_failure(start_attempt(new_job(), T0), OUTAGE, T0)

    with pytest.raises(TransitionNotAllowed):
        start_attempt(retrying, T0 + timedelta(seconds=29))


def test_completing_clears_errors_and_sets_completed_at():
    retrying = after_failure(start_attempt(new_job(), T0), OUTAGE, T0)
    done = complete(start_attempt(retrying, T0 + timedelta(minutes=1)), T0 + timedelta(minutes=2))

    assert (done.status, done.completed_at, done.error_code, done.error_message) == (
        "COMPLETED", T0 + timedelta(minutes=2), None, None)


@pytest.mark.parametrize("make", [
    lambda: new_job(),                                                       # QUEUED
    lambda: complete(start_attempt(new_job(), T0), T0),                       # COMPLETED
    lambda: after_failure(start_attempt(new_job(), T0), FATAL, T0),           # FAILED
])
def test_only_a_running_job_can_complete_or_fail(make):
    job = make()

    with pytest.raises(TransitionNotAllowed):
        complete(job, T0)
    with pytest.raises(TransitionNotAllowed):
        after_failure(job, OUTAGE, T0)


@pytest.mark.parametrize("make", [
    lambda: start_attempt(new_job(), T0),                                     # RUNNING
    lambda: complete(start_attempt(new_job(), T0), T0),                       # COMPLETED
    lambda: after_failure(start_attempt(new_job(), T0), FATAL, T0),           # FAILED
])
def test_only_a_queued_or_due_retrying_job_can_start(make):
    with pytest.raises(TransitionNotAllowed):
        start_attempt(make(), T0 + timedelta(hours=1))


def test_transition_tables():
    assert JOB_TRANSITIONS == {
        "QUEUED": {"RUNNING"},
        "RUNNING": {"COMPLETED", "RETRYING", "FAILED"},
        "RETRYING": {"RUNNING"},
        "COMPLETED": set(),
        "FAILED": set(),
    }
    assert DIAGNOSIS_TRANSITIONS == {
        "SPEC_DRAFT": {"SPEC_LOCKED", "FAILED"},
        "SPEC_LOCKED": {"RUNNING", "FAILED"},
        "RUNNING": {"COMPLETED", "FAILED"},
        "COMPLETED": set(),
        "FAILED": set(),
    }


def test_diagnosis_transitions_are_checked():
    assert diagnosis_transition("SPEC_DRAFT", "SPEC_LOCKED") == "SPEC_LOCKED"
    with pytest.raises(TransitionNotAllowed):
        diagnosis_transition("SPEC_DRAFT", "RUNNING")
    with pytest.raises(TransitionNotAllowed):
        diagnosis_transition("COMPLETED", "FAILED")


@pytest.mark.parametrize("status, has_draft, kind", [
    ("SPEC_DRAFT", False, "draftSpec"),
    ("SPEC_LOCKED", False, "runExperiment"),
    ("SPEC_LOCKED", True, "runExperiment"),
])
def test_job_kind_follows_the_diagnosis(status, has_draft, kind):
    assert job_kind(status, has_draft) == kind


@pytest.mark.parametrize("status, has_draft", [
    ("SPEC_DRAFT", True), ("RUNNING", False), ("COMPLETED", True), ("FAILED", False),
])
def test_no_job_is_allowed_otherwise(status, has_draft):
    with pytest.raises(JobNotAllowed):
        job_kind(status, has_draft)


def problems():
    return [SpecProblem("x", "y")]


@pytest.mark.parametrize("error, code, retryable", [
    (LlmServiceUnavailable("gemini: 503 key=sk-secret"), "llm_unavailable", True),
    (OperationalError("SELECT 1", {}, Exception("connection refused password=hunter2")), "database_unavailable", True),
    (SpecCompilationFailed(problems(), 3), "spec_failed", False),
    (GoalTooLong("too long"), "spec_failed", False),
    (RecommendationsFailed(problems(), 3), "recommendations_failed", False),
    (VariantPlanFailed(problems()), "no_variant_plan", False),
    (ScoringInputInvalid(problems()), "scoring_input_invalid", False),
    (SpecHashMismatch("changed"), "storage_rejected", False),
    (BenchmarkStorageError("duplicate"), "storage_rejected", False),
    (ResultStorageError("bad"), "storage_rejected", False),
    (IntegrityError("INSERT", {}, Exception("dup")), "storage_rejected", False),
    (SandboxUnavailable("the Docker engine is not running"), "sandbox_unavailable", True),
    (SandboxFailed("the baseline could not be measured"), "sandbox_failed", False),
    (RepositoryNeedsReconnect("the connection must be renewed"), "repository_reconnect_needed", False),
    (RepositoryRefNotFound("the branch was not found"), "repository_ref_not_found", False),
    (RepositoryTooLarge("larger than 50 MB"), "repository_too_large", False),
    (KeyError("boom"), "internal", False),
])
def test_classify(error, code, retryable):
    failure = classify(error)

    assert (failure.code, failure.retryable) == (code, retryable)
    assert failure.message and failure.message.endswith(".")


def test_classified_messages_never_repeat_the_error_text():
    for error in (LlmServiceUnavailable("key=sk-secret"), OperationalError("x", {}, Exception("password=hunter2")),
                  KeyError("sk-secret")):
        message = classify(error).message
        assert "secret" not in message and "hunter2" not in message
