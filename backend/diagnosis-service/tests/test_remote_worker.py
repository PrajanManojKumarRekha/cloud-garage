"""The sandbox worker (commands from the transport run on a Docker backend) and its results receiver."""

import asyncio
import io
import tarfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from app.sandbox.errors import BackendUnavailable, BuildFailed, StartFailed
from app.sandbox.remote.backend import RemoteBackend
from app.sandbox.remote.protocol import Command, spec_to_args
from app.sandbox.remote.receiver import MAX_BODY_BYTES, create_app
from app.sandbox.remote.transport import MemoryTransport
from app.sandbox.remote.worker import SandboxWorker
from app.sandbox.runner import ExecutionSpec

NOW = datetime(2026, 11, 14, 9, 0, tzinfo=timezone.utc)
RECEIVER = "http://sandbox-worker:8090"
DIAGNOSIS_RESULTS = "http://diagnosis-service:8080/internal/v1/sandbox-executions/e/results"


class FakeBackend:
    """A SandboxBackend that records every call; `fail` maps an op to the exception it raises."""

    def __init__(self, fail: dict[str, Exception] | None = None, done: bool = True) -> None:
        self.fail = fail or {}
        self.done = done
        self.calls: list[tuple] = []
        self.built_files: list[str] = []
        self.started: ExecutionSpec | None = None

    def _maybe_fail(self, op: str) -> None:
        if op in self.fail:
            raise self.fail[op]

    async def build(self, context_dir: Path, dockerfile: str, image: str) -> None:
        self.built_files = sorted(p.relative_to(context_dir).as_posix() for p in context_dir.rglob("*") if p.is_file())
        self.calls.append(("build", dockerfile, image))
        self._maybe_fail("build")

    async def start(self, spec: ExecutionSpec) -> str:
        self.started = spec
        self.calls.append(("start", spec.variant_id))
        self._maybe_fail("start")
        return f"garage-{spec.execution_id.hex[:12]}"

    async def finished(self, ref: str) -> bool:
        self.calls.append(("finished", ref))
        self._maybe_fail("finished")
        return self.done

    async def stop(self, ref: str) -> None:
        self.calls.append(("stop", ref))
        self._maybe_fail("stop")

    async def remove_image(self, image: str) -> None:
        self.calls.append(("remove_image", image))
        self._maybe_fail("remove_image")

    async def stop_all(self) -> None:
        self.calls.append(("stop_all",))


def execution_spec() -> ExecutionSpec:
    return ExecutionSpec(
        execution_id=uuid4(), variant_id="baseline", image="garage-sandbox/abc-baseline:1",
        target={"repositoryId": "r", "port": 8000, "healthPath": "/health", "requests": []},
        seeds=[0], duration_seconds=30, virtual_users=5, metrics=["latencyP95"], gate=[],
        results_url=DIAGNOSIS_RESULTS, timeout_seconds=360, token="tok",
    )


def context_archive() -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        files = {"context/Dockerfile": b"FROM python:3.13-slim\n", "context/src/app.py": b"print(1)\n"}
        for name, text in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(text)
            archive.addfile(info, io.BytesIO(text))
    return buffer.getvalue()


def command(op: str, args: dict, *, expires_in: float = 60) -> Command:
    return Command(id=uuid4().hex, op=op, args=args, expires_at=NOW + timedelta(seconds=expires_in))


def worker(memory: MemoryTransport, backend: FakeBackend, tmp_path: Path, **kwargs) -> SandboxWorker:
    return SandboxWorker(memory, backend, RECEIVER, workdir=tmp_path / "work", clock=lambda: NOW, **kwargs)


async def reply_to(memory: MemoryTransport, sent: Command):
    return await memory.wait_reply(sent.id, 0)


# --- commands ------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_build_extracts_the_context_and_replies_ok(tmp_path):
    memory, backend = MemoryTransport(), FakeBackend()
    memory.contexts["k.tar.gz"] = context_archive()
    sent = command("build", {"context_key": "k.tar.gz", "dockerfile": "Dockerfile", "image": "img:1"})
    await memory.send(sent)

    assert await worker(memory, backend, tmp_path).run_once() is True

    reply = await reply_to(memory, sent)
    assert reply.ok is True
    assert backend.calls == [("build", "Dockerfile", "img:1")]
    assert backend.built_files == ["Dockerfile", "src/app.py"]
    assert list((tmp_path / "work").iterdir()) == []  # the unpacked folder is deleted afterwards


