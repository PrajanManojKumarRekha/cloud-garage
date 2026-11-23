"""A whole diagnosis measured for real: samples/slow-orders-api in Docker sandboxes, through the HTTP API.

The service runs on a real HTTP server (uvicorn), so the harnesses in Docker report through the real internal
endpoint. Everything is real (API, job runner, PostgreSQL, code changes, Docker builds, internal networks, k6,
scoring) except the model, whose replies are scripted (including one real fix: an index on orders.customer_id),
and Project Service, which answers with this sample's context and files.

docker + storage markers: needs SANDBOX_TEST_DOCKER=1, DIAGNOSIS_TEST_DATABASE_URL and the harness image
(docker build -f harness/Dockerfile -t garage/sandbox-harness:dev .). Takes about four minutes.
"""

import io
import json
import os
import socket
import tarfile
import threading
import time
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import httpx
import pytest
import uvicorn
from sqlalchemy import text

from app.api import dependencies
from app.api.dependencies import get_db, get_job_runner, get_project_service, get_repository_service
from app.api.repository_file_gatherer import FileContents, FileListing, ListedFile
from app.config import Settings
from app.jobs import InProcessJobRunner
from app.llm.client import LlmClient
from app.sandbox.archive import ArchiveSnapshot
from app.sandbox.docker_backend import AUTO, DockerBackend
from app.sandbox.runner import SandboxBenchmarkRunner
from app.spec.contracts import load_validator
from app.storage.benchmarks import get_benchmark_runs
from app.storage.database import create_session_factory
from test_storage import database  # noqa: F401  (module-scoped PostgreSQL fixture)

pytestmark = [pytest.mark.docker, pytest.mark.storage]

SAMPLE = Path(__file__).resolve().parents[3] / "samples" / "slow-orders-api"
HARNESS = "garage/sandbox-harness:dev"
REAL_CONNECT, REAL_CONNECT_EX = socket.socket.connect, socket.socket.connect_ex
OWNER, PROJECT, REPO = str(uuid4()), str(uuid4()), "33333333-3333-4333-8333-333333333333"
BASE = f"/api/v1/projects/{PROJECT}/diagnoses"
API, DB = "11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"
TARGET = {**json.loads((SAMPLE / "garage-target.json").read_text()), "repositoryId": REPO}
CONTEXT = {
    "project": {"id": PROJECT, "name": "Shop", "description": "Orders API on SQLite.", "architectureType": None},
    "repositories": [{"id": REPO, "name": "slow-orders-api", "provider": "github"}],
    "components": [{"id": API, "name": "orders-api", "componentType": "SERVICE", "repositoryId": REPO,
                    "sourcePath": "shop"},
                   {"id": DB, "name": "shop-db", "componentType": "DATABASE", "repositoryId": REPO,
                    "sourcePath": "shop"}],
    "relationships": [], "environments": [], "integrations": [],
    # What the Project Service would send for samples/slow-orders-api/shop/schema.sql: orders.customer_id references
    # customers and nothing indexes it, which is the one finding the service detects (and the recommendation cites).
    "databaseMetadata": [
        {"id": str(uuid4()), "databaseComponentId": DB, "tableName": "customers", "description": "One row per customer.",
         "columns": [{"name": "id", "dataType": "INTEGER", "nullable": False, "primaryKey": True},
                     {"name": "name", "dataType": "TEXT", "nullable": False, "primaryKey": False}],
         "indexes": [], "foreignKeys": []},
        {"id": str(uuid4()), "databaseComponentId": DB, "tableName": "orders", "description": "One row per order.",
         "columns": [{"name": "id", "dataType": "INTEGER", "nullable": False, "primaryKey": True},
                     {"name": "customer_id", "dataType": "INTEGER", "nullable": False, "primaryKey": False},
                     {"name": "total", "dataType": "REAL", "nullable": False, "primaryKey": False}],
         "indexes": [],
         "foreignKeys": [{"name": "orders_customer_fk", "columns": ["customer_id"], "referencedTable": "customers",
                          "referencedColumns": ["id"]}]},
    ],
}
FINDING_KEY = "orders(customer_id)"  # no schema name, so the key is table(columns); a wrong key fails the job loudly
SPEC = {"schemaVersion": "1.0", "name": "Orders lookup latency", "metrics": ["latencyP95", "throughput", "errorRate"],
        "primaryMetric": {"metric": "latencyP95", "direction": "min"}, "weights": {"latencyP95": 1},
        "constraints": [], "correctnessGate": [{"type": "testsPass"}, {"type": "maxErrorRate", "value": 0.01},
                                               {"type": "responseMatchesContract"}],
        "workload": {"durationSeconds": 8, "virtualUsers": 4}, "runs": 3, "seed": 11, "unscored": []}
