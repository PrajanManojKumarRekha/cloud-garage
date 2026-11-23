"""The commit of the user's repository a diagnosis was benchmarked on.

`record_repository_source` saves it when the sandbox runner downloads the repository; a retried job saves it again,
and the last download wins. `get_repository_source` reads it back in the shape the DiagnosisResult contract shows it
(`repositorySnapshot`), or None when nothing was recorded. Callers own the commit.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.storage.models import DiagnosisSourceRecord

MAX_REF_CHARS = 255


def record_repository_source(session: Session, diagnosis_id: UUID, *, commit_sha: str | None, ref: str | None,
                             provider: str | None) -> None:
    values = {"commit_sha": commit_sha, "ref": ref[:MAX_REF_CHARS] if ref else None, "provider": provider}
    statement = insert(DiagnosisSourceRecord).values(diagnosis_id=diagnosis_id, **values)
    session.execute(statement.on_conflict_do_update(
        index_elements=[DiagnosisSourceRecord.diagnosis_id],
        set_={**values, "recorded_at": func.clock_timestamp()},
    ))


def get_repository_source(session: Session, diagnosis_id: UUID) -> dict | None:
    row = session.get(DiagnosisSourceRecord, diagnosis_id)
    if row is None:
        return None
    shown = {"commitSha": row.commit_sha, "ref": row.ref, "provider": row.provider}
    shown = {name: value for name, value in shown.items() if value}
    return shown or None