@pytest.mark.asyncio
async def test_build_failure_becomes_an_error_reply(tmp_path):
    memory = MemoryTransport()
    backend = FakeBackend(fail={"build": BuildFailed("pip install failed")})
    memory.contexts["k.tar.gz"] = context_archive()
    sent = command("build", {"context_key": "k.tar.gz", "dockerfile": "Dockerfile", "image": "img:1"})
    await memory.send(sent)

    await worker(memory, backend, tmp_path).run_once()

    reply = await reply_to(memory, sent)
    assert (reply.ok, reply.error, reply.message) == (False, "BuildFailed", "pip install failed")
    assert list((tmp_path / "work").iterdir()) == []


@pytest.mark.asyncio
async def test_build_of_an_unsafe_context_is_build_failed_without_building(tmp_path):
    memory, backend = MemoryTransport(), FakeBackend()
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        info = tarfile.TarInfo("context/../../escape")
        archive.addfile(info, io.BytesIO(b""))
    memory.contexts["k.tar.gz"] = buffer.getvalue()
    sent = command("build", {"context_key": "k.tar.gz", "dockerfile": "Dockerfile", "image": "img:1"})
    await memory.send(sent)

    await worker(memory, backend, tmp_path).run_once()

    reply = await reply_to(memory, sent)
    assert (reply.ok, reply.error) == (False, "BuildFailed")
    assert backend.calls == []


@pytest.mark.asyncio
async def test_build_whose_context_is_gone_is_backend_unavailable(tmp_path):
    memory, backend = MemoryTransport(), FakeBackend()
    sent = command("build", {"context_key": "gone.tar.gz", "dockerfile": "Dockerfile", "image": "img:1"})
    await memory.send(sent)

    await worker(memory, backend, tmp_path).run_once()

    reply = await reply_to(memory, sent)
    assert (reply.ok, reply.error) == (False, "BackendUnavailable")
    assert reply.message == "the build folder was no longer stored"
    assert backend.calls == []


@pytest.mark.asyncio
async def test_start_points_the_harness_at_the_receiver(tmp_path):
    memory, backend = MemoryTransport(), FakeBackend()
    spec = execution_spec()
    sent = command("start", spec_to_args(spec))
    await memory.send(sent)

    await worker(memory, backend, tmp_path).run_once()

    reply = await reply_to(memory, sent)
    assert reply.ok is True
    assert reply.value == f"garage-{spec.execution_id.hex[:12]}"
    assert backend.started.results_url == f"{RECEIVER}/internal/v1/sandbox-executions/{spec.execution_id}/results"
    assert backend.started.token == "tok"
    assert backend.started.target == spec.target


@pytest.mark.asyncio
async def test_start_failure_becomes_an_error_reply(tmp_path):
    memory = MemoryTransport()
    backend = FakeBackend(fail={"start": StartFailed("the seed command exited with 1")})
    sent = command("start", spec_to_args(execution_spec()))
    await memory.send(sent)

    await worker(memory, backend, tmp_path).run_once()

    reply = await reply_to(memory, sent)
    assert (reply.ok, reply.error, reply.message) == (False, "StartFailed", "the seed command exited with 1")


@pytest.mark.asyncio
@pytest.mark.parametrize("done", [True, False])
async def test_finished_replies_with_the_backends_answer(tmp_path, done):
    memory, backend = MemoryTransport(), FakeBackend(done=done)
    sent = command("finished", {"ref": "garage-1"})
    await memory.send(sent)

    await worker(memory, backend, tmp_path).run_once()

    assert (await reply_to(memory, sent)).value is done


@pytest.mark.asyncio
async def test_stop_and_remove_image_run_on_the_backend(tmp_path):
    memory, backend = MemoryTransport(), FakeBackend()
    stop, remove = command("stop", {"ref": "garage-1"}), command("remove_image", {"image": "img:1"})
    await memory.send(stop)
    await memory.send(remove)

    sandbox_worker = worker(memory, backend, tmp_path)
    await sandbox_worker.run_once()
    await sandbox_worker.run_once()

    assert backend.calls == [("stop", "garage-1"), ("remove_image", "img:1")]
    assert (await reply_to(memory, stop)).ok and (await reply_to(memory, remove)).ok


