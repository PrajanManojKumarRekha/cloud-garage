"""Save/read confirmed specs using the engine's existing contract and hash rules."""

from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session

from app.spec.contracts import load_validator
from app.spec.locking import LockedSpec, verify_lock
from app.spec.validation import require_valid_spec
from app.storage.models import LockedSpecRecord


def _validated_copy(locked: LockedSpec, contracts_dir: Path | None) -> tuple[LockedSpec, datetime]:
    data = locked.to_dict()  # Deep copy protects stored JSON from caller mutations.
    load_validator("locked-benchmark-spec.schema.json", contracts_dir).validate(data)
    require_valid_spec(data["spec"], contracts_dir)
    snapshot = LockedSpec.from_dict(data)
    verify_lock(snapshot)
    # The schema requires trailing Z; parsing also rejects impossible calendar dates.
    moment = datetime.fromisoformat(snapshot.locked_at)
    return snapshot, moment


def save_locked_spec(
    session: Session, diagnosis_id: UUID, locked: LockedSpec, contracts_dir: Path | None = None,
) -> LockedSpecRecord:
    """Validate and insert; caller owns commit/rollback and diagnosis status.

    A missing parent or duplicate diagnosis ID raises database IntegrityError.
    After a database error the caller must roll back its transaction.
    """
    snapshot, moment = _validated_copy(locked, contracts_dir)
    record = LockedSpecRecord(
        diagnosis_id=diagnosis_id, spec_payload=snapshot.spec,
        spec_hash=snapshot.spec_hash, locked_at=moment,
    )
    session.add(record)
    session.flush()
    return record


def get_locked_spec(
    session: Session, diagnosis_id: UUID, contracts_dir: Path | None = None,
) -> LockedSpec | None:
    """Return a verified engine LockedSpec, or None if no record exists.

    This internal helper does not authorize a user; future endpoints must first
    verify ownership of the diagnosis. No LLM calls or status transitions occur.
    """
    record = session.get(LockedSpecRecord, diagnosis_id)
    if record is None:
        return None
    locked = LockedSpec(
        spec=record.spec_payload, spec_hash=record.spec_hash,
        locked_at=record.locked_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
    )
    snapshot, _ = _validated_copy(locked, contracts_dir)
    return snapshot
