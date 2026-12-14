"""The whole diagnosis flow through the HTTP API, on real storage and the real job runner.

create -> draft spec -> confirm (with the repository's code) -> recommendations backed by evidence -> a
"not measured" result. Only the model and Project Service are fakes. PostgreSQL only (storage marker).
"""

import json
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api import dependencies
from app.api.dependencies import get_db, get_job_runner, get_project_service, get_repository_service
from app.api.repository_file_gatherer import FileContents, FileListing, ListedFile
from app.config import Settings
from app.jobs import InProcessJobRunner
from app.llm.client import LlmClient
from app.storage.database import create_session_factory
from app.storage.models import (
    BenchmarkMetricRecord, BenchmarkRunRecord, Diagnosis, DiagnosisFindingRecord, DiagnosisJob,
    DiagnosisResultRecord, LockedSpecRecord, RecommendationRecord, VariantCodeChangeRecord,
    VariantRecommendationRecord, VariantRecord,
)
from app.spec.contracts import load_validator
from app.storage.recommendations import get_recommendations
from test_storage import database  # noqa: F401  (module-scoped PostgreSQL fixture)

pytestmark = pytest.mark.storage

OWNER = str(uuid4())
PROJECT = str(uuid4())
API = "11111111-1111-4111-8111-111111111111"
DB = "22222222-2222-4222-8222-222222222222"
REPO = "33333333-3333-4333-8333-333333333333"
FINDING = "public.orders(customer_id)"
CODE_PATH = "services/checkout/totals.py"
CODE_FINDING = f"{CODE_PATH}:4"
CODE = """\
def totals(session, orders):
    result = []
    for order in orders:
        rows = session.execute(select(Item).where(Item.order_id == order.id))
        result.append(sum(row.price for row in rows))
    return result
"""

# A Project Service GET /projects/{id}/context answer, in its own field names.
PROJECT_CONTEXT = {
    "project": {"id": PROJECT, "name": "Shop", "description": "Flask shop on Postgres.",
                "architectureType": "microservices"},
    "repositories": [{"id": REPO, "name": "shop", "provider": "github"}],
    "components": [
        {"id": API, "name": "checkout-api", "componentType": "SERVICE", "technology": "Flask",
         "repositoryId": REPO, "sourcePath": "services/checkout"},
        {"id": DB, "name": "orders-db", "componentType": "DATABASE", "technology": "PostgreSQL"},
    ],
    "relationships": [{"id": str(uuid4()), "sourceComponentId": API, "targetComponentId": DB,
                       "relationshipType": "READS_FROM"}],
    "environments": [],
    "integrations": [],
    "databaseMetadata": [{
        "id": str(uuid4()), "databaseComponentId": DB, "tableName": "orders", "schemaName": "public",
        "description": "One row per order.",
        "columns": [{"name": "id", "dataType": "bigint", "nullable": False, "primaryKey": True},
                    {"name": "customer_id", "dataType": "bigint", "nullable": False, "primaryKey": False}],
        "indexes": [],
        "foreignKeys": [{"name": "orders_customer_fk", "columns": ["customer_id"], "referencedSchema": "public",
                         "referencedTable": "customers", "referencedColumns": ["id"]}],
    }],
}
SPEC = {
    "schemaVersion": "1.0", "name": "Checkout latency", "metrics": ["latencyP95", "throughput", "errorRate"],
    "primaryMetric": {"metric": "latencyP95", "direction": "min"}, "weights": {"latencyP95": 3, "throughput": 1},
    "constraints": [{"metric": "errorRate", "operator": "lt", "threshold": 0.01}],
    "correctnessGate": [{"type": "testsPass"}, {"type": "maxErrorRate", "value": 0.01}],
    "workload": {"durationSeconds": 30, "virtualUsers": 20}, "runs": 3, "seed": 0, "unscored": [],
}


