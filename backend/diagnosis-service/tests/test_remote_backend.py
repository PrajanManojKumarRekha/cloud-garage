"""RemoteBackend: each sandbox backend call becomes a command for the worker, answered by a reply."""

import asyncio
import io
import tarfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from app.sandbox.errors import BackendUnavailable, BuildFailed, StartFailed
from app.sandbox.remote import backend as remote_backend
from app.sandbox.remote.backend import WAITS, RemoteBackend
from app.sandbox.remote.protocol import Reply, spec_from_args
from app.sandbox.remote.transport import MemoryTransport
from app.sandbox.runner import ExecutionSpec

NOW = datetime(2026, 11, 12, 9, 0, tzinfo=timezone.utc)
RESULTS_URL = "http://diagnosis-service:8080/internal/v1/sandbox-executions/e/results"


def transport() -> MemoryTransport:
    return MemoryTransport(poll_seconds=0.001)


def silent_transport() -> MemoryTransport:
    """No worker answers, and waiting costs no time."""

    async def no_sleep(_: float) -> None:
        return None

    return MemoryTransport(sleep=no_sleep, poll_seconds=60)


def execution_spec() -> ExecutionSpec:
    return ExecutionSpec(
        execution_id=uuid4(), variant_id="baseline", image="garage-sandbox/abc-baseline:1",
        target={"repositoryId": "r", "port": 8000, "healthPath": "/health", "requests": []},
        seeds=[0], duration_seconds=30, virtual_users=5, metrics=["latencyP95"], gate=[],
        results_url=RESULTS_URL, timeout_seconds=360, token="tok",
    )


class Relay:
    def __init__(self, status: int = 202) -> None:
        self.status = status
        self.calls: list[tuple[str, bytes, str]] = []

    async def __call__(self, url: str, body: bytes, token: str) -> int:
        self.calls.append((url, body, token))
        return self.status


async def answer(memory: MemoryTransport, handler) -> list:
    """Play the worker for every command that arrives until cancelled; returns the commands seen."""
    seen = []
    try:
        while True:
            command = await memory.receive()
            if command is None:
                await asyncio.sleep(0.001)
                continue
            seen.append(command)
            await memory.put_reply(handler(command))
    except asyncio.CancelledError:
        return seen


async def call_with_worker(memory: MemoryTransport, handler, call):
    worker = asyncio.create_task(answer(memory, handler))
    try:
        return await call, worker
    finally:
        worker.cancel()


def ok(value=None):
    return lambda command: Reply(id=command.id, ok=True, value=value)


def context_folder(root: Path) -> Path:
    (root / "src").mkdir(parents=True)
    (root / "src" / "app.py").write_text("print('hi')\n")
    (root / "Dockerfile").write_text("FROM python:3.13-slim\n")
    return root


def names_in(data: bytes) -> list[str]:
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        return sorted(member.name for member in archive.getmembers() if member.isfile())


@pytest.mark.asyncio
async def test_build_uploads_the_context_under_one_top_folder(tmp_path):
    memory = transport()
    uploaded = {}

    def handler(command):
        uploaded["data"] = memory.contexts[command.args["context_key"]]
        uploaded["args"] = command.args
        return Reply(id=command.id, ok=True)

    backend = RemoteBackend(memory)
    await call_with_worker(memory, handler, backend.build(context_folder(tmp_path / "ctx"), "Dockerfile", "img:1"))

    assert names_in(uploaded["data"]) == ["context/Dockerfile", "context/src/app.py"]
    assert uploaded["args"]["dockerfile"] == "Dockerfile"
    assert uploaded["args"]["image"] == "img:1"
    assert memory.contexts == {}


