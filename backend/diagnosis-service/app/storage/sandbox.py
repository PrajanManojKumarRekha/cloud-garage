"""Sandbox executions: one per variant run, with a token only its harness holds.

`create_execution` makes the row and returns the raw token once; only its SHA-256 is stored. The harness
reports all its runs in one request (`record_results`): the token must match (compared in constant time), the
execution must still be PENDING and before its deadline, and the runs must pass the same checks as scoring
(contract, seeds, the spec's metrics and gate) plus: every run from this execution's variant, measured in a
sandbox, and every run the spec asks for present. Results are accepted exactly once. Callers own the commit.
"""

import copy
import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.scoring.runs import check_runs
from app.spec.validation import SpecProblem
from app.storage.models import SandboxExecutionRecord
from app.storage.sandbox_lifecycle import update_execution_activity
from app.storage.specs import get_locked_spec

VARIANT_IDS = ("baseline", "sandboxA", "sandboxB", "solo")
TOKEN_BYTES = 32
MAX_ERROR_CHARS = 2000
TIMED_OUT = "no results before the deadline"


class UnknownExecution(LookupError):
    """No execution has this id."""


class BadToken(PermissionError):
    """The token does not belong to this execution."""


class ExecutionClosed(Exception):
    """The execution is no longer waiting for results; `status` says why."""

    def __init__(self, status: str) -> None:
        super().__init__(f"this execution is already {status} and takes no more results")
        self.status = status


class InvalidResults(ValueError):
    """The runs break the rules; `problems` lists every one."""

    def __init__(self, problems: list[SpecProblem]) -> None:
        super().__init__("; ".join(f"{p.path}: {p.message}" for p in problems))
        self.problems = problems


@dataclass(frozen=True)
class Execution:
    id: UUID
    variant_id: str
    status: str
    results: list | None
    error: str | None
    deadline_at: datetime


def _digest(token: str) -> bytes:
    return hashlib.sha256(token.encode("utf-8")).digest()


def _execution_id(value: object) -> UUID:
    try:
        return value if isinstance(value, UUID) else UUID(str(value))
    except ValueError:
        raise UnknownExecution() from None


def create_execution(session: Session, diagnosis_id: UUID, variant_id: str, deadline_at: datetime) -> tuple[UUID, str]:
    """A new PENDING execution and its raw token, which is returned here once and never stored."""
    if variant_id not in VARIANT_IDS:
        raise ValueError(f"unknown variant {variant_id!r}")
    token = secrets.token_urlsafe(TOKEN_BYTES)
    row = SandboxExecutionRecord(diagnosis_id=diagnosis_id, variant_id=variant_id, token_sha256=_digest(token),
                                 deadline_at=deadline_at)
    session.add(row)
    session.flush()
    return row.id, token


def _locked_row(session: Session, execution_id: object, token: str) -> SandboxExecutionRecord:
    row = session.scalar(select(SandboxExecutionRecord)
                         .where(SandboxExecutionRecord.id == _execution_id(execution_id)).with_for_update())
    if row is None:
        raise UnknownExecution()
    if not hmac.compare_digest(bytes(row.token_sha256), _digest(token)):
        raise BadToken()
    return row


def check_token(session: Session, execution_id: object, token: str) -> None:
    """Raise UnknownExecution or BadToken unless `token` belongs to this execution."""
    _locked_row(session, execution_id, token)


def _result_problems(results: object, variant_id: str, spec: dict) -> list[SpecProblem]:
    if not isinstance(results, list):
        return [SpecProblem("results", "must be a list")]
    # check_runs names the list "runs"; here it arrived as "results".
    problems = {SpecProblem("results" + p.path[len("runs"):], p.message) for p in check_runs(spec, results)}
    for index, run in enumerate(results):
        if not isinstance(run, dict):
            continue
        if isinstance(run.get("variantId"), str) and run["variantId"] != variant_id:
            problems.add(SpecProblem(f"results[{index}].variantId",
                                     f"must be {variant_id}, the variant this execution measured (got {run['variantId']})"))
        if isinstance(run.get("source"), str) and run["source"] != "sandbox":
            problems.add(SpecProblem(f"results[{index}].source", f"must be sandbox (got {run['source']})"))
    numbers = {run.get("runNumber") for run in results if isinstance(run, dict)}
    for number in range(1, spec["runs"] + 1):
        if number not in numbers:
            problems.add(SpecProblem("results", f"run {number} is missing; the spec asks for {spec['runs']} runs"))
    return sorted(problems, key=lambda problem: (problem.path, problem.message))


def record_results(
    session: Session, execution_id: object, token: str, results: object, *, now: datetime,
    contracts_dir: Path | None = None,
) -> None:
    """Accept the harness's runs once. A report after the deadline closes the execution as TIMED_OUT (flushed, so a
    caller that commits keeps that) and is refused."""
    row = _locked_row(session, execution_id, token)
    if row.status != "PENDING":
        raise ExecutionClosed(row.status)
    if now > row.deadline_at:
        row.status, row.error, row.updated_at = "TIMED_OUT", TIMED_OUT, func.clock_timestamp()
        session.flush()
        raise ExecutionClosed("TIMED_OUT")
    locked = get_locked_spec(session, row.diagnosis_id, contracts_dir)
    if locked is None:
        raise RuntimeError("a sandbox execution exists for a diagnosis without a locked spec")
    problems = _result_problems(results, row.variant_id, locked.spec)
    if problems:
        raise InvalidResults(problems)
    update_execution_activity(session, row.id, now)
    row.status, row.results, row.updated_at = "REPORTED", copy.deepcopy(results), func.clock_timestamp()
    session.flush()


def fail_execution(session: Session, execution_id: UUID, message: str) -> bool:
    """Mark a PENDING execution FAILED with a plain reason; False when it was already settled."""
    row = session.scalar(select(SandboxExecutionRecord)
                         .where(SandboxExecutionRecord.id == execution_id).with_for_update())
    if row is None or row.status != "PENDING":
        return False
    row.status, row.error, row.updated_at = "FAILED", message[:MAX_ERROR_CHARS], func.clock_timestamp()
    session.flush()
    return True


def expire_overdue(session: Session, diagnosis_id: UUID, now: datetime) -> int:
    """Close this diagnosis's PENDING executions whose deadline has passed; returns how many."""
    result = session.execute(
        update(SandboxExecutionRecord)
        .where(SandboxExecutionRecord.diagnosis_id == diagnosis_id, SandboxExecutionRecord.status == "PENDING",
               SandboxExecutionRecord.deadline_at < now)
        .values(status="TIMED_OUT", error=TIMED_OUT, updated_at=func.clock_timestamp())
        .execution_options(synchronize_session="fetch")
    )
    return result.rowcount


def list_executions(session: Session, diagnosis_id: UUID) -> list[Execution]:
    """This diagnosis's executions, oldest first."""
    rows = session.scalars(select(SandboxExecutionRecord).where(SandboxExecutionRecord.diagnosis_id == diagnosis_id)
                           .order_by(SandboxExecutionRecord.created_at, SandboxExecutionRecord.id)).all()
    return [Execution(row.id, row.variant_id, row.status, copy.deepcopy(row.results), row.error, row.deadline_at)
            for row in rows]