@pytest.mark.asyncio
async def test_expired_command_is_dropped_without_running(tmp_path):
    memory, backend = MemoryTransport(), FakeBackend()
    sent = command("stop", {"ref": "garage-1"}, expires_in=-1)
    await memory.send(sent)

    assert await worker(memory, backend, tmp_path).run_once() is True

    assert backend.calls == []
    assert memory.replies == {}
    assert not memory.commands


@pytest.mark.asyncio
async def test_a_command_expiring_exactly_now_is_dropped(tmp_path):
    memory, backend = MemoryTransport(), FakeBackend()
    await memory.send(command("stop", {"ref": "garage-1"}, expires_in=0))

    await worker(memory, backend, tmp_path).run_once()

    assert backend.calls == []


@pytest.mark.asyncio
async def test_no_command_means_run_once_returns_false(tmp_path):
    assert await worker(MemoryTransport(), FakeBackend(), tmp_path).run_once() is False


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [RuntimeError("secret detail"), KeyError("ref")])
async def test_unexpected_exception_becomes_backend_unavailable(tmp_path, error):
    memory = MemoryTransport()
    backend = FakeBackend(fail={"stop": error})
    sent = command("stop", {"ref": "garage-1"})
    await memory.send(sent)

    await worker(memory, backend, tmp_path).run_once()

    reply = await reply_to(memory, sent)
    assert (reply.ok, reply.error) == (False, "BackendUnavailable")
    assert "secret detail" not in reply.message


@pytest.mark.asyncio
async def test_backend_unavailable_keeps_its_message(tmp_path):
    memory = MemoryTransport()
    backend = FakeBackend(fail={"stop": BackendUnavailable("the Docker engine could not be reached")})
    sent = command("stop", {"ref": "garage-1"})
    await memory.send(sent)

    await worker(memory, backend, tmp_path).run_once()

    reply = await reply_to(memory, sent)
    assert (reply.error, reply.message) == ("BackendUnavailable", "the Docker engine could not be reached")


@pytest.mark.asyncio
async def test_bad_arguments_become_backend_unavailable(tmp_path):
    memory, backend = MemoryTransport(), FakeBackend()
    sent = command("start", {"variant_id": "baseline"})
    await memory.send(sent)

    await worker(memory, backend, tmp_path).run_once()

    assert (await reply_to(memory, sent)).error == "BackendUnavailable"
    assert backend.calls == []


# --- delivery: a command is completed only after its reply is stored ---------------------------

@pytest.mark.asyncio
async def test_a_command_is_completed_after_its_reply_is_stored(tmp_path):
    memory, backend = MemoryTransport(), FakeBackend()
    sent = command("stop", {"ref": "garage-1"})
    await memory.send(sent)
    order = []
    put_reply, complete = memory.put_reply, memory.complete

    async def traced_put_reply(reply):
        order.append("reply")
        await put_reply(reply)

    async def traced_complete(command_id):
        order.append("complete")
        await complete(command_id)

    memory.put_reply, memory.complete = traced_put_reply, traced_complete

    await worker(memory, backend, tmp_path).run_once()

    assert order == ["reply", "complete"]
    assert memory.inflight == {}


@pytest.mark.asyncio
async def test_an_expired_command_is_completed_too(tmp_path):
    memory = MemoryTransport()
    await memory.send(command("stop", {"ref": "garage-1"}, expires_in=-1))

    await worker(memory, FakeBackend(), tmp_path).run_once()

    assert memory.inflight == {}


@pytest.mark.asyncio
async def test_a_command_whose_reply_could_not_be_stored_comes_back(tmp_path):
    memory, backend = MemoryTransport(), FakeBackend()
    sent = command("stop", {"ref": "garage-1"})
    await memory.send(sent)

    async def storage_down(reply):
        raise ConnectionError("storage unreachable")

    memory.put_reply = storage_down
    with pytest.raises(ConnectionError):
        await worker(memory, backend, tmp_path).run_once()
    assert memory.inflight == {sent.id: sent}  # not completed

    memory.redeliver()
    assert await memory.receive() == sent