@pytest.mark.asyncio
async def test_build_raises_build_failed_from_the_reply(tmp_path):
    memory = transport()
    backend = RemoteBackend(memory)

    with pytest.raises(BuildFailed, match="pip install failed"):
        await call_with_worker(
            memory, lambda c: Reply(id=c.id, ok=False, error="BuildFailed", message="pip install failed"),
            backend.build(context_folder(tmp_path / "ctx"), "Dockerfile", "img:1"))
    assert memory.contexts == {}


@pytest.mark.asyncio
async def test_build_refuses_a_context_over_the_limit_without_uploading(tmp_path, monkeypatch):
    monkeypatch.setattr(remote_backend, "MAX_CONTEXT_BYTES", 10)
    memory = silent_transport()

    with pytest.raises(BuildFailed, match="larger than"):
        await RemoteBackend(memory).build(context_folder(tmp_path / "ctx"), "Dockerfile", "img:1")
    assert memory.contexts == {}
    assert not memory.commands


@pytest.mark.asyncio
async def test_build_does_not_follow_a_link_out_of_the_context(tmp_path):
    outside = tmp_path / "secret.txt"
    outside.write_text("do not upload")
    folder = context_folder(tmp_path / "ctx")
    (folder / "leak").symlink_to(outside)
    memory = transport()
    uploaded = {}

    def handler(command):
        uploaded["data"] = memory.contexts[command.args["context_key"]]
        return Reply(id=command.id, ok=True)

    await call_with_worker(memory, handler, RemoteBackend(memory).build(folder, "Dockerfile", "img:1"))

    with tarfile.open(fileobj=io.BytesIO(uploaded["data"]), mode="r:gz") as archive:
        leak = archive.getmember("context/leak")
    assert leak.issym()
    assert b"do not upload" not in uploaded["data"]


@pytest.mark.asyncio
async def test_build_deletes_the_context_even_when_no_reply_comes(tmp_path):
    memory = silent_transport()

    with pytest.raises(BackendUnavailable):
        await RemoteBackend(memory).build(context_folder(tmp_path / "ctx"), "Dockerfile", "img:1")
    assert memory.contexts == {}


@pytest.mark.asyncio
@pytest.mark.parametrize("op", ["start", "finished", "stop", "remove_image"])
async def test_timeout_raises_backend_unavailable(op):
    backend = RemoteBackend(silent_transport())
    calls = {"start": lambda: backend.start(execution_spec()), "finished": lambda: backend.finished("ref"),
             "stop": lambda: backend.stop("ref"), "remove_image": lambda: backend.remove_image("img:1")}

    with pytest.raises(BackendUnavailable, match="did not answer"):
        await calls[op]()


CHEAP_CALLS = {"finished": lambda b: b.finished("ref"), "stop": lambda b: b.stop("ref"),
               "remove_image": lambda b: b.remove_image("img:1")}


@pytest.mark.asyncio
@pytest.mark.parametrize("op", sorted(CHEAP_CALLS))
async def test_cheap_commands_are_sent_three_times_before_giving_up(op):
    memory = silent_transport()

    with pytest.raises(BackendUnavailable, match="did not answer"):
        await CHEAP_CALLS[op](RemoteBackend(memory))

    assert [c.op for c in memory.commands] == [op] * 3
    assert len({c.id for c in memory.commands}) == 3  # each try is a new command with its own reply


@pytest.mark.asyncio
async def test_build_and_start_are_sent_only_once(tmp_path):
    memory = silent_transport()
    backend = RemoteBackend(memory)

    with pytest.raises(BackendUnavailable):
        await backend.build(context_folder(tmp_path / "ctx"), "Dockerfile", "img:1")
    with pytest.raises(BackendUnavailable):
        await backend.start(execution_spec())

    assert [c.op for c in memory.commands] == ["build", "start"]


