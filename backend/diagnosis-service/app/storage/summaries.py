"""Read-only history rows for a project's diagnoses (no writes, no commits)."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.storage.models import Diagnosis, DiagnosisJob, RecommendationRecord

GOAL_PREVIEW_CHARS = 200
MAX_PAGE_SIZE = 100


def list_diagnosis_summaries(
    session: Session, project_id: UUID, owner_id: UUID, page: int, size: int
) -> tuple[list[dict], int]:
    """One page of the owner's diagnoses for a project, newest first, and the total number of them.

    Order is created_at descending, then id descending, so a page never repeats or skips a row. The
    latest job is the one with the greatest queued_at, then the greatest id. The top bottleneck type
    is that of the rank 1 recommendation; the finding count is the number of saved recommendations
    (None when there are none). The goal is cut to its first GOAL_PREVIEW_CHARS characters.
    """
    mine = (Diagnosis.project_id == project_id, Diagnosis.owner_id == owner_id)
    latest_job_status = (
        select(DiagnosisJob.status)
        .where(DiagnosisJob.diagnosis_id == Diagnosis.id)
        .order_by(DiagnosisJob.queued_at.desc(), DiagnosisJob.id.desc())
        .limit(1)
        .scalar_subquery()
    )
    top_bottleneck_type = (
        select(RecommendationRecord.bottleneck_type)
        .where(RecommendationRecord.diagnosis_id == Diagnosis.id, RecommendationRecord.rank == 1)
        .scalar_subquery()
    )
    finding_count = (
        select(func.count())
        .select_from(RecommendationRecord)
        .where(RecommendationRecord.diagnosis_id == Diagnosis.id)
        .scalar_subquery()
    )
    rows = session.execute(
        select(
            Diagnosis.id, Diagnosis.project_id, Diagnosis.request_payload["goal"].astext.label("goal"),
            Diagnosis.status, Diagnosis.created_at, Diagnosis.updated_at, Diagnosis.completed_at,
            latest_job_status.label("job_status"),
            top_bottleneck_type.label("top_bottleneck_type"),
            finding_count.label("finding_count"),
        )
        .where(*mine)
        .order_by(Diagnosis.created_at.desc(), Diagnosis.id.desc())
        .offset(page * size)
        .limit(size)
    ).all()
    total = session.scalar(select(func.count()).select_from(Diagnosis).where(*mine)) or 0
    summaries = [
        {
            "id": row.id, "project_id": row.project_id,
            "goal": row.goal[:GOAL_PREVIEW_CHARS] if row.goal is not None else None,
            "status": row.status, "created_at": row.created_at, "updated_at": row.updated_at,
            "completed_at": row.completed_at, "job_status": row.job_status,
            "top_bottleneck_type": row.top_bottleneck_type, "finding_count": row.finding_count or None,
        }
        for row in rows
    ]
    return summaries, total
