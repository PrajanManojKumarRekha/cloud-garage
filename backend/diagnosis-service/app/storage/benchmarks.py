"""Persist BenchmarkResult records; do not execute, score, or choose a winner."""

import copy
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.spec.contracts import load_validator
from app.storage.models import BenchmarkMetricRecord, BenchmarkRunRecord, LockedSpecRecord
from app.storage.specs import get_locked_spec
from app.storage.variants import get_variants


class BenchmarkStorageError(ValueError):
    """Missing prerequisites, duplicate evidence, or invalid cross-record values."""


def _validated_run(raw: dict, spec: dict, contracts_dir: Path | None):
    load_validator("benchmark-result.schema.json", contracts_dir).validate(raw)
    start, finish = datetime.fromisoformat(raw["startedAt"]), datetime.fromisoformat(raw["finishedAt"])
    if finish < start:
        raise BenchmarkStorageError("Run finishedAt cannot precede startedAt")
    if raw["runNumber"] > spec["runs"]:
        raise BenchmarkStorageError("Run number exceeds the locked spec's requested run count")
    if raw["seed"] != int(spec["seed"]) + int(raw["runNumber"]) - 1:
        raise BenchmarkStorageError("Run seed must equal spec seed + run number - 1")
    if raw["outcome"] == "ok":
        if not set(raw["metrics"]) <= set(spec["metrics"]):
            raise BenchmarkStorageError("Run metrics must be measured by the locked spec")
        required = Counter(check["type"] for check in spec["correctnessGate"])
        supplied = Counter(check["type"] for check in raw["correctness"])
        if supplied != required:
            raise BenchmarkStorageError("Correctness results must cover exactly the locked spec's gate checks")
        numbers = list(raw["metrics"].values()) + [check["observed"] for check in raw["correctness"] if "observed" in check]
        if not all(Decimal(str(value)).is_finite() for value in numbers):
            raise BenchmarkStorageError("Run measurements and observations must be finite numbers")
        if "errorRate" in raw["metrics"] and raw["metrics"]["errorRate"] > 1:
            raise BenchmarkStorageError("errorRate must be a fraction between 0 and 1")
    return start, finish


def save_benchmark_run(
    session: Session, diagnosis_id: UUID, raw: dict, contracts_dir: Path | None = None,
) -> BenchmarkRunRecord:
    """Save a run and metrics atomically; caller owns outer commit and authorization.

    The producer must use the agreed seed formula. State transitions, actual
    benchmark execution and error-message sanitization remain caller concerns.
    """
    parent = session.scalar(select(LockedSpecRecord).where(
        LockedSpecRecord.diagnosis_id == diagnosis_id).with_for_update())
    if parent is None:
        raise BenchmarkStorageError("An existing diagnosis with a locked spec is required")
    locked = get_locked_spec(session, diagnosis_id, contracts_dir)
    snapshot = copy.deepcopy(raw)
    start, finish = _validated_run(snapshot, locked.spec, contracts_dir)
    variants = get_variants(session, diagnosis_id, contracts_dir)
    if variants is None or snapshot["variantId"] not in {variant["id"] for variant in variants}:
        raise BenchmarkStorageError("A complete saved variant plan is required")
    identity = (diagnosis_id, snapshot["variantId"], int(snapshot["runNumber"]))
    if session.get(BenchmarkRunRecord, identity) is not None:
        raise BenchmarkStorageError("This benchmark run is already saved")
    record = BenchmarkRunRecord(
        diagnosis_id=diagnosis_id, variant_id=snapshot["variantId"], run_number=int(snapshot["runNumber"]),
        seed=int(snapshot["seed"]), source=snapshot["source"], outcome=snapshot["outcome"],
        error_message=snapshot.get("errorMessage"), correctness=snapshot.get("correctness"),
        started_at=start, finished_at=finish,
    )
    metrics = [BenchmarkMetricRecord(
        diagnosis_id=diagnosis_id, variant_id=record.variant_id, run_number=record.run_number,
        metric_name=name, value=Decimal(str(value)),
    ) for name, value in snapshot.get("metrics", {}).items()]
    # A failed metric insert must undo the run as well. Earlier pending work is
    # flushed before the savepoint; the caller still owns the outer transaction.
    with session.begin_nested():
        session.add(record)
        session.flush()
        session.add_all(metrics)
        session.flush()
    return record


def _to_dict(record: BenchmarkRunRecord) -> dict:
    def number(value: Decimal):
        return int(value) if value == value.to_integral_value() else float(value)

    raw = {
        "variantId": record.variant_id, "runNumber": record.run_number, "seed": int(record.seed),
        "source": record.source, "outcome": record.outcome,
        "startedAt": record.started_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "finishedAt": record.finished_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    if record.outcome == "ok":
        raw.update(metrics={metric.metric_name: number(metric.value) for metric in record.metrics},
                   correctness=copy.deepcopy(record.correctness))
    else:
        raw["errorMessage"] = record.error_message
    return raw


def get_benchmark_run(
    session: Session, diagnosis_id: UUID, variant_id: str, run_number: int, contracts_dir: Path | None = None,
) -> dict | None:
    """Return a checked BenchmarkResult, or None. Caller must authorize the read."""
    record = session.get(BenchmarkRunRecord, (diagnosis_id, variant_id, run_number))
    if record is None:
        return None
    raw = _to_dict(record)
    locked = get_locked_spec(session, diagnosis_id, contracts_dir)
    _validated_run(raw, locked.spec, contracts_dir)
    return raw


def get_benchmark_runs(session: Session, diagnosis_id: UUID, contracts_dir: Path | None = None) -> list[dict]:
    """Return all stored runs by variant and run number; empty list if none."""
    records = session.scalars(select(BenchmarkRunRecord).where(
        BenchmarkRunRecord.diagnosis_id == diagnosis_id).order_by(
        BenchmarkRunRecord.variant_id, BenchmarkRunRecord.run_number)).all()
    return [get_benchmark_run(session, diagnosis_id, row.variant_id, row.run_number, contracts_dir) for row in records]
