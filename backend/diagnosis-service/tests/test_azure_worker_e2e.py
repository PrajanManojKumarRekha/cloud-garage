"""Whole diagnoses of samples/slow-orders-api measured on the real sandbox worker VM in Azure.

The diagnosis service runs on this machine (real HTTP API, job runner, PostgreSQL) and uses RemoteBackend over
AzureStorageTransport, signed in as you (`az login`). There is no worker here: the sandboxes run on the VM from
infrastructure/terraform-sandbox, so every sandbox call is a message on the real queue, every build folder a blob,
and each harness's report goes harness -> the VM's receiver -> blob -> relay -> this service's own results endpoint.

Two tests:
- scripted model (the same replies as test_real_benchmark_e2e, one real fix): checks the index fix wins.
- real model (Gemini, then OpenAI, as in production): the model reads the sample's files and proposes its own
  changes, so nothing about the winner is asserted; it checks the diagnosis completes, every variant is measured
  or says why not, and prints the comparison. Needs SANDBOX_TEST_REAL_LLM=1, DIAGNOSIS_GEMINI_API_KEY and
  DIAGNOSIS_OPENAI_API_KEY, and costs a few model calls.

azure + storage markers: needs SANDBOX_TEST_AZURE_ACCOUNT_URL (the sandbox storage account, e.g.
https://garagesandboxjawa.blob.core.windows.net), DIAGNOSIS_TEST_DATABASE_URL, `az login` as a caller with the
Queue and Blob Data Contributor roles on that account, and the VM running with its worker healthy
(az vm start -g garage-dev-rg -n garage-sandbox-worker). Each takes several minutes.
Nothing is deleted from the account afterwards: the lifecycle rule removes blobs after a day and each reply queue
is removed when its command finishes.
"""

import os
import socket
from contextlib import contextmanager
from uuid import UUID

import httpx
import pytest
from sqlalchemy import text

from app.api import dependencies
from app.api.dependencies import get_db, get_job_runner, get_project_service
from app.config import Settings
from app.jobs import InProcessJobRunner
from app.llm.factory import create_llm_client
from app.sandbox.remote.backend import RemoteBackend
from app.sandbox.remote.transport import AzureStorageTransport
from app.sandbox.runner import SandboxBenchmarkRunner
from app.storage.database import create_session_factory
from test_real_benchmark_e2e import (  # noqa: F401
    BASE, OWNER, PROJECT, TARGET, Model, Source, check_the_index_fix_is_measured, project_service, wait_for,
)
from test_remote_benchmark_e2e import REAL_CONNECT, REAL_CONNECT_EX, free_port, serve
from test_storage import database  # noqa: F401  (module-scoped PostgreSQL fixture)

pytestmark = [pytest.mark.azure, pytest.mark.storage]
TEST_SETTINGS = {"app_name": "azure-worker-e2e", "environment": "dev-local"}


@contextmanager
def service_on_azure(database, monkeypatch, model):  # noqa: F811
    account_url = os.environ.get("SANDBOX_TEST_AZURE_ACCOUNT_URL")
    if not account_url:
        pytest.skip("Set SANDBOX_TEST_AZURE_ACCOUNT_URL to the sandbox storage account URL")
    monkeypatch.setattr(socket.socket, "connect", REAL_CONNECT)
    monkeypatch.setattr(socket.socket, "connect_ex", REAL_CONNECT_EX)
    engine, _ = database
    sessions = create_session_factory(engine)
    monkeypatch.setattr(dependencies, "_session_factory", sessions)
    port = free_port()

    from app.main import create_app
    app = create_app(Settings(**TEST_SETTINGS, gemini_api_key="test-only-gemini", openai_api_key="test-only-openai"))
    remote = RemoteBackend(AzureStorageTransport.from_account_url(account_url))
    # The results URL is this service: the backend hands each report from storage to its own endpoint.
    sandbox = SandboxBenchmarkRunner(remote, Source(), sessions, f"http://127.0.0.1:{port}", poll_seconds=2)
    jobs = InProcessJobRunner(sessions, model, None, sandbox_runner=sandbox)

    async def real_db():
        session = sessions()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = real_db
    app.dependency_overrides[get_job_runner] = lambda: jobs
    app.dependency_overrides[get_project_service] = project_service
    service, service_thread = serve(app, port)
    try:
        yield httpx.Client(base_url=f"http://127.0.0.1:{port}", headers={"X-User-Id": OWNER}, timeout=30), sessions
    finally:
        service.should_exit = True
        service_thread.join(timeout=10)
        with engine.begin() as connection:
            ids = "SELECT id FROM diagnoses WHERE project_id = :project"
            for table in ("sandbox_executions", "diagnosis_results", "benchmark_metrics", "benchmark_runs",
                          "variant_recommendations", "variants", "recommendations", "locked_specs",
                          "diagnosis_jobs"):
                connection.execute(text(f"DELETE FROM {table} WHERE diagnosis_id IN ({ids})"), {"project": PROJECT})
            connection.execute(text("DELETE FROM diagnoses WHERE project_id = :project"), {"project": PROJECT})