def recommendations(first_evidence: list[str], second_evidence: tuple[str, ...] = ()) -> str:
    strategies = ["indexing", "batching", "pooling", "caching", "other"]
    return json.dumps({"recommendations": [{
        "rank": rank, "title": f"Fix {rank}",
        "bottleneck": {"type": "database", "componentId": DB if rank % 2 else API},
        "rationale": "Lookups by customer scan the orders table.", "proposedChange": "Index orders.customer_id.",
        "strategy": strategies[rank - 1],
        "expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": 10 * rank},
        "synergiesWith": [], "conflictsWith": [], "evidence": {1: first_evidence, 2: list(second_evidence)}.get(rank, []),
    } for rank in range(1, 6)]})


class ScriptedModel(LlmClient):
    """Replies in order, repeating the last, and keeps every prompt it was sent."""

    def __init__(self, *replies: str):
        self.replies = list(replies)
        self.prompts: list[str] = []

    async def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]


async def no_wait(seconds: float) -> None:
    return None


@pytest.fixture
def sessions(database):  # noqa: F811
    engine, _ = database
    factory = create_session_factory(engine)
    yield factory
    with Session(engine) as session, session.begin():
        mine = session.query(Diagnosis.id).filter(Diagnosis.project_id == UUID(PROJECT)).subquery()
        for model in (DiagnosisFindingRecord, DiagnosisResultRecord, BenchmarkMetricRecord, BenchmarkRunRecord,
                      VariantCodeChangeRecord, VariantRecommendationRecord, VariantRecord, RecommendationRecord, LockedSpecRecord, DiagnosisJob):
            session.execute(model.__table__.delete().where(model.diagnosis_id.in_(mine.select())))
        session.execute(Diagnosis.__table__.delete().where(Diagnosis.project_id == UUID(PROJECT)))


def client_for(sessions, model: ScriptedModel, monkeypatch) -> TestClient:
    from app.main import create_app
    app = create_app(Settings(app_name="diagnosis-e2e", environment="dev-local",
                              gemini_api_key="test-only-gemini", openai_api_key="test-only-openai"))
    runner = InProcessJobRunner(sessions, model, None, sleep=no_wait)
    project_service = MagicMock()
    project_service.get_project = AsyncMock(return_value={"id": PROJECT})
    project_service.get_project_context = AsyncMock(return_value=PROJECT_CONTEXT)
    repository_service = MagicMock()
    repository_service.list_files = AsyncMock(return_value=FileListing([ListedFile(CODE_PATH, len(CODE))]))
    repository_service.read_files = AsyncMock(return_value=FileContents({CODE_PATH: CODE}, {}))
    # Removing the stored code after a run uses the shared session factory, not the request's session.
    monkeypatch.setattr(dependencies, "_session_factory", sessions)

    async def real_db():
        session = sessions()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = real_db
    app.dependency_overrides[get_job_runner] = lambda: runner
    app.dependency_overrides[get_project_service] = lambda: project_service
    app.dependency_overrides[get_repository_service] = lambda: repository_service
    # Background jobs run inside each request, so every call below sees the job already settled.
    return TestClient(app, headers={"X-User-Id": OWNER})


BASE = f"/api/v1/projects/{PROJECT}/diagnoses"