NO_INDEX = "-- orders.customer_id has no index, so every lookup by customer scans the whole orders table."
STRATEGIES = ["indexing", "caching", "pooling", "batching", "other"]


def recommendations() -> str:
    return json.dumps({"recommendations": [{
        "rank": rank, "title": "Index orders.customer_id" if rank == 1 else f"Idea {rank}",
        "bottleneck": {"type": "database", "componentId": DB if rank == 1 else API},
        "rationale": "Every lookup by customer scans 300,000 orders.",
        "proposedChange": "Add an index on orders.customer_id." if rank == 1 else "Write down a later idea.",
        "strategy": STRATEGIES[rank - 1],
        "expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": 80 if rank == 1 else 1},
        "synergiesWith": [], "conflictsWith": [], "evidence": [FINDING_KEY] if rank == 1 else [],
    } for rank in range(1, 6)]})


def patch(rank: int) -> str:
    if rank == 1:
        edit = {"path": "shop/schema.sql", "search": NO_INDEX,
                "replace": "CREATE INDEX orders_customer_id ON orders (customer_id);"}
    else:  # harmless changes, so only rank 1 should make a difference
        edit = {"path": f"shop/notes/idea-{rank}.md", "create": f"Idea {rank}: to look at later.\n"}
    return json.dumps({"rank": rank, "edits": [edit]})


class Model(LlmClient):
    def __init__(self):
        self.replies = [json.dumps(SPEC), recommendations(), *(patch(rank) for rank in range(1, 6))]

    async def complete(self, prompt: str) -> str:
        return self.replies.pop(0)


def sample_files() -> dict[str, str]:
    return {path.relative_to(SAMPLE).as_posix(): path.read_text() for path in sorted(SAMPLE.rglob("*"))
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".db"}


class Source:
    """Plays the Repository Integration Service's archive endpoint with the sample folder, as GitHub would serve it."""

    async def fetch_archive(self, project_id, repository_id, owner_id, ref):
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
            for name, content in sample_files().items():
                data = content.encode()
                info = tarfile.TarInfo(f"slow-orders-api-abc123/{name}")
                info.size, info.mode = len(data), 0o644
                archive.addfile(info, io.BytesIO(data))
        return ArchiveSnapshot(buffer.getvalue(), "7fd1a60b01f91b314f59955a4e4d4e80d8edf11d", "main", "github")


def project_service():
    fake = MagicMock()
    fake.get_project = AsyncMock(return_value={"id": PROJECT})
    fake.get_project_context = AsyncMock(return_value=CONTEXT)
    return fake


def repository_service():
    files = sample_files()
    fake = MagicMock()
    fake.list_files = AsyncMock(return_value=FileListing([ListedFile(p, len(c)) for p, c in files.items()]))
    fake.read_files = AsyncMock(side_effect=lambda project_id, repository_id, owner_id, paths: FileContents(
        {p: files[p] for p in paths}, {}))
    return fake


