"""The messages between the diagnosis service and the sandbox worker, and the in-memory transport used in tests."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.sandbox.errors import BackendUnavailable, BuildFailed, StartFailed
from app.sandbox.remote.protocol import Command, Reply, spec_from_args, spec_to_args
from app.sandbox.remote.transport import MemoryTransport
from app.sandbox.runner import ExecutionSpec

WHEN = datetime(2026, 11, 11, 12, 0, tzinfo=timezone.utc)


async def no_sleep(_: float) -> None:
    return None


def execution_spec() -> ExecutionSpec:
    return ExecutionSpec(
        execution_id=uuid4(), variant_id="sandboxA", image="garage-sandbox/abc-sandboxa:1234",
        target={"repositoryId": "r1", "port": 8000, "healthPath": "/health",
                "requests": [{"method": "GET", "path": "/orders"}], "env": {"MODE": "test"}},
        seeds=[0, 1, 2], duration_seconds=60, virtual_users=10, metrics=["latencyP95"],
        gate=[{"method": "GET", "path": "/orders", "status": 200}],
        results_url="http://diagnosis-service:8080/internal/v1/sandbox-executions/x/results",
        timeout_seconds=525, token="secret-token",
    )


def test_command_round_trips():
    command = Command(id="c1", op="build", args={"image": "i", "dockerfile": "Dockerfile"}, expires_at=WHEN)

    assert Command.from_json(command.to_json()) == command


@pytest.mark.parametrize("op", ["", "delete_everything", "BUILD"])
def test_command_rejects_unknown_op(op):
    with pytest.raises(ValueError):
        Command(id="c1", op=op, args={}, expires_at=WHEN)


@pytest.mark.parametrize("text", ["not json", "[]", '{"id": "c1"}',
                                  '{"id": "c1", "op": "stop", "args": {}, "expires_at": "yesterday"}'])
def test_command_rejects_malformed_json(text):
    with pytest.raises(ValueError):
        Command.from_json(text)


def test_command_rejects_a_time_without_a_zone():
    with pytest.raises(ValueError):
        Command(id="c1", op="stop", args={}, expires_at=datetime(2026, 11, 11, 12, 0))


def test_reply_round_trips():
    reply = Reply(id="c1", ok=False, error="StartFailed", message="seed exited with 1")

    assert Reply.from_json(reply.to_json()) == reply


@pytest.mark.parametrize("name, error", [("BuildFailed", BuildFailed), ("StartFailed", StartFailed),
                                         ("BackendUnavailable", BackendUnavailable)])
def test_reply_raise_for_error_maps_each_error_class(name, error):
    with pytest.raises(error, match="the reason"):
        Reply(id="c1", ok=False, error=name, message="the reason").raise_for_error()


def test_ok_reply_raises_nothing():
    Reply(id="c1", ok=True, value="garage-abc").raise_for_error()


def test_reply_rejects_an_unknown_error_name():
    with pytest.raises(ValueError):
        Reply(id="c1", ok=False, error="SystemExit", message="x")


def test_execution_spec_round_trips_including_token():
    spec = execution_spec()

    assert spec_from_args(spec_to_args(spec)) == spec
    assert spec_to_args(spec)["token"] == "secret-token"


@pytest.mark.asyncio
async def test_memory_transport_delivers_commands_in_order_and_once():
    transport = MemoryTransport(sleep=no_sleep)
    first = Command(id="c1", op="stop", args={}, expires_at=WHEN)
    second = Command(id="c2", op="stop", args={}, expires_at=WHEN + timedelta(seconds=1))

    await transport.send(first)
    await transport.send(second)

    assert await transport.receive() == first
    assert await transport.receive() == second
    assert await transport.receive() is None


@pytest.mark.asyncio
async def test_memory_transport_reply_is_read_once():
    transport = MemoryTransport(sleep=no_sleep)
    await transport.put_reply(Reply(id="c1", ok=True, value=True))

    assert (await transport.wait_reply("c1", timeout_seconds=1)).value is True
    assert await transport.wait_reply("c1", timeout_seconds=1) is None


@pytest.mark.asyncio
async def test_memory_transport_waits_for_a_reply_that_arrives_later():
    transport = MemoryTransport(sleep=None)
    calls = 0

    async def reply_on_second_poll(_: float) -> None:
        nonlocal calls
        calls += 1
        if calls == 2:
            await transport.put_reply(Reply(id="c1", ok=True))

    transport.sleep = reply_on_second_poll

    assert (await transport.wait_reply("c1", timeout_seconds=10)).ok is True


@pytest.mark.asyncio
async def test_memory_transport_results_are_taken_once():
    transport = MemoryTransport(sleep=no_sleep)
    await transport.put_results("e1", b'{"runs": []}', "secret-token")

    assert await transport.take_results("e1") == (b'{"runs": []}', "secret-token")
    assert await transport.take_results("e1") is None


@pytest.mark.asyncio
async def test_memory_transport_contexts_are_taken_and_deleted():
    transport = MemoryTransport(sleep=no_sleep)
    await transport.put_context("k1", b"tar bytes")

    assert await transport.take_context("k1") == b"tar bytes"
    await transport.delete_context("k1")
    with pytest.raises(KeyError):
        await transport.take_context("k1")


@pytest.mark.asyncio
async def test_memory_transport_keeps_a_received_command_until_it_is_completed():
    transport = MemoryTransport()
    command = Command(id="c1", op="stop", args={"ref": "r"}, expires_at=datetime(2026, 11, 14, tzinfo=timezone.utc))
    await transport.send(command)

    assert await transport.receive() == command
    assert await transport.receive() is None  # in flight: not handed out again while it is being handled
    assert transport.inflight == {"c1": command}

    transport.redeliver()  # its time to finish ran out (the worker died): it is handed out again
    assert await transport.receive() == command

    await transport.renew("c1")
    await transport.complete("c1")
    assert transport.inflight == {} and transport.renewed == ["c1"]
    transport.redeliver()
    assert await transport.receive() is None  # a completed command never comes back