def test_a_diagnosis_runs_from_goal_to_a_not_measured_result_backed_by_evidence(sessions, monkeypatch):
    model = ScriptedModel(json.dumps(SPEC), recommendations([FINDING], (CODE_FINDING,)))
    client = client_for(sessions, model, monkeypatch)

    created = client.post(BASE, json={"request_payload": {"goal": "Make checkout faster"}})
    assert created.status_code == 201
    diagnosis_id = created.json()["id"]

    drafted = client.get(f"{BASE}/{diagnosis_id}").json()
    assert (drafted["status"], drafted["draft_spec_payload"], drafted["job"]["status"]) == (
        "SPEC_DRAFT", SPEC, "COMPLETED")
    assert client.get(f"{BASE}/{diagnosis_id}/result").status_code == 409
    assert client.get(f"{BASE}/{diagnosis_id}/evidence").status_code == 409

    confirmed = client.post(f"{BASE}/{diagnosis_id}/confirm-spec")
    assert (confirmed.status_code, confirmed.json()["status"]) == (200, "SPEC_LOCKED")
    assert "analysis_context" not in confirmed.json()

    finished = client.get(f"{BASE}/{diagnosis_id}").json()
    assert (finished["status"], finished["job"]["status"]) == ("COMPLETED", "COMPLETED")
    assert finished["completed_at"] is not None

    result = client.get(f"{BASE}/{diagnosis_id}/result")
    assert result.status_code == 200
    assert (result.json()["source"], result.json()["decision"]) == (
        "none", {"result": "notMeasured", "variantIds": []})
    assert {v["disposition"] for v in result.json()["variants"]} == {"notMeasured"}

    # The project context and the repository's code reached the model, and the findings it cited were kept.
    prompt = model.prompts[1]
    assert f"{FINDING} | unindexedForeignKey | orders-db ({DB})" in prompt
    assert f"{CODE_FINDING} | queryInLoop | checkout-api ({API})" in prompt
    assert "table public.orders" in prompt and "session.execute(select(Item)" in prompt
    with sessions() as session:
        saved = get_recommendations(session, UUID(diagnosis_id))["recommendations"]
        stored = session.get(Diagnosis, UUID(diagnosis_id)).analysis_context
    assert (saved[0]["evidence"], saved[1]["evidence"]) == ([FINDING], [CODE_FINDING])
    assert stored["files"] == []  # the raw code is removed once the run is over

    # The evidence endpoint still explains the cited findings after the code is gone, and agrees with the result.
    evidence = client.get(f"{BASE}/{diagnosis_id}/evidence")
    assert evidence.status_code == 200
    body = evidence.json()
    load_validator("diagnosis-evidence.schema.json").validate(body)
    assert {f["key"]: f["kind"] for f in body["findings"]} == {FINDING: "unindexedForeignKey",
                                                               CODE_FINDING: "queryInLoop"}
    assert all(f["detail"] for f in body["findings"])
    assert body["recorded"] == {"findings": True, "codeChanges": False}
    assert body["measuredWith"]["source"] == "none"
    assert [(r["rank"], r["citedFindings"]) for r in body["recommendations"][:3]] == [
        (1, [FINDING]), (2, [CODE_FINDING]), (3, [])]
    assert [r["evidenceStatus"]["level"] for r in body["recommendations"]] == ["limited", "limited", "none", "none", "none"]
    assert {v["id"]: (v["disposition"], v["runs"]) for v in body["variants"]} == {
        v["variantId"]: (v["disposition"], []) for v in result.json()["variants"]}
    assert client.get(f"/api/v1/projects/{uuid4()}/diagnoses/{diagnosis_id}/evidence").status_code == 404

    history = client.get(BASE).json()["content"]
    assert [(row["id"], row["status"], row["finding_count"], row["top_bottleneck_type"]) for row in history] == [
        (diagnosis_id, "COMPLETED", 5, "database")]


def test_a_recommendation_citing_something_the_checks_did_not_find_fails_the_diagnosis(sessions, monkeypatch):
    model = ScriptedModel(json.dumps(SPEC), recommendations(["public.orders(id)"]))
    client = client_for(sessions, model, monkeypatch)
    diagnosis_id = client.post(BASE, json={"request_payload": {"goal": "Make checkout faster"}}).json()["id"]

    client.post(f"{BASE}/{diagnosis_id}/confirm-spec")

    failed = client.get(f"{BASE}/{diagnosis_id}").json()
    assert (failed["status"], failed["job"]["status"], failed["job"]["error_code"]) == (
        "FAILED", "FAILED", "recommendations_failed")
    assert len(model.prompts) == 4  # the draft, then the recommendations and two retries with the problems
    assert "'public.orders(id)' is not a finding for this project" in model.prompts[3]
    assert client.get(f"{BASE}/{diagnosis_id}/result").status_code == 409