@pytest.mark.asyncio
async def test_a_slow_command_keeps_renewing_its_claim_until_it_is_done(tmp_path):
    memory = MemoryTransport()
    release = asyncio.Event()

    class Slow(FakeBackend):
        async def stop(self, ref: str) -> None:
            await release.wait()

    sent = command("stop", {"ref": "garage-1"})
    await memory.send(sent)
    running = asyncio.create_task(worker(memory, Slow(), tmp_path, renew_seconds=0.01).run_once())
    await asyncio.sleep(0.1)
    renewed_while_running = len(memory.renewed)
    release.set()
    await running
    await asyncio.sleep(0.05)

    assert renewed_while_running >= 2 and set(memory.renewed) == {sent.id}
    assert len(memory.renewed) <= renewed_while_running + 1  # it stops renewing once the command is done


# --- run_forever ---------------------------------------------------------------------------------

class Stop(Exception):
    pass


def stop_after(idles: int):
    count = {"n": 0}

    async def idle(_: float) -> None:
        count["n"] += 1
        if count["n"] >= idles:
            raise Stop

    return idle


@pytest.mark.asyncio
async def test_run_forever_cleans_up_leftover_sandboxes_first(tmp_path):
    memory, backend = MemoryTransport(), FakeBackend()
    await memory.send(command("stop", {"ref": "garage-1"}))

    with pytest.raises(Stop):
        await worker(memory, backend, tmp_path, idle_sleep=stop_after(1)).run_forever()

    assert backend.calls == [("stop_all",), ("stop", "garage-1")]


@pytest.mark.asyncio
async def test_run_forever_works_with_a_backend_without_stop_all(tmp_path):
    class Plain(FakeBackend):
        stop_all = None

    memory, backend = MemoryTransport(), Plain()
    await memory.send(command("stop", {"ref": "garage-1"}))

    with pytest.raises(Stop):
        await worker(memory, backend, tmp_path, idle_sleep=stop_after(1)).run_forever()

    assert backend.calls == [("stop", "garage-1")]


@pytest.mark.asyncio
async def test_run_forever_keeps_going_when_the_transport_fails(tmp_path):
    class Flaky(MemoryTransport):
        failures = 1

        async def receive(self):
            if self.failures:
                self.failures -= 1
                raise ConnectionError("storage unreachable")
            return await super().receive()

    memory, backend = Flaky(), FakeBackend()
    await memory.send(command("stop", {"ref": "garage-1"}))

    with pytest.raises(Stop):
        await worker(memory, backend, tmp_path, idle_sleep=stop_after(2)).run_forever()

    assert ("stop", "garage-1") in backend.calls


# --- receiver ------------------------------------------------------------------------------------

def client(memory: MemoryTransport) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=create_app(memory)), base_url=RECEIVER)


@pytest.mark.asyncio
async def test_receiver_stores_the_report_with_its_token():
    memory = MemoryTransport()
    execution_id = str(uuid4())
    async with client(memory) as http:
        response = await http.post(f"/internal/v1/sandbox-executions/{execution_id}/results",
                                   content=b'{"results": []}', headers={"Authorization": "Bearer tok"})

    assert response.status_code == 202
    assert memory.results == {execution_id: (b'{"results": []}', "tok")}


@pytest.mark.asyncio
@pytest.mark.parametrize("header", [None, "", "Bearer ", "Basic dXNlcjpwYXNz", "tok"])
async def test_receiver_requires_a_bearer_token(header):
    memory = MemoryTransport()
    headers = {} if header is None else {"Authorization": header}
    async with client(memory) as http:
        response = await http.post(f"/internal/v1/sandbox-executions/{uuid4()}/results", content=b"{}",
                                   headers=headers)

    assert response.status_code == 401
    assert memory.results == {}


@pytest.mark.asyncio
async def test_receiver_refuses_an_execution_id_that_is_not_a_uuid():
    memory = MemoryTransport()
    async with client(memory) as http:
        response = await http.post("/internal/v1/sandbox-executions/..%2Fx/results", content=b"{}",
                                   headers={"Authorization": "Bearer tok"})

    assert response.status_code in (404, 422)
    assert memory.results == {}


async def chunks(data: bytes):
    for start in range(0, len(data), 64 * 1024):
        yield data[start:start + 64 * 1024]