@pytest.mark.asyncio
async def test_a_cheap_command_succeeds_on_a_later_try(monkeypatch):
    monkeypatch.setitem(WAITS, "finished", 0.02)
    memory = transport()
    sent = []

    async def worker():  # ignores the first command, answers the second
        while True:
            command = await memory.receive()
            if command is None:
                await asyncio.sleep(0.001)
                continue
            sent.append(command)
            if len(sent) == 2:
                await memory.put_reply(Reply(id=command.id, ok=True, value=True))

    task = asyncio.create_task(worker())
    try:
        assert await RemoteBackend(memory).finished("ref") is True
    finally:
        task.cancel()
    assert len(sent) == 2


@pytest.mark.asyncio
async def test_an_error_reply_is_not_retried():
    memory = transport()
    reply = lambda c: Reply(id=c.id, ok=False, error="BackendUnavailable", message="the Docker engine is down")

    with pytest.raises(BackendUnavailable, match="Docker engine is down"):
        _, worker = await call_with_worker(memory, reply, RemoteBackend(memory).stop("ref"))

    assert not memory.commands  # nothing was sent a second time


@pytest.mark.asyncio
async def test_each_try_expires_after_its_own_wait():
    memory = silent_transport()
    ticks = iter(NOW + timedelta(seconds=120 * n) for n in range(10))  # each try starts 120 s later
    backend = RemoteBackend(memory, clock=lambda: next(ticks))

    with pytest.raises(BackendUnavailable):
        await backend.stop("ref")

    assert [c.expires_at for c in memory.commands] == [
        NOW + timedelta(seconds=120 * n + WAITS["stop"]) for n in range(3)]


@pytest.mark.asyncio
async def test_start_accepts_the_ownership_arguments_the_runner_passes():
    # SandboxBenchmarkRunner calls backend.start(spec, diagnosis_id, worker_id) for every backend.
    memory = transport()

    ref, _ = await call_with_worker(memory, ok("garage-abc"),
                                    RemoteBackend(memory).start(execution_spec(), "diagnosis-1", "worker-1"))

    assert ref == "garage-abc"


@pytest.mark.asyncio
async def test_start_returns_the_worker_ref_and_sends_the_full_spec():
    memory = transport()
    spec = execution_spec()

    ref, worker = await call_with_worker(memory, ok("garage-abc"), RemoteBackend(memory).start(spec))

    assert ref == "garage-abc"
    sent = (await worker)[0]
    assert sent.op == "start"
    assert spec_from_args(sent.args) == spec


@pytest.mark.asyncio
async def test_start_failure_is_raised_again():
    memory = transport()

    with pytest.raises(StartFailed, match="seed command exited with 2"):
        await call_with_worker(
            memory, lambda c: Reply(id=c.id, ok=False, error="StartFailed", message="seed command exited with 2"),
            RemoteBackend(memory).start(execution_spec()))


@pytest.mark.asyncio
async def test_finished_relays_a_stored_report_before_asking_the_worker():
    memory = transport()
    relay = Relay()
    backend = RemoteBackend(memory, relay=relay)
    spec = execution_spec()
    await call_with_worker(memory, ok("garage-abc"), backend.start(spec))
    await memory.put_results(str(spec.execution_id), b'{"runs": []}', "tok")

    assert await backend.finished("garage-abc") is True
    assert relay.calls == [(RESULTS_URL, b'{"runs": []}', "tok")]
    assert not memory.commands


@pytest.mark.asyncio
@pytest.mark.parametrize("value", [True, False])
async def test_finished_asks_the_worker_when_no_report_is_stored(value):
    memory = transport()
    relay = Relay()
    backend = RemoteBackend(memory, relay=relay)
    await call_with_worker(memory, ok("garage-abc"), backend.start(execution_spec()))

    result, worker = await call_with_worker(memory, ok(value), backend.finished("garage-abc"))

    assert result is value
    assert [command.op for command in await worker] == ["finished"]
    assert (await worker)[0].args == {"ref": "garage-abc"}
    assert relay.calls == []


