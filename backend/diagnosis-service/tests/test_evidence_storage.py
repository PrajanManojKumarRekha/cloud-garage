"""The evidence read back from a real run: what was saved, linked to the right diagnosis. PostgreSQL only."""

import json
from uuid import uuid4

import pytest
from sqlalchemy import delete

from app.jobs.runner import InProcessJobRunner
from app.spec.contracts import load_validator
from app.storage.benchmarks import get_benchmark_runs
from app.storage.code_changes import get_code_changes
from app.storage.evidence import EvidenceStorageError, MIN_GOOD_RUNS, get_evidence
from app.storage.findings import get_findings
from app.storage.models import Diagnosis, DiagnosisFindingRecord, VariantCodeChangeRecord
from app.storage.results import get_diagnosis_result
from app.storage.specs import get_locked_spec
from test_jobs_runner import API, CONTEXT, DB, SPEC_REPLY, Clock, ScriptedClient, confirm, enqueue, factory, recommendations_reply  # noqa: F401
from test_jobs_sandbox import PATCHES, TARGET, Runner
from test_storage import database  # noqa: F401  (module-scoped PostgreSQL fixture)

pytestmark = pytest.mark.storage

LOOP_FILE = "def checkout(): ...\n\n\ndef report(cursor, ids):\n    for item in ids:\n        cursor.execute('select 1')\n"
LOOP_KEY = "app/checkout.py:6"
WITH_FINDING = {**CONTEXT, "files": [{"path": "app/checkout.py", "content": LOOP_FILE}]}
# The same table name in two database components, neither table with a primary key: two findings, one key.
SECOND_DB = "33333333-3333-4333-8333-333333333333"
ORDERS = {"tableName": "orders", "schemaName": "public", "indexes": [], "foreignKeys": [],
          "columns": [{"name": "id", "dataType": "bigint", "nullable": False, "primaryKey": False}]}
TWO_ORDERS = {**CONTEXT, "project": {**CONTEXT["project"], "databaseMetadata": [
    {**ORDERS, "databaseComponentId": DB}, {**ORDERS, "databaseComponentId": SECOND_DB}],
    "components": [*CONTEXT["project"]["components"], {"id": SECOND_DB, "name": "reports-db"}]}}


def citing(key: str) -> str:
    """The usual five recommendations, the first of which cites `key`."""
    raw = json.loads(recommendations_reply())
    raw["recommendations"][0]["evidence"] = [key]
    return json.dumps(raw)


async def diagnose(factory, context=CONTEXT, reply=None):  # noqa: F811
    """Run a whole diagnosis with a sandbox target and a fake sandbox runner; returns its id."""
    sessions, created = factory
    with sessions.begin() as session:
        row = Diagnosis(project_id=uuid4(), owner_id=uuid4(), analysis_context=context,
                        request_payload={"goal": "make checkout faster", "sandbox": TARGET})
        session.add(row)
        session.flush()
        created.append(row.id)
        diagnosis_id = row.id
    clock = Clock()
    jobs = InProcessJobRunner(sessions, ScriptedClient(SPEC_REPLY, reply or recommendations_reply(), *PATCHES), None,
                              clock=clock, sleep=clock.sleep, sandbox_runner=Runner())
    await jobs.run_until_settled(enqueue(factory, jobs, diagnosis_id).job_id)
    state = await jobs.run_job(confirm(factory, jobs, diagnosis_id).job_id)
    assert state.status == "COMPLETED"
    return diagnosis_id


def evidence_of(factory, diagnosis_id):  # noqa: F811
    with factory[0]() as session:
        return get_evidence(session, diagnosis_id)


@pytest.mark.asyncio
async def test_the_evidence_is_exactly_what_was_saved(factory):  # noqa: F811
    diagnosis_id = await diagnose(factory, WITH_FINDING, citing(LOOP_KEY))

    evidence = evidence_of(factory, diagnosis_id)

    with factory[0]() as session:
        runs = get_benchmark_runs(session, diagnosis_id)
        changes = get_code_changes(session, diagnosis_id)
        result = get_diagnosis_result(session, diagnosis_id)
        spec = get_locked_spec(session, diagnosis_id).spec
        findings = get_findings(session, diagnosis_id)
    load_validator("diagnosis-evidence.schema.json").validate(evidence)
    assert evidence["measuredWith"] == {"durationSeconds": spec["workload"]["durationSeconds"],
                                        "virtualUsers": spec["workload"]["virtualUsers"], "runs": spec["runs"],
                                        "seed": spec["seed"], "source": "sandbox"}
    assert evidence["recorded"] == {"findings": True, "codeChanges": True}
    assert [(f["key"], f["kind"], f["detail"]) for f in evidence["findings"]] == [
        (f.key, f.kind, f.detail) for f in findings] == [(LOOP_KEY, "queryInLoop", findings[0].detail)]
    # Every run, with its number, seed, outcome and numbers, as saved.
    shown = [(v["id"], r["runNumber"], r["seed"], r["outcome"], r.get("metrics"), r.get("correctness"))
             for v in evidence["variants"] for r in v["runs"]]
    saved = [(r["variantId"], r["runNumber"], r["seed"], r["outcome"], r.get("metrics"), r.get("correctness"))
             for r in runs]
    assert shown == saved and len(saved) == 9
    # Code changes and the result's dispositions and reasons.
    assert [(v["id"], c["rank"], c["rebased"], c["files"]) for v in evidence["variants"] for c in v["codeChanges"]] == [
        (c["variantId"], c["rank"], c["rebased"], c["files"]) for c in changes]
    by_variant = {v["variantId"]: v for v in result["variants"]}
    for variant in evidence["variants"]:
        summary = by_variant[variant["id"]]
        assert variant["disposition"] == summary["disposition"]
        assert variant.get("notBenchmarkedReason") == summary.get("notBenchmarkedReason")
    assert {v["id"]: v.get("notBenchmarkedReason") for v in evidence["variants"]}["sandboxB"] == "buildFailed"
    assert {v["id"]: v["runs"] for v in evidence["variants"]}["sandboxB"] == []