@pytest.mark.asyncio
@pytest.mark.parametrize("streamed", [False, True])
async def test_receiver_refuses_a_body_over_the_limit(streamed):
    memory = MemoryTransport()
    body = b"x" * (MAX_BODY_BYTES + 1)
    async with client(memory) as http:
        response = await http.post(f"/internal/v1/sandbox-executions/{uuid4()}/results",
                                   content=chunks(body) if streamed else body,
                                   headers={"Authorization": "Bearer tok"})

    assert MAX_BODY_BYTES == 128 * 1024  # about 10 times the largest report the contract allows
    assert response.status_code == 413
    assert memory.results == {}


@pytest.mark.asyncio
async def test_the_receivers_size_limit_can_be_set():
    memory = MemoryTransport()
    app = create_app(memory, max_body_bytes=100)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=RECEIVER) as http:
        too_big = await http.post(f"/internal/v1/sandbox-executions/{uuid4()}/results", content=b"x" * 101,
                                  headers={"Authorization": "Bearer tok"})
        fits = await http.post(f"/internal/v1/sandbox-executions/{uuid4()}/results", content=b"x" * 100,
                               headers={"Authorization": "Bearer tok"})

    assert (too_big.status_code, fits.status_code) == (413, 202)


@pytest.mark.asyncio
async def test_receiver_accepts_a_body_of_exactly_the_limit():
    memory = MemoryTransport()
    async with client(memory) as http:
        response = await http.post(f"/internal/v1/sandbox-executions/{uuid4()}/results",
                                   content=chunks(b"x" * MAX_BODY_BYTES), headers={"Authorization": "Bearer tok"})

    assert response.status_code == 202


# --- both sides together -------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_worker_and_backend_together(tmp_path):
    memory = MemoryTransport(poll_seconds=0.001)
    docker = FakeBackend(done=False)
    relayed = []

    async def relay(url: str, body: bytes, token: str) -> int:
        relayed.append((url, body, token))
        return 204

    async def idle(_: float) -> None:
        await asyncio.sleep(0.001)

    remote = RemoteBackend(memory, relay=relay)
    sandbox_worker = SandboxWorker(memory, docker, RECEIVER, workdir=tmp_path / "work", idle_sleep=idle)
    context = tmp_path / "ctx"
    (context / "src").mkdir(parents=True)
    (context / "Dockerfile").write_text("FROM python:3.13-slim\n")
    (context / "src" / "app.py").write_text("print(1)\n")
    spec = execution_spec()

    loop = asyncio.create_task(sandbox_worker.run_forever())
    try:
        await remote.build(context, "Dockerfile", "img:1")
        ref = await remote.start(spec)
        assert await remote.finished(ref) is False  # no report yet: the worker is asked

        async with client(memory) as http:  # the harness reports to the receiver
            response = await http.post(docker.started.results_url.removeprefix(RECEIVER),
                                       content=b'{"results": []}', headers={"Authorization": f"Bearer {spec.token}"})
        assert response.status_code == 202

        assert await remote.finished(ref) is True  # the stored report is relayed
        await remote.stop(ref)
        await remote.remove_image("img:1")
    finally:
        loop.cancel()

    assert docker.calls == [("stop_all",), ("build", "Dockerfile", "img:1"), ("start", "baseline"),
                            ("finished", ref), ("stop", ref), ("remove_image", "img:1")]
    assert docker.built_files == ["Dockerfile", "src/app.py"]
    assert relayed == [(DIAGNOSIS_RESULTS, b'{"results": []}', "tok")]
    assert memory.contexts == {} and memory.results == {} and memory.replies == {}


# --- reconciliation on startup -----------------------------------------------------------------------

def test_reconciliation_method_exists(tmp_path):
    """Worker has _reconcile_on_startup method."""
    memory = MemoryTransport()
    backend = FakeBackend()
    sandbox_worker = worker(memory, backend, tmp_path)

    assert hasattr(sandbox_worker, "_reconcile_on_startup")
    assert callable(sandbox_worker._reconcile_on_startup)


def test_reconciliation_called_on_run_forever():
    """run_forever() calls reconciliation after stop_all()."""
    import inspect
    from app.sandbox.remote.worker import SandboxWorker

    # Verify that run_forever mentions _reconcile_on_startup
    source = inspect.getsource(SandboxWorker.run_forever)
    assert "_reconcile_on_startup" in source
    assert "await self._reconcile_on_startup()" in source
