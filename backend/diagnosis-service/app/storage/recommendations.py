"""Persist validated engine output without generation, replacement, or commits."""

import copy
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.recommendations.context import ProjectContext
from app.recommendations.validation import validate_recommendation_list
from app.spec.contracts import load_validator
from app.spec.validation import SpecProblem
from app.storage.models import LockedSpecRecord, RecommendationRecord
from app.storage.specs import get_locked_spec


class RecommendationStorageError(ValueError):
    """The parent spec is missing, provenance differs, or findings already exist."""


class InvalidRecommendations(ValueError):
    """Engine validator found invalid fields or project/spec references."""

    def __init__(self, problems: list[SpecProblem]):
        self.problems = problems
        super().__init__("Invalid recommendations: " + "; ".join(f"{p.path}: {p.message}" for p in problems))


def save_recommendations(
    session: Session, diagnosis_id: UUID, raw: dict, project: ProjectContext, *,
    spec_hash: str, contracts_dir: Path | None = None,
) -> list[RecommendationRecord]:
    """Save all five under the caller's transaction; do not replace an old list.

    Pass the generation result's spec_hash and the actual project's context.
    The context type does not carry a project ID, so the caller must associate
    it with the correct authorized diagnosis. No status transitions or LLM calls.
    """
    # Serialize cooperating writers for this diagnosis until the outer transaction
    # ends. The immutable spec still permits SELECT FOR UPDATE, which edits no data.
    parent = session.scalar(select(LockedSpecRecord).where(
        LockedSpecRecord.diagnosis_id == diagnosis_id).with_for_update())
    if parent is None:
        raise RecommendationStorageError("An existing diagnosis with a locked spec is required")
    locked = get_locked_spec(session, diagnosis_id, contracts_dir)
    if spec_hash != locked.spec_hash:
        raise RecommendationStorageError("Recommendation source hash does not match the saved locked spec")
    if session.scalar(select(RecommendationRecord.rank).where(
            RecommendationRecord.diagnosis_id == diagnosis_id).limit(1)) is not None:
        raise RecommendationStorageError("Recommendations are already saved for this diagnosis")

    snapshot = copy.deepcopy(raw)
    problems = validate_recommendation_list(
        snapshot, project, measured_metrics=locked.spec["metrics"], contracts_dir=contracts_dir,
    )
    if problems:
        raise InvalidRecommendations(problems)
    records = [RecommendationRecord(
        diagnosis_id=diagnosis_id, rank=item["rank"], payload=item,
        bottleneck_type=item["bottleneck"]["type"], component_id=UUID(item["bottleneck"]["componentId"]),
    ) for item in sorted(snapshot["recommendations"], key=lambda item: item["rank"])]

    # Put an undo marker before saving the five recommendations.
    # If saving fails, undo this list while keeping earlier work pending.
    # Earlier pending changes are sent to the database before the marker.
    # The caller still decides whether to commit or undo the whole transaction.
    with session.begin_nested():
        session.add_all(records)
        session.flush()
    return records


def get_recommendations(
    session: Session, diagnosis_id: UUID, contracts_dir: Path | None = None,
) -> dict | None:
    """Return a fresh, rank-ordered RecommendationList or None if none is stored.

    Validates its schema; project/metric checks happen on save. Future endpoints
    must verify ownership before reading. A partial raw-SQL list raises rather
    than masquerading as a complete result.
    """
    records = session.scalars(select(RecommendationRecord).where(
        RecommendationRecord.diagnosis_id == diagnosis_id).order_by(RecommendationRecord.rank)).all()
    if not records:
        return None
    raw = {"recommendations": [copy.deepcopy(row.payload) for row in records]}
    load_validator("recommendation-list.schema.json", contracts_dir).validate(raw)
    return raw
