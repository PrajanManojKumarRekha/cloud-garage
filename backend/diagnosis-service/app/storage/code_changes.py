"""Save and read the code changes each variant was built with, as paths and counts only.

The user's repository code is deleted after each run (app/api/raw_code.py), so what is kept here is a summary:
for every (variant, rank) the files touched and how many edits and lines changed. Nothing in this table can hold
source text: it is checked here before saving and again by constraints in the database.
"""

import re
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.storage.models import VariantCodeChangeRecord

MAX_FILES = 50
MAX_PATH_CHARS = 500
FILE_KEYS = frozenset({"path", "edits", "linesAdded", "linesRemoved"})
# The same relative-path rule as app.patches.prompting: no leading slash, no "..", plain path characters.
_SAFE_PATH = re.compile(r"^(?!/)(?!.*(^|/)\.\.(/|$))[A-Za-z0-9._@+/-]{1,500}$")


class CodeChangeStorageError(ValueError):
    """A change's files are not just paths and counts, or are too many."""


def _count(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _check_files(files: object) -> None:
    if not isinstance(files, list) or len(files) > MAX_FILES:
        raise CodeChangeStorageError(f"files must be a list of at most {MAX_FILES} entries")
    for entry in files:
        if not isinstance(entry, dict) or set(entry) != FILE_KEYS:
            raise CodeChangeStorageError("each file must have exactly path, edits, linesAdded and linesRemoved")
        path = entry["path"]
        if not isinstance(path, str) or len(path) > MAX_PATH_CHARS or not _SAFE_PATH.match(path):
            raise CodeChangeStorageError("a file path must be a plain relative path")
        if not all(_count(entry[key]) for key in ("edits", "linesAdded", "linesRemoved")):
            raise CodeChangeStorageError("edit and line counts must be non-negative integers")


def save_code_changes(session: Session, diagnosis_id: UUID, changes: list[dict]) -> int:
    """Save rows `{variantId, rank, rebased, files}` under the caller's transaction; returns how many.

    The variants must already be saved. Only `files` is checked here for content; ranks and variant ids are
    checked by the database.
    """
    for change in changes:
        _check_files(change["files"])
    session.add_all(
        VariantCodeChangeRecord(diagnosis_id=diagnosis_id, variant_id=change["variantId"], rank=change["rank"],
                                rebased=change["rebased"], files=change["files"])
        for change in changes
    )
    session.flush()
    return len(changes)


def get_code_changes(session: Session, diagnosis_id: UUID) -> list[dict]:
    """The saved rows in variant then rank order; empty when none were saved or none were recorded.

    Callers must check ownership of the diagnosis before reading.
    """
    rows = session.scalars(select(VariantCodeChangeRecord).where(
        VariantCodeChangeRecord.diagnosis_id == diagnosis_id).order_by(
        VariantCodeChangeRecord.variant_id, VariantCodeChangeRecord.rank)).all()
    return [{"variantId": row.variant_id, "rank": row.rank, "rebased": row.rebased, "files": row.files}
            for row in rows]
