"""Assemble the evidence behind a COMPLETED diagnosis from what the run saved (contracts/diagnosis-evidence.schema.json).

Nothing here is computed afresh from the user's code, which is deleted after each run: findings, code changes and
runs are read back as saved, and the variants' dispositions come from the saved result so the evidence can never
disagree with it. Callers must check ownership of the diagnosis before reading.
"""

from pathlib import Path
from uuid import UUID

from jsonschema import ValidationError
from sqlalchemy.orm import Session

from app.spec.contracts import load_validator
from app.storage.benchmarks import get_benchmark_runs
from app.storage.code_changes import get_code_changes
from app.storage.findings import get_findings
from app.storage.recommendations import get_recommendations
from app.storage.results import get_diagnosis_result
from app.storage.specs import get_locked_spec
from app.storage.variants import get_variants

EVIDENCE_SCHEMA = "diagnosis-evidence.schema.json"
MIN_GOOD_RUNS = 3  # the same number scoring needs before a variant can be judged (insufficientRuns)


class EvidenceStorageError(ValueError):
    """The saved records needed for the evidence are missing, disagree, or break the contract."""


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def _status(cited: int, best_good_runs: int) -> dict:
    measured = best_good_runs >= MIN_GOOD_RUNS
    if cited and measured:
        return {"level": "sufficient",
                "reason": f"Cites {_plural(cited, 'finding')} and was measured in {_plural(best_good_runs, 'good run')}."}
    if cited:
        return {"level": "limited",
                "reason": f"Cites {_plural(cited, 'finding')}, but no variant with it has {MIN_GOOD_RUNS} good runs."}
    if measured:
        return {"level": "limited",
                "reason": f"Measured in {_plural(best_good_runs, 'good run')}, but cites no findings (the model's judgment)."}
    return {"level": "none", "reason": f"Cites no findings and no variant with it has {MIN_GOOD_RUNS} good runs."}


def _run(run: dict) -> dict:
    return {key: value for key, value in run.items() if key not in ("variantId", "source")}


def get_evidence(session: Session, diagnosis_id: UUID, contracts_dir: Path | None = None) -> dict:
    """The checked evidence for a diagnosis, or EvidenceStorageError if its saved records are not all there."""
    locked = get_locked_spec(session, diagnosis_id, contracts_dir)
    recommendations = get_recommendations(session, diagnosis_id, contracts_dir)
    variants = get_variants(session, diagnosis_id, contracts_dir)
    result = get_diagnosis_result(session, diagnosis_id, contracts_dir)
    if locked is None or recommendations is None or variants is None or result is None:
        raise EvidenceStorageError("The diagnosis is missing its spec, recommendations, variants or result")
    runs = get_benchmark_runs(session, diagnosis_id, contracts_dir)
    findings = get_findings(session, diagnosis_id)
    changes = get_code_changes(session, diagnosis_id)

    summaries = {summary["variantId"]: summary for summary in result["variants"]}
    good_runs = {variant["id"]: sum(1 for run in runs if run["variantId"] == variant["id"] and run["outcome"] == "ok")
                 for variant in variants}
    spec = locked.spec

    variant_evidence = []
    for variant in variants:
        summary = summaries[variant["id"]]
        entry = {
            "id": variant["id"], "recommendationRanks": variant["recommendationRanks"],
            "disposition": summary["disposition"],
            "codeChanges": [{"rank": change["rank"], "rebased": change["rebased"], "files": change["files"]}
                            for change in changes if change["variantId"] == variant["id"]],
            "runs": [_run(run) for run in runs if run["variantId"] == variant["id"]],
        }
        if "notBenchmarkedReason" in summary:
            entry["notBenchmarkedReason"] = summary["notBenchmarkedReason"]
        variant_evidence.append(entry)

    recommendation_evidence = []
    for item in recommendations["recommendations"]:
        rank = item["rank"]
        best = max([good_runs[v["id"]] for v in variants if rank in v["recommendationRanks"]], default=0)
        recommendation_evidence.append({
            "rank": rank, "title": item["title"], "bottleneck": item["bottleneck"],
            "citedFindings": list(item["evidence"]), "evidenceStatus": _status(len(item["evidence"]), best),
        })

    evidence = {
        "measuredWith": {"durationSeconds": spec["workload"]["durationSeconds"],
                         "virtualUsers": spec["workload"]["virtualUsers"], "runs": spec["runs"],
                         "seed": int(spec["seed"]), "source": result["source"]},
        "recorded": {"findings": bool(findings), "codeChanges": bool(changes)},
        "findings": [{"key": f.key, "kind": f.kind, "componentId": f.component_id, "detail": f.detail}
                     for f in findings],
        "recommendations": recommendation_evidence,
        "variants": variant_evidence,
    }
    try:
        load_validator(EVIDENCE_SCHEMA, contracts_dir).validate(evidence)
    except ValidationError as error:
        raise EvidenceStorageError(f"The evidence does not match its contract: {error.message}") from error
    return evidence