@pytest.mark.asyncio
async def test_finished_relays_a_report_stored_while_the_worker_was_asked():
    """The harness reports and exits during the round trip: the worker says finished, and the report is in storage.

    Without collecting it then, the runner rereads the database, finds no report and records the sandbox as
    stopped without reporting, while the report sits in storage (seen on the real queue, whose round trip is seconds).
    """
    memory = transport()
    relay = Relay()
    backend = RemoteBackend(memory, relay=relay)
    spec = execution_spec()
    await call_with_worker(memory, ok("garage-abc"), backend.start(spec))

    def harness_reports_then_exits(command):
        memory.results[str(spec.execution_id)] = (b'{"runs": []}', "tok")
        return Reply(id=command.id, ok=True, value=True)

    result, _ = await call_with_worker(memory, harness_reports_then_exits, backend.finished("garage-abc"))

    assert result is True
    assert relay.calls == [(RESULTS_URL, b'{"runs": []}', "tok")]
    assert str(spec.execution_id) not in memory.results


@pytest.mark.asyncio
async def test_relay_server_error_is_backend_unavailable_and_keeps_the_report():
    memory = transport()
    backend = RemoteBackend(memory, relay=Relay(status=503))
    spec = execution_spec()
    await call_with_worker(memory, ok("garage-abc"), backend.start(spec))
    await memory.put_results(str(spec.execution_id), b'{"runs": []}', "tok")

    with pytest.raises(BackendUnavailable):
        await backend.finished("garage-abc")
    assert memory.results[str(spec.execution_id)] == (b'{"runs": []}', "tok")


@pytest.mark.asyncio
async def test_unreachable_results_endpoint_keeps_the_report():
    async def unreachable(url, body, token):
        raise BackendUnavailable("the results endpoint could not be reached")

    memory = transport()
    backend = RemoteBackend(memory, relay=unreachable)
    spec = execution_spec()
    await call_with_worker(memory, ok("garage-abc"), backend.start(spec))
    await memory.put_results(str(spec.execution_id), b'{"runs": []}', "tok")

    with pytest.raises(BackendUnavailable):
        await backend.finished("garage-abc")
    assert memory.results[str(spec.execution_id)] == (b'{"runs": []}', "tok")


@pytest.mark.asyncio
async def test_relay_refusal_still_counts_as_finished():
    """A 4xx (an expired or already reported execution) is the runner's to judge from the database."""
    memory = transport()
    backend = RemoteBackend(memory, relay=Relay(status=409))
    spec = execution_spec()
    await call_with_worker(memory, ok("garage-abc"), backend.start(spec))
    await memory.put_results(str(spec.execution_id), b"{}", "tok")

    assert await backend.finished("garage-abc") is True


@pytest.mark.asyncio
async def test_stop_and_remove_image_send_their_commands():
    memory = transport()
    backend = RemoteBackend(memory)

    _, stop_worker = await call_with_worker(memory, ok(), backend.stop("garage-abc"))
    _, remove_worker = await call_with_worker(memory, ok(), backend.remove_image("img:1"))

    stop, = await stop_worker
    remove, = await remove_worker
    assert (stop.op, stop.args) == ("stop", {"ref": "garage-abc"})
    assert (remove.op, remove.args) == ("remove_image", {"image": "img:1"})


@pytest.mark.asyncio
@pytest.mark.parametrize("op, call", [
    ("stop", lambda backend: backend.stop("r")),
    ("remove_image", lambda backend: backend.remove_image("i")),
    ("start", lambda backend: backend.start(execution_spec())),
])
async def test_commands_expire_after_their_wait(op, call):
    memory = transport()
    backend = RemoteBackend(memory, clock=lambda: NOW)

    _, worker = await call_with_worker(memory, ok("ref"), call(backend))

    command, = await worker
    assert command.expires_at == NOW + timedelta(seconds=WAITS[op])


def test_waits_match_the_plan():
    assert WAITS == {"build": 900, "start": 1500, "finished": 120, "stop": 120, "remove_image": 120}
