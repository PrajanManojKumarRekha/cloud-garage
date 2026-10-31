"""The Docker backend on a real Docker engine (docker marker; set SANDBOX_TEST_DOCKER=1 to run).

Needs the harness image (docker build -f harness/Dockerfile -t garage/sandbox-harness:dev .). A tiny service is
built on that image, a sandbox is started with a seed and a test command, the harness load-tests the service with
real k6 and reports to a stand-in results receiver, and stop() removes everything.
"""

import asyncio
import json
import os
import secrets
import socket
import time
from uuid import uuid4

import pytest

from app.sandbox.docker_backend import LABEL, DockerBackend
from app.sandbox.runner import ExecutionSpec

pytestmark = pytest.mark.docker
HARNESS = "garage/sandbox-harness:dev"
# conftest blocks network connections for every test; this opt-in test needs the Docker engine's socket.
REAL_CONNECT, REAL_CONNECT_EX = socket.socket.connect, socket.socket.connect_ex

SERVICE = '''\
import os, sys, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
if sys.argv[1:] == ["seed"]:
    sys.exit(0)
if sys.argv[1:] == ["tests"]:  # passes only when the sandbox has no internet access
    import socket
    try:
        socket.create_connection(("1.1.1.1", 53), 3); sys.exit(1)
    except OSError:
        sys.exit(0)
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        time.sleep(0.01 if self.path == "/orders" else 0)
        self.send_response(200); self.send_header("Content-Length", "2"); self.end_headers(); self.wfile.write(b"{}")
    def log_message(self, *a): pass
ThreadingHTTPServer(("0.0.0.0", 8000), H).serve_forever()
'''
RECEIVER = '''\
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        open("/out/body.json", "wb").write(self.rfile.read(int(self.headers["Content-Length"])))
        open("/out/header.txt", "w").write(self.headers.get("Authorization", ""))
        self.send_response(204); self.end_headers()
    def log_message(self, *a): pass
ThreadingHTTPServer(("0.0.0.0", 9000), H).serve_forever()
'''


@pytest.fixture
def engine(tmp_path, monkeypatch):
    if os.environ.get("SANDBOX_TEST_DOCKER") != "1":
        pytest.skip("Set SANDBOX_TEST_DOCKER=1 to run tests against a real Docker engine")
    monkeypatch.setattr(socket.socket, "connect", REAL_CONNECT)
    monkeypatch.setattr(socket.socket, "connect_ex", REAL_CONNECT_EX)
    import docker
    client = docker.from_env()
    client.images.get(HARNESS)  # fails clearly when the harness image has not been built
    out = tmp_path / "out"
    out.mkdir()
    out.chmod(0o777)
    (tmp_path / "receiver.py").write_text(RECEIVER)
    (tmp_path / "receiver.py").chmod(0o644)
    network = client.networks.create(f"garage-test-results-{uuid4().hex[:8]}")
    receiver = client.containers.run(HARNESS, entrypoint=["python3", "/receiver.py"], detach=True,
                                     name=f"receiver-{uuid4().hex[:8]}", network=network.name,
                                     volumes={str(tmp_path / "receiver.py"): {"bind": "/receiver.py", "mode": "ro"},
                                              str(out): {"bind": "/out", "mode": "rw"}})
    app_dir = tmp_path / "app"
    app_dir.mkdir()
    (app_dir / "service.py").write_text(SERVICE)
    (app_dir / "Dockerfile").write_text(f"FROM {HARNESS}\nCOPY service.py /service.py\n"
                                        'ENTRYPOINT ["python3", "/service.py"]\n')
    yield client, network, receiver, app_dir, out
    receiver.remove(force=True)
    network.remove()


def test_a_real_sandbox_is_load_tested_reports_and_is_removed(engine):
    client, network, receiver, app_dir, out = engine
    backend = DockerBackend(HARNESS, network.name)
    image = f"garage-sandbox/live-test:{uuid4().hex[:8]}"
    credential = secrets.token_urlsafe(16)
    spec = ExecutionSpec(
        execution_id=uuid4(), variant_id="baseline", image=image,
        target={"repositoryId": str(uuid4()), "port": 8000, "healthPath": "/health",
                "seedCommand": ["seed"], "testCommand": ["tests"],
                "requests": [{"method": "GET", "path": "/orders", "expectStatus": 200}]},
        seeds=[1, 2], duration_seconds=3, virtual_users=2, metrics=["latencyP50", "throughput", "errorRate"],
        gate=[{"type": "testsPass"}, {"type": "maxErrorRate", "value": 0.01}],
        results_url=f"http://{receiver.name}:9000/results", timeout_seconds=300, token=credential)

    async def scenario():
        await backend.build(app_dir, "Dockerfile", image)
        ref = await backend.start(spec)
        try:
            deadline = time.monotonic() + 180
            while not await backend.finished(ref):
                assert time.monotonic() < deadline, "the harness did not finish within 180 s"
                await asyncio.sleep(2)
        finally:
            await backend.stop(ref)
            await backend.remove_image(image)
        return ref

    ref = asyncio.run(scenario())

    assert (out / "header.txt").read_text() == f"Bearer {credential}"
    results = json.loads((out / "body.json").read_text())["results"]
    assert [(r["runNumber"], r["seed"], r["outcome"]) for r in results] == [(1, 1, "ok"), (2, 2, "ok")]
    assert results[0]["correctness"][0] == {"type": "testsPass", "passed": True}  # no internet inside
    assert results[0]["metrics"]["latencyP50"] >= 10 and results[0]["metrics"]["errorRate"] == 0
    assert client.containers.list(all=True, filters={"label": f"{LABEL}={ref}"}) == []
    assert client.networks.list(names=[ref]) == []
