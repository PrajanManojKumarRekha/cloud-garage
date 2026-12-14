"""The same whole diagnosis as test_real_benchmark_e2e, but the sandboxes run on a separate worker.

The diagnosis service uses RemoteBackend over AzureStorageTransport, and a SandboxWorker (with the real
DockerBackend) runs in a background thread on the same storage, with its own results receiver, so every
sandbox call travels as a queue message and a reply, a build folder as a blob, and the harness's report goes
harness -> receiver -> storage -> relay -> the service's own results endpoint. Azurite stands in for Azure.

docker + storage + azurite markers: needs SANDBOX_TEST_DOCKER=1, DIAGNOSIS_TEST_DATABASE_URL, SANDBOX_TEST_AZURITE
(Azurite's connection string; see test_azure_storage_transport.py) and the harness image
(docker build -f harness/Dockerfile -t garage/sandbox-harness:dev .). Takes about four minutes.
Prints the size of every report the harness sent, which is what the receiver's size limit has to allow for.
"""

import asyncio
import os
import socket
import threading
import time
from uuid import uuid4

import httpx
import pytest
import uvicorn
from sqlalchemy import text

from app.api import dependencies
from app.api.dependencies import get_db, get_job_runner, get_project_service, get_repository_service
from app.config import Settings
from app.jobs import InProcessJobRunner
from app.sandbox.docker_backend import AUTO, DockerBackend
from app.sandbox.remote.backend import RemoteBackend
from app.sandbox.remote.receiver import create_app as create_receiver
from app.sandbox.remote.transport import AzureStorageTransport, StorageNames
from app.sandbox.remote.worker import SandboxWorker
from app.sandbox.runner import SandboxBenchmarkRunner
from app.storage.database import create_session_factory
from test_real_benchmark_e2e import (  # noqa: F401
    HARNESS, OWNER, PROJECT, Model, Source, check_the_index_fix_is_measured, project_service,
    repository_service,
)
from test_storage import database  # noqa: F401  (module-scoped PostgreSQL fixture)

pytestmark = [pytest.mark.docker, pytest.mark.storage, pytest.mark.azurite]

REAL_CONNECT, REAL_CONNECT_EX = socket.socket.connect, socket.socket.connect_ex  # before conftest blocks them


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def serve(app, port: int) -> tuple[uvicorn.Server, threading.Thread]:
    server = uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=port, log_level="warning", lifespan="off"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.1)
    return server, thread


@pytest.fixture
def remote_server(database, monkeypatch):  # noqa: F811
    if os.environ.get("SANDBOX_TEST_DOCKER") != "1":
        pytest.skip("Set SANDBOX_TEST_DOCKER=1 to run tests against a real Docker engine")
    connection = os.environ.get("SANDBOX_TEST_AZURITE")
    if not connection:
        pytest.skip("Set SANDBOX_TEST_AZURITE to an Azurite connection string")
    monkeypatch.setattr(socket.socket, "connect", REAL_CONNECT)
    monkeypatch.setattr(socket.socket, "connect_ex", REAL_CONNECT_EX)
    import docker
    docker.from_env().images.get(HARNESS)  # fails clearly when the harness image has not been built
    engine, _ = database
    sessions = create_session_factory(engine)
    monkeypatch.setattr(dependencies, "_session_factory", sessions)
    names = StorageNames.with_prefix(f"e{uuid4().hex[:8]}-")
    port, receiver_port = free_port(), free_port()

    # The worker's side: its own transport, the real Docker backend and the receiver the harnesses report to.
    worker_transport = AzureStorageTransport.from_connection_string(connection, names=names)
    report_sizes: list[int] = []
    store_report = worker_transport.put_results

    async def measured_put_results(execution_id: str, body: bytes, token: str) -> None:
        report_sizes.append(len(body))
        await store_report(execution_id, body, token)

    worker_transport.put_results = measured_put_results
    worker = SandboxWorker(worker_transport, DockerBackend(HARNESS, cpu_sets=AUTO),
                           f"http://host.docker.internal:{receiver_port}")
    loop_holder: dict = {}

    def run_worker() -> None:
        loop = asyncio.new_event_loop()
        loop_holder["loop"], loop_holder["task"] = loop, loop.create_task(worker.run_forever())
        try:
            loop.run_until_complete(loop_holder["task"])
        except asyncio.CancelledError:
            pass

    worker_thread = threading.Thread(target=run_worker, daemon=True)
    worker_thread.start()
    receiver, receiver_thread = serve(create_receiver(worker_transport), receiver_port)

    # The diagnosis service's side.
    from app.main import create_app
    app = create_app(Settings(app_name="remote-benchmark-e2e", environment="dev-local",
                              gemini_api_key="test-only-gemini", openai_api_key="test-only-openai"))
    remote = RemoteBackend(AzureStorageTransport.from_connection_string(connection, names=names))
    sandbox = SandboxBenchmarkRunner(remote, Source(), sessions, f"http://127.0.0.1:{port}", poll_seconds=2)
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
    service, service_thread = serve(app, port)
    yield httpx.Client(base_url=f"http://127.0.0.1:{port}", headers={"X-User-Id": OWNER}, timeout=30), sessions, \
        report_sizes
    print(f"\nharness report sizes (bytes), one per variant: {report_sizes}")  # shown even when a check fails
    service.should_exit = receiver.should_exit = True
    service_thread.join(timeout=10)
    receiver_thread.join(timeout=10)
    loop_holder["loop"].call_soon_threadsafe(loop_holder["task"].cancel)
    worker_thread.join(timeout=10)
    worker_transport.delete_everything()
    with engine.begin() as connection_:
        ids = "SELECT id FROM diagnoses WHERE project_id = :project"
        for table in ("sandbox_executions", "diagnosis_results", "benchmark_metrics", "benchmark_runs",
                      "variant_code_changes", "variant_recommendations", "variants", "recommendations",
                      "diagnosis_findings", "locked_specs", "diagnosis_jobs"):
            connection_.execute(text(f"DELETE FROM {table} WHERE diagnosis_id IN ({ids})"), {"project": PROJECT})
        connection_.execute(text("DELETE FROM diagnoses WHERE project_id = :project"), {"project": PROJECT})


def test_the_index_fix_is_measured_on_a_remote_worker(remote_server):
    client, sessions, report_sizes = remote_server

    check_the_index_fix_is_measured(client, sessions)

    assert len(report_sizes) == 4 and max(report_sizes) < 1024 * 1024