@pytest.fixture
def azure_server(database, monkeypatch):  # noqa: F811
    with service_on_azure(database, monkeypatch, Model()) as server:
        yield server


@pytest.fixture
def azure_server_real_model(database, monkeypatch):  # noqa: F811
    if os.environ.get("SANDBOX_TEST_REAL_LLM") != "1":
        pytest.skip("Set SANDBOX_TEST_REAL_LLM=1 (and the DIAGNOSIS_*_API_KEY variables) to call the real model")
    model = create_llm_client(Settings(**TEST_SETTINGS))  # the API keys come from DIAGNOSIS_* variables
    with service_on_azure(database, monkeypatch, model) as server:
        yield server


def test_the_index_fix_is_measured_on_the_azure_worker(azure_server):
    check_the_index_fix_is_measured(*azure_server)


def _metric(summary: dict, name: str) -> str:
    metric = (summary.get("metrics") or {}).get(name)
    return f"{metric['median']:.1f}" if metric else "-"


def test_the_real_model_s_changes_are_measured_on_the_azure_worker(azure_server_real_model):
    client, sessions = azure_server_real_model
    created = client.post(BASE, json={"request_payload": {"goal": "Make customer order lookups fast",
                                                        "sandbox": TARGET}})
    assert created.status_code == 201, created.text
    diagnosis_id = created.json()["id"]
    wait_for(client, diagnosis_id, lambda d: d["draft_spec_payload"] is not None, 300)
    assert client.post(f"{BASE}/{diagnosis_id}/confirm-spec").status_code == 200
    finished = wait_for(client, diagnosis_id, lambda d: d["status"] in ("COMPLETED", "FAILED"), 1800)
    assert finished["status"] == "COMPLETED", finished["job"]
    result = client.get(f"{BASE}/{diagnosis_id}/result").json()

    with sessions() as session:
        recommendations = session.execute(text(
            "SELECT rank, payload->>'title' FROM recommendations WHERE diagnosis_id = :d ORDER BY rank"),
            {"d": UUID(diagnosis_id)}).all()
        plan = dict(session.execute(text(
            "SELECT v.variant_id, array_agg(l.rank ORDER BY l.rank) FROM variants v LEFT JOIN variant_recommendations"
            " l ON l.diagnosis_id = v.diagnosis_id AND l.variant_id = v.variant_id WHERE v.diagnosis_id = :d"
            " GROUP BY v.variant_id"), {"d": UUID(diagnosis_id)}).all())
    print("\nthe model's recommendations:")
    for rank, title in recommendations:
        print(f"  #{rank} {title}")
    print("variant      ranks        outcome           p95 ms   req/s    errors  score")
    for summary in result["variants"]:
        ranks = [rank for rank in plan.get(summary["variantId"]) or [] if rank is not None]
        outcome = summary["disposition"] + (f" ({summary['notBenchmarkedReason']})"
                                            if summary.get("notBenchmarkedReason") else "")
        print(f"  {summary['variantId']:<10} {str(ranks):<12} {outcome:<17} {_metric(summary, 'latencyP95'):>7}"
              f" {_metric(summary, 'throughput'):>7} {_metric(summary, 'errorRate'):>8}  {summary.get('score', '-')}")
    print(f"decision: {result['decision']}\nexplanation: {result['explanation']}")

    assert result["source"] == "sandbox"
    variants = {summary["variantId"]: summary for summary in result["variants"]}
    assert variants["baseline"]["disposition"] == "scored", variants["baseline"]
    # A real model may propose a change that does not apply or build; that must be reported, never lost.
    for summary in variants.values():
        assert summary["disposition"] == "scored" or summary.get("notBenchmarkedReason"), summary