@pytest.fixture
def server(database, monkeypatch):  # noqa: F811
    if os.environ.get("SANDBOX_TEST_DOCKER") != "1":
        pytest.skip("Set SANDBOX_TEST_DOCKER=1 to run tests against a real Docker engine")
    monkeypatch.setattr(socket.socket, "connect", REAL_CONNECT)
    monkeypatch.setattr(socket.socket, "connect_ex", REAL_CONNECT_EX)
    import docker
    docker.from_env().images.get(HARNESS)  # fails clearly when the harness image has not been built
    engine, _ = database
    sessions = create_session_factory(engine)
    monkeypatch.setattr(dependencies, "_session_factory", sessions)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    from app.main import create_app
    app = create_app(Settings(app_name="real-benchmark-e2e", environment="dev-local",
                              gemini_api_key="test-only-gemini", openai_api_key="test-only-openai"))
    sandbox = SandboxBenchmarkRunner(DockerBackend(HARNESS, cpu_sets=AUTO), Source(), sessions,
                                     f"http://host.docker.internal:{port}", poll_seconds=2)
    jobs = InProcessJobRunner(sessions, Model(), None, sandbox_runner=sandbox)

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
    uv = uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=port, log_level="warning", lifespan="off"))
    thread = threading.Thread(target=uv.run, daemon=True)
    thread.start()
    while not uv.started:
        time.sleep(0.1)
    yield httpx.Client(base_url=f"http://127.0.0.1:{port}", headers={"X-User-Id": OWNER}, timeout=30), sessions
    uv.should_exit = True
    thread.join(timeout=10)
    with engine.begin() as connection:
        ids = "SELECT id FROM diagnoses WHERE project_id = :project"
        for table in ("sandbox_executions", "diagnosis_results", "benchmark_metrics", "benchmark_runs",
                      "variant_code_changes", "variant_recommendations", "variants", "recommendations",
                      "diagnosis_findings", "locked_specs", "diagnosis_jobs"):
            connection.execute(text(f"DELETE FROM {table} WHERE diagnosis_id IN ({ids})"), {"project": PROJECT})
        connection.execute(text("DELETE FROM diagnoses WHERE project_id = :project"), {"project": PROJECT})


def wait_for(client: httpx.Client, diagnosis_id: str, done, seconds: int) -> dict:
    deadline = time.monotonic() + seconds
    while True:
        diagnosis = client.get(f"{BASE}/{diagnosis_id}").json()
        if done(diagnosis):
            return diagnosis
        assert time.monotonic() < deadline, f"gave up waiting; last state: {diagnosis}"
        time.sleep(3)


def test_the_index_fix_is_measured_as_the_winner(server):
    check_the_index_fix_is_measured(*server)


def check_the_index_fix_is_measured(client, sessions):
    """Run the whole diagnosis through the API and check what was measured (shared with the remote e2e test)."""
    created = client.post(BASE, json={"request_payload": {"goal": "Make customer order lookups fast",
                                                        "sandbox": TARGET}})
    assert created.status_code == 201, created.text
    diagnosis_id = created.json()["id"]
    wait_for(client, diagnosis_id, lambda d: d["draft_spec_payload"] is not None, 60)
    assert client.post(f"{BASE}/{diagnosis_id}/confirm-spec").status_code == 200
    finished = wait_for(client, diagnosis_id, lambda d: d["status"] in ("COMPLETED", "FAILED"), 900)

    assert finished["status"] == "COMPLETED", finished["job"]
    result = client.get(f"{BASE}/{diagnosis_id}/result").json()
    assert result["source"] == "sandbox"
    variants = {v["variantId"]: v for v in result["variants"]}
    assert {v["disposition"] for v in variants.values()} == {"scored"}, variants
    with sessions() as session:
        plan = {row[0]: row[1] for row in session.execute(text(
            "SELECT v.variant_id, array_agg(l.rank) FROM variants v LEFT JOIN variant_recommendations l"
            " ON l.diagnosis_id = v.diagnosis_id AND l.variant_id = v.variant_id WHERE v.diagnosis_id = :d"
            " GROUP BY v.variant_id"), {"d": UUID(diagnosis_id)})}
        runs = get_benchmark_runs(session, UUID(diagnosis_id))
    with_index = next(variant for variant, ranks in plan.items() if 1 in (ranks or []))
    assert result["decision"] == {"result": "winner", "variantIds": [with_index]}, result["explanation"]
    p95 = {variant: summary["metrics"]["latencyP95"]["median"] for variant, summary in variants.items()}
    print("\nmeasured p95 medians (ms): " + ", ".join(f"{v}={value:.1f}" for v, value in p95.items())
          + f"; winner {with_index} (holds the index fix)")
    assert p95[with_index] < 0.5 * p95["baseline"]
    # Fairness: variants without the fix run the same code as the baseline, so they must measure like it.
    for variant in plan:
        if variant not in ("baseline", with_index):
            assert abs(p95[variant] - p95["baseline"]) <= 0.25 * p95["baseline"], p95
    assert (len(runs), {r["source"] for r in runs}, {r["outcome"] for r in runs}) == (12, {"sandbox"}, {"ok"})
    assert all(check["passed"] for r in runs for check in r["correctness"])
    check_the_evidence(client, diagnosis_id, result, plan, with_index, runs)


