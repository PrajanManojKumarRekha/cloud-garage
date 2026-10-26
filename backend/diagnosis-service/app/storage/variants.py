"""Save/read the planner's complete plan; never choose or execute experiments."""

import copy
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.spec.contracts import load_validator
from app.storage.models import LockedSpecRecord, VariantRecord, VariantRecommendationRecord
from app.storage.recommendations import get_recommendations
from app.storage.specs import get_locked_spec

VARIANT_IDS = ("baseline", "sandboxA", "sandboxB", "solo")


class VariantStorageError(ValueError):
    """Missing prerequisites, invalid grouping, conflicting ranks, or existing plan."""


def _validate_plan(raw: list[dict], recommendations: dict | None, contracts_dir: Path | None):
    if not isinstance(raw, list) or len(raw) != 4:
        raise VariantStorageError("A complete plan must contain exactly four variants")
    validator = load_validator("variant.schema.json", contracts_dir)
    for variant in raw:
        validator.validate(variant)
    if {variant["id"] for variant in raw} != set(VARIANT_IDS):
        raise VariantStorageError("Use baseline, sandboxA, sandboxB and solo exactly once")
    ranks = [rank for variant in raw for rank in variant["recommendationRanks"]]
    if sorted(ranks) != [1, 2, 3, 4, 5]:
        raise VariantStorageError("Every recommendation rank from 1 to 5 must appear exactly once")
    if recommendations is None:
        raise VariantStorageError("Five saved recommendations are required before saving variants")
    by_rank = {item["rank"]: item for item in recommendations["recommendations"]}
    for variant in raw:
        group = set(variant["recommendationRanks"])
        for rank in group:
            if group.intersection(by_rank[rank]["conflictsWith"]):
                raise VariantStorageError(f"Variant {variant['id']} contains conflicting recommendations")


def save_variants(
    session: Session, diagnosis_id: UUID, raw: list[dict], contracts_dir: Path | None = None,
) -> list[VariantRecord]:
    """Validate and flush four variants/five links; caller commits or rolls back.

    Rejects existing plans. Callers must authorize access first. No LLM calls,
    planner fallback decisions, status transitions, or experiment execution.
    """
    parent = session.scalar(select(LockedSpecRecord).where(
        LockedSpecRecord.diagnosis_id == diagnosis_id).with_for_update())
    if parent is None:
        raise VariantStorageError("An existing diagnosis with a locked spec is required")
    get_locked_spec(session, diagnosis_id, contracts_dir)  # Reuse content/hash verification.
    if session.scalar(select(VariantRecord.variant_id).where(
            VariantRecord.diagnosis_id == diagnosis_id).limit(1)) is not None:
        raise VariantStorageError("A variant plan is already saved for this diagnosis")
    recommendations = get_recommendations(session, diagnosis_id, contracts_dir)
    snapshot = copy.deepcopy(raw)
    _validate_plan(snapshot, recommendations, contracts_dir)
    by_id = {item["id"]: item for item in snapshot}
    variants = [VariantRecord(diagnosis_id=diagnosis_id, variant_id=name) for name in VARIANT_IDS]
    links = [VariantRecommendationRecord(
        diagnosis_id=diagnosis_id, variant_id=name, rank=int(rank),
    ) for name in VARIANT_IDS for rank in sorted(by_id[name]["recommendationRanks"])]

    # Undo all variant/link inserts together on failure; earlier work remains
    # pending in the outer transaction. Starting a savepoint flushes earlier work.
    with session.begin_nested():
        session.add_all(variants)
        session.flush()
        session.add_all(links)
        session.flush()
    return variants


def get_variants(
    session: Session, diagnosis_id: UUID, contracts_dir: Path | None = None,
) -> list[dict] | None:
    """Reconstruct the shared Variant shapes in fixed order, with sorted ranks.

    None means no plan. Partial/malformed administrative inserts raise rather
    than being returned as a complete plan. Caller must check ownership.
    """
    variants = session.scalars(select(VariantRecord).where(
        VariantRecord.diagnosis_id == diagnosis_id)).all()
    if not variants:
        return None
    by_id = {row.variant_id: row for row in variants}
    raw = [{"id": name, "recommendationRanks": [link.rank for link in by_id[name].recommendation_links]}
        for name in VARIANT_IDS if name in by_id]
    _validate_plan(raw, get_recommendations(session, diagnosis_id, contracts_dir), contracts_dir)
    return raw
