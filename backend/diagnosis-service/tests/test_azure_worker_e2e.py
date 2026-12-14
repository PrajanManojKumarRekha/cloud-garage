"""Whole diagnoses of samples/slow-orders-api measured on the real sandbox worker VM in Azure.

The diagnosis service runs on this machine (real HTTP API, job runner, PostgreSQL) and uses RemoteBackend over
AzureStorageTransport, signed in as you (`az login`). There is no worker here: the sandboxes run on the VM from
infrastructure/terraform-sandbox, so every sandbox call is a message on the real queue, every build folder a blob,
and each harness's report goes harness -> the VM's receiver -> blob -> relay -> this service's own results endpoint.

Two tests:
- scripted model (the same replies as test_real_benchmark_e2e, one real fix): checks the index fix wins.
- real model (Gemini, then OpenAI, as in production): the model reads the sample's files and proposes its own
  changes, so nothing about the winner is asserted; it checks the diagnosis completes, every variant is measured
  or says why not, and prints the comparison. Needs SANDBOX_TEST_REAL_LLM=1 and SANDBOX_TEST_GEMINI_API_KEY
  and/or SANDBOX_TEST_OPENAI_API_KEY (not the DIAGNOSIS_* names, which conftest clears); costs a few model calls.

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
from app.api.dependencies import get_db, get_job_runner, get_project_service, get_repository_service
from app.config import Settings
from app.jobs import InProcessJobRunner
from app.llm.client import LlmClient
from app.llm.fallback import FallbackLlmClient
from app.llm.providers.gemini import GeminiProvider
from app.llm.providers.openai import OpenAIProvider
from app.sandbox.remote.backend import RemoteBackend
from app.sandbox.remote.transport import AzureStorageTransport
from app.sandbox.runner import SandboxBenchmarkRunner
from app.spec import validate_spec
from app.spec.extraction import extract_reply
from app.storage.database import create_session_factory
from test_real_benchmark_e2e import (  # noqa: F401
    BASE, OWNER, PROJECT, TARGET, Model, Source, check_the_index_fix_is_measured, project_service,
    repository_service, wait_for,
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
    app.dependency_overrides[get_repository_service] = repository_service
    service, service_thread = serve(app, port)
    try:
        yield httpx.Client(base_url=f"http://127.0.0.1:{port}", headers={"X-User-Id": OWNER}, timeout=30), sessions
    finally:
        service.should_exit = True
        service_thread.join(timeout=10)
        with engine.begin() as connection:
            ids = "SELECT id FROM diagnoses WHERE project_id = :project"
            for table in ("sandbox_executions", "diagnosis_results", "benchmark_metrics", "benchmark_runs",
                          "variant_code_changes", "variant_recommendations", "variants", "recommendations",
                          "diagnosis_findings", "locked_specs", "diagnosis_jobs"):
                connection.execute(text(f"DELETE FROM {table} WHERE diagnosis_id IN ({ids})"), {"project": PROJECT})
            connection.execute(text("DELETE FROM diagnoses WHERE project_id = :project"), {"project": PROJECT})


class Recording(LlmClient):
    """Keeps every reply, so a rejected spec or recommendation can be shown when the job fails."""

    def __init__(self, inner: LlmClient) -> None:
        self.inner = inner
        self.replies: list[str] = []

    async def complete(self, prompt: str) -> str:
        reply = await self.inner.complete(prompt)
        self.replies.append(reply)
        return reply

    def explain(self) -> str:
        lines = []
        for number, reply in enumerate(self.replies, 1):
            extracted = extract_reply(reply)
            problems = getattr(extracted, "problems", None)
            if problems is None and getattr(extracted, "spec", None) is not None:
                problems = validate_spec(extracted.spec)
            found = "; ".join(f"{p.path}: {p.message}" for p in problems or []) or "no spec problems"
            lines.append(f"reply {number} (checked as a spec: {found}):\n{reply[:1500]}")
        return "\n\n".join(lines)


@pytest.fixture
def azure_server(database, monkeypatch):  # noqa: F811
    with service_on_azure(database, monkeypatch, Model()) as server:
        yield server


@pytest.fixture
def azure_server_real_model(database, monkeypatch):  # noqa: F811
    if os.environ.get("SANDBOX_TEST_REAL_LLM") != "1":
        pytest.skip("Set SANDBOX_TEST_REAL_LLM=1 (and the DIAGNOSIS_*_API_KEY variables) to call the real model")
    # conftest clears every DIAGNOSIS_* variable and swaps the factory's providers for stand-ins, so the real keys
    # come from SANDBOX_TEST_* names it leaves alone, and the providers are built here, not through the factory.
    gemini, openai = os.environ.get("SANDBOX_TEST_GEMINI_API_KEY"), os.environ.get("SANDBOX_TEST_OPENAI_API_KEY")
    settings = Settings(**TEST_SETTINGS, gemini_api_key="unused", openai_api_key="unused")  # model names, timeouts
    providers = []
    if gemini:
        providers.append(GeminiProvider(api_key=gemini, model=settings.gemini_model))
    if openai:
        providers.append(OpenAIProvider(api_key=openai, model=settings.openai_model,
                                        request_timeout=settings.llm_timeout_per_provider))
    if not providers:
        pytest.skip("Set SANDBOX_TEST_GEMINI_API_KEY and/or SANDBOX_TEST_OPENAI_API_KEY")
    if len(providers) == 2:  # production's order: Gemini, then OpenAI
        model = FallbackLlmClient(primary=providers[0], secondary=providers[1],
                                  timeout_per_provider=settings.llm_timeout_per_provider,
                                  timeout_overall=settings.llm_timeout_overall)
    else:  # one provider alone: a bad key for the other would stop the fallback client, not fall back
        model = providers[0]
    recording = Recording(model)
    with service_on_azure(database, monkeypatch, recording) as (client, sessions):
        yield client, sessions, recording


def test_the_index_fix_is_measured_on_the_azure_worker(azure_server):
    check_the_index_fix_is_measured(*azure_server)


def _metric(summary: dict, name: str) -> str:
    metric = (summary.get("metrics") or {}).get(name)
    return f"{metric['median']:.1f}" if metric else "-"


def test_the_real_model_s_changes_are_measured_on_the_azure_worker(azure_server_real_model):
    client, sessions, recording = azure_server_real_model
    created = client.post(BASE, json={"request_payload": {"goal": "Make customer order lookups fast",
                                                        "sandbox": TARGET}})
    assert created.status_code == 201, created.text
    diagnosis_id = created.json()["id"]
    drafted = wait_for(client, diagnosis_id,
                       lambda d: d["draft_spec_payload"] is not None or d["status"] == "FAILED", 300)
    assert drafted["status"] != "FAILED", f"{drafted['job']}\n\nthe model's replies:\n{recording.explain()}"
    assert client.post(f"{BASE}/{diagnosis_id}/confirm-spec").status_code == 200
    finished = wait_for(client, diagnosis_id, lambda d: d["status"] in ("COMPLETED", "FAILED"), 1800)
    assert finished["status"] == "COMPLETED", f"{finished['job']}\n\nthe model's replies:\n{recording.explain()}"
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