def check_the_evidence(client, diagnosis_id: str, result: dict, plan: dict, with_index: str,
                       runs: list[dict]) -> None:
    """What GET .../evidence says about the real run just measured, against what was saved (shared with the remote e2e)."""
    response = client.get(f"{BASE}/{diagnosis_id}/evidence")
    assert response.status_code == 200, response.text
    evidence = response.json()
    load_validator("diagnosis-evidence.schema.json").validate(evidence)

    # A sandbox diagnosis always runs the fixed MVP workload (draft_spec in app/jobs/pipeline.py), whatever the model
    # drafted: 30 s, 4 virtual users, 3 runs. The seed is the one the spec carries.
    assert evidence["measuredWith"] == {"durationSeconds": 30, "virtualUsers": 4, "runs": 3, "seed": 11,
                                        "source": "sandbox"}
    assert evidence["recorded"] == {"findings": True, "codeChanges": True}
    assert [(f["key"], f["kind"], f["componentId"]) for f in evidence["findings"]] == [
        (FINDING_KEY, "unindexedForeignKey", DB)]
    levels = {item["rank"]: item["evidenceStatus"]["level"] for item in evidence["recommendations"]}
    assert levels == {1: "sufficient", 2: "limited", 3: "limited", 4: "limited", 5: "limited"}, levels
    assert {item["rank"]: item["citedFindings"] for item in evidence["recommendations"]} == {
        1: [FINDING_KEY], 2: [], 3: [], 4: [], 5: []}

    # Every run is exactly what was saved: same numbers, seeds and outcomes, nothing added and nothing missing.
    saved = {(r["variantId"], r["runNumber"]): (r["seed"], r["outcome"], r.get("metrics"), r.get("correctness"))
             for r in runs}
    shown = {(v["id"], r["runNumber"]): (r["seed"], r["outcome"], r.get("metrics"), r.get("correctness"))
              for v in evidence["variants"] for r in v["runs"]}
    assert shown == saved and len(shown) == 12
    assert sorted({seed for seed, *_ in shown.values()}) == [11, 12, 13]
    assert {v["id"]: v["disposition"] for v in evidence["variants"]} == {
        v["variantId"]: v["disposition"] for v in result["variants"]}

    # One code-change row per (variant, recommendation) in the saved plan, whichever variants the planner chose.
    # The index fix is the one edit that replaced a line; every other idea only added one note file.
    planned = {(variant, rank) for variant, ranks in plan.items() for rank in (ranks or []) if rank is not None}
    changes = {(v["id"], c["rank"]): c["files"] for v in evidence["variants"] for c in v["codeChanges"]}
    assert set(changes) == planned and (with_index, 1) in changes, (sorted(changes), sorted(planned))
    for (variant, rank), files in changes.items():
        expected = ({"path": "shop/schema.sql", "edits": 1, "linesAdded": 1, "linesRemoved": 1} if rank == 1 else
                    {"path": f"shop/notes/idea-{rank}.md", "edits": 1, "linesAdded": 1, "linesRemoved": 0})
        assert files == [expected], (variant, rank, files)
    index_change = {"files": changes[(with_index, 1)]}
    # Only paths and counts are kept, never the code that was changed.
    assert not any(text in response.text for text in ("CREATE INDEX", '"search"', '"replace"', '"create"'))

    print(f"\nevidence: findings={[f['key'] for f in evidence['findings']]}, levels={levels}, runs={len(shown)}, "
          f"index change in {with_index}: {index_change['files']}, "
          f"changes saved={sum(len(v['codeChanges']) for v in evidence['variants'])}")
