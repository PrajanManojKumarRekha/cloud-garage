"""Save scoring output and successful completion without implementing scoring."""

import copy
from collections import Counter
from decimal import Decimal
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.spec.contracts import load_validator
from app.storage.benchmarks import get_benchmark_runs
from app.storage.models import Diagnosis, DiagnosisJob, DiagnosisResultRecord, LockedSpecRecord
from app.storage.sources import get_repository_source
from app.storage.specs import get_locked_spec
from app.storage.variants import get_variants


class ResultStorageError(ValueError):
    """A result cannot be saved against the current diagnosis/evidence."""


def _finite_numbers(value):
    if isinstance(value, dict):
        return all(_finite_numbers(item) for item in value.values())
    if isinstance(value, list):
        return all(_finite_numbers(item) for item in value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return Decimal(str(value)).is_finite()
    return True


def _validate_result(session, diagnosis_id, raw, contracts_dir):
    load_validator("diagnosis-result.schema.json", contracts_dir).validate(raw)
    if not _finite_numbers(raw):
        raise ResultStorageError("Result numbers must be finite")
    locked = get_locked_spec(session, diagnosis_id, contracts_dir)
    if locked is None or raw["specHash"] != locked.spec_hash:
        raise ResultStorageError("Result specHash must match the saved locked spec")
    if raw["runsPerVariant"] != locked.spec["runs"]:
        raise ResultStorageError("runsPerVariant must match the locked spec")
    variants = get_variants(session, diagnosis_id, contracts_dir)
    if variants is None or {v["variantId"] for v in raw["variants"]} != {v["id"] for v in variants}:
        raise ResultStorageError("Result requires the complete saved variant plan")
    runs = get_benchmark_runs(session, diagnosis_id, contracts_dir)
    if raw["source"] == "none" and runs:
        raise ResultStorageError("A result that was not measured cannot have saved runs")
    counts = Counter(run["variantId"] for run in runs if run["outcome"] == "ok")
    gate_types = {check["type"] for check in locked.spec["correctnessGate"]}
    scored = set()
    for summary in raw["variants"]:
        variant_id = summary["variantId"]
        if summary["runCount"] != counts[variant_id]:
            raise ResultStorageError("Result runCount must match saved ok runs")
        if summary["disposition"] == "notBenchmarked" and any(run["variantId"] == variant_id for run in runs):
            raise ResultStorageError("notBenchmarked variants cannot have saved runs")
        if not set(summary.get("failedChecks", [])) <= gate_types:
            raise ResultStorageError("Failed checks must belong to the locked spec's gate")
        if not set(summary.get("metrics", {})) <= set(locked.spec["metrics"]):
            raise ResultStorageError("Result metrics must belong to the locked spec")
        if summary["disposition"] == "scored":
            scored.add(variant_id)
    selected = set(raw["decision"]["variantIds"])
    if not selected <= scored:
        raise ResultStorageError("Decision can select only scored variants")
    if (raw["decision"]["result"] in ("noValidVariant", "notMeasured")) != (not scored):
        raise ResultStorageError("noValidVariant and notMeasured require no scored variants")
    # Median/variance, correctness/constraint decisions, Pareto membership, scores
    # and winner selection are supplied by SCRUM-101, not recomputed here.


def complete_diagnosis(
    session: Session, diagnosis_id: UUID, job_id: UUID, raw: dict, contracts_dir: Path | None = None,
) -> DiagnosisResultRecord:
    """Save result + diagnosis/job completion in one savepoint; caller commits.

    Caller owns authorization, worker claims, and stopping evidence writes after
    completion. A repeat completion is rejected rather than replacing history.
    Earlier pending caller work is flushed before the savepoint starts.
    """
    diagnosis = session.scalar(select(Diagnosis).where(Diagnosis.id == diagnosis_id)
                            .with_for_update().execution_options(populate_existing=True))
    if diagnosis is None:
        raise ResultStorageError("An existing diagnosis is required")
    # Benchmark saves take this same lock, so validation sees a stable run set
    # until the caller ends its transaction. This does not claim a worker job.
    session.scalar(select(LockedSpecRecord).where(LockedSpecRecord.diagnosis_id == diagnosis_id).with_for_update())
    if session.get(DiagnosisResultRecord, diagnosis_id) is not None:
        raise ResultStorageError("This diagnosis already has a final result")
    job = session.scalar(select(DiagnosisJob).where(DiagnosisJob.id == job_id)
                        .with_for_update().execution_options(populate_existing=True))
    if diagnosis.status != "RUNNING" or job is None or job.diagnosis_id != diagnosis_id or job.status != "RUNNING":
        raise ResultStorageError("Diagnosis and its supplied job must both be RUNNING")
    if job.started_at is None or job.attempt_count < 1:
        raise ResultStorageError("Running job requires a started time and an attempt")
    snapshot = copy.deepcopy(raw)
    _validate_result(session, diagnosis_id, snapshot, contracts_dir)
    moment = session.scalar(select(func.clock_timestamp()))
    if moment < job.started_at:
        raise ResultStorageError("Completion cannot precede the job's started time")
    record = DiagnosisResultRecord(diagnosis_id=diagnosis_id, spec_hash=snapshot["specHash"], payload=snapshot)
    with session.begin_nested():
        session.add(record)
        diagnosis.status, diagnosis.completed_at = "COMPLETED", moment
        job.status, job.completed_at = "COMPLETED", moment
        job.error_code, job.error_message, job.next_retry_at = None, None, None
        session.flush()
    return record


def get_diagnosis_result(session: Session, diagnosis_id: UUID, contracts_dir: Path | None = None) -> dict | None:
    """Return a checked independent copy, or None; caller must authorize reads."""
    record = session.get(DiagnosisResultRecord, diagnosis_id)
    if record is None:
        return None
    diagnosis = session.get(Diagnosis, diagnosis_id)
    if diagnosis.status != "COMPLETED" or diagnosis.completed_at is None:
        raise ResultStorageError("A saved result requires a completed diagnosis")
    snapshot = copy.deepcopy(record.payload)
    if record.spec_hash != snapshot.get("specHash"):
        raise ResultStorageError("Stored result hash disagrees with its payload")
    _validate_result(session, diagnosis_id, snapshot, contracts_dir)
    if snapshot.get("source") == "sandbox":
        # Which commit of the user's repository was measured. Only a sandbox result has one, so nothing else
        # ever reads it.
        source = get_repository_source(session, diagnosis_id)
        if source:
            snapshot["repositorySnapshot"] = source
    return snapshot
