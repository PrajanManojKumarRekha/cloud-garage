"""Sandbox execution lifecycle functions for reconciliation and cleanup.

Track when resources were created, who created them, and when they were last active.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.storage.models import SandboxExecutionRecord
from app.spec.locking import utc_now


def update_execution_activity(session: Session, execution_id: UUID, now: datetime | None = None) -> None:
    """Update last_activity_at when harness reports results.

    Call this when the harness successfully reports back, to mark the execution as active.
    Enables reconciliation to distinguish between "actively measuring but slow" and "abandoned".

    Args:
        session: SQLAlchemy session
        execution_id: UUID of the execution to update
        now: Timestamp to use (defaults to current UTC time)
    """
    if now is None:
        now = utc_now()

    session.execute(
        update(SandboxExecutionRecord)
        .where(SandboxExecutionRecord.id == execution_id)
        .values(last_activity_at=now)
    )


def get_execution_metadata(session: Session, execution_id: UUID) -> dict | None:
    """Fetch lifecycle metadata for a sandbox execution.

    Used by reconciliation to determine if a resource is abandoned:
    - Is the execution in the database?
    - What is its status?
    - When was it created?
    - When was it last active?
    - Is it past its deadline?

    Args:
        session: SQLAlchemy session
        execution_id: UUID of the execution

    Returns:
        Dict with execution metadata, or None if not found.
        Keys: execution_id, diagnosis_id, worker_id, created_at, last_activity_at, deadline_at, status
    """
    row = session.query(SandboxExecutionRecord).filter(SandboxExecutionRecord.id == execution_id).first()

    if row is None:
        return None

    return {
        "execution_id": row.id,
        "diagnosis_id": row.diagnosis_id,
        "worker_id": row.worker_id,
        "created_at": row.created_at,
        "last_activity_at": row.last_activity_at,
        "deadline_at": row.deadline_at,
        "status": row.status,
    }