@pytest.mark.asyncio
async def test_each_recommendation_says_how_much_stands_behind_it(factory):  # noqa: F811
    diagnosis_id = await diagnose(factory, WITH_FINDING, citing(LOOP_KEY))

    evidence = evidence_of(factory, diagnosis_id)

    good = {v["id"]: sum(1 for r in v["runs"] if r["outcome"] == "ok") for v in evidence["variants"]}
    for item in evidence["recommendations"]:
        measured = any(good[v["id"]] >= MIN_GOOD_RUNS for v in evidence["variants"]
                       if item["rank"] in v["recommendationRanks"])
        expected = "sufficient" if item["citedFindings"] and measured else (
            "limited" if item["citedFindings"] or measured else "none")
        assert item["evidenceStatus"]["level"] == expected
    first = evidence["recommendations"][0]
    assert first["citedFindings"] == [LOOP_KEY]
    assert [item["rank"] for item in evidence["recommendations"]] == [1, 2, 3, 4, 5]
    assert all(item["bottleneck"]["type"] == "database" for item in evidence["recommendations"])


@pytest.mark.asyncio
async def test_a_diagnosis_saved_before_findings_were_recorded_reads_as_not_recorded(factory):  # noqa: F811
    diagnosis_id = await diagnose(factory, WITH_FINDING, citing(LOOP_KEY))
    with factory[0].begin() as session:  # what a diagnosis from before the findings and changes were saved has
        session.execute(delete(DiagnosisFindingRecord).where(DiagnosisFindingRecord.diagnosis_id == diagnosis_id))
        session.execute(delete(VariantCodeChangeRecord).where(VariantCodeChangeRecord.diagnosis_id == diagnosis_id))

    evidence = evidence_of(factory, diagnosis_id)

    load_validator("diagnosis-evidence.schema.json").validate(evidence)
    assert evidence["recorded"] == {"findings": False, "codeChanges": False}
    assert evidence["findings"] == [] and all(v["codeChanges"] == [] for v in evidence["variants"])
    assert evidence["recommendations"][0]["citedFindings"] == [LOOP_KEY]  # still cited, details not recorded
    assert sum(len(v["runs"]) for v in evidence["variants"]) == 9  # the runs are still all there


@pytest.mark.asyncio
async def test_a_diagnosis_with_nothing_found_has_no_findings(factory):  # noqa: F811
    diagnosis_id = await diagnose(factory)

    evidence = evidence_of(factory, diagnosis_id)

    assert evidence["findings"] == [] and evidence["recorded"]["findings"] is False
    assert all(item["citedFindings"] == [] for item in evidence["recommendations"])


@pytest.mark.asyncio
async def test_two_tables_with_the_same_name_in_different_components_both_stay_linked_to_their_component(factory):  # noqa: F811
    """The whole run, not just the save: the recommendation cites the shared key for the first component's bottleneck."""
    diagnosis_id = await diagnose(factory, TWO_ORDERS, citing("public.orders"))

    evidence = evidence_of(factory, diagnosis_id)

    load_validator("diagnosis-evidence.schema.json").validate(evidence)
    assert evidence["recorded"]["findings"] is True
    assert [(f["key"], f["kind"], f["componentId"]) for f in evidence["findings"]] == [
        ("public.orders", "missingPrimaryKey", DB), ("public.orders", "missingPrimaryKey", SECOND_DB)]
    assert evidence["recommendations"][0]["citedFindings"] == ["public.orders"]
    assert evidence["recommendations"][0]["bottleneck"]["componentId"] == DB


@pytest.mark.asyncio
async def test_one_diagnosis_never_shows_another_ones_evidence(factory):  # noqa: F811
    with_finding = await diagnose(factory, WITH_FINDING, citing(LOOP_KEY))
    without = await diagnose(factory)

    first, second = evidence_of(factory, with_finding), evidence_of(factory, without)

    assert [f["key"] for f in first["findings"]] == [LOOP_KEY] and second["findings"] == []
    assert first["recommendations"][0]["citedFindings"] == [LOOP_KEY]
    assert second["recommendations"][0]["citedFindings"] == []
    assert not {(v["id"], r["runNumber"]) for v in first["variants"] for r in v["runs"]} - {
        (v["id"], r["runNumber"]) for v in second["variants"] for r in v["runs"]}  # same shape, separate rows
    with factory[0]() as session:
        assert len(get_benchmark_runs(session, with_finding)) == len(get_benchmark_runs(session, without)) == 9


def test_a_diagnosis_without_a_result_has_no_evidence(factory):  # noqa: F811
    sessions, created = factory
    with sessions.begin() as session:
        row = Diagnosis(project_id=uuid4(), owner_id=uuid4(), request_payload={"goal": "faster"})
        session.add(row)
        session.flush()
        created.append(row.id)
        diagnosis_id = row.id

    with sessions() as session, pytest.raises(EvidenceStorageError):
        get_evidence(session, diagnosis_id)
