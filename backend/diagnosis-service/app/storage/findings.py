"""Save and read the findings detected for a diagnosis.

Findings are computed from the project's code, which is deleted after each run (see app/api/raw_code.py).
They are saved while the code is still available so the evidence can be shown later. Only the finding's
own text is kept (key, kind, component and a one-line detail), never the code itself.
"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.recommendations.findings import Finding
from app.storage.models import DiagnosisFindingRecord


def save_findings(session: Session, diagnosis_id: UUID, findings: list[Finding]) -> int:
    """Save every finding in detected order under the caller's transaction; returns how many were saved.

    Only an exact repeat (same key, kind, component and detail) is dropped. Two findings may share a key, such as the
    same table name in two database components, and each is kept with its own component.
    """
    unique = list(dict.fromkeys(findings))
    session.add_all(
        DiagnosisFindingRecord(
            diagnosis_id=diagnosis_id, key=finding.key, position=position, kind=finding.kind,
            component_id=finding.component_id, detail=finding.detail,
        )
        for position, finding in enumerate(unique)
    )
    session.flush()
    return len(unique)


def get_findings(session: Session, diagnosis_id: UUID) -> list[Finding]:
    """The saved findings in detected order; empty when none were found or none were recorded.

    Callers must check ownership of the diagnosis before reading.
    """
    rows = session.scalars(select(DiagnosisFindingRecord).where(
        DiagnosisFindingRecord.diagnosis_id == diagnosis_id).order_by(DiagnosisFindingRecord.position)).all()
    return [Finding(row.key, row.kind, row.component_id, row.detail) for row in rows]
