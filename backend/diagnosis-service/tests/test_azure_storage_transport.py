"""AzureStorageTransport against Azurite (the Azure Storage emulator).

azurite marker: set SANDBOX_TEST_AZURITE to an Azurite connection string (for a default local Azurite,
UseDevelopmentStorage=true) after starting it:
  docker run -d -p 127.0.0.1:10000-10001:10000-10001 mcr.microsoft.com/azure-storage/azurite \
    azurite --blobHost 0.0.0.0 --queueHost 0.0.0.0 --skipApiVersionCheck
Each test works in its own, freshly named queue and containers, removed afterwards. The account-URL test needs
no emulator.
"""

import asyncio
import os
import socket
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.sandbox.remote.protocol import Command, Reply
from app.sandbox.remote.transport import (
    MAX_MESSAGE_BYTES, AzureStorageTransport, StorageNames, service_urls,
)

WHEN = datetime(2099, 1, 1, tzinfo=timezone.utc)
REAL_CONNECT, REAL_CONNECT_EX = socket.socket.connect, socket.socket.connect_ex  # before conftest blocks them


def command(op: str = "stop", **args) -> Command:
    return Command(id=uuid4().hex, op=op, args=args or {"ref": "garage-1"}, expires_at=WHEN)


@pytest.fixture
def azure(monkeypatch):
    connection = os.environ.get("SANDBOX_TEST_AZURITE")
    if not connection:
        pytest.skip("Set SANDBOX_TEST_AZURITE to an Azurite connection string")
    monkeypatch.setattr(socket.socket, "connect", REAL_CONNECT)
    monkeypatch.setattr(socket.socket, "connect_ex", REAL_CONNECT_EX)
    names = StorageNames.with_prefix(f"t{uuid4().hex[:8]}-")
    transport = AzureStorageTransport.from_connection_string(connection, names=names, visibility_seconds=1,
                                                             poll_seconds=0.05, max_deliveries=3)
    yield transport
    transport.delete_everything()


pytestmark = pytest.mark.azurite


@pytest.mark.asyncio
async def test_a_command_goes_through_the_queue_and_is_gone_once_completed(azure):
    sent = command()
    await azure.send(sent)

    received = await azure.receive()

    assert received == sent
    await azure.complete(sent.id)
    await asyncio.sleep(1.5)
    assert await azure.receive() is None


@pytest.mark.asyncio
async def test_a_claimed_command_is_hidden_and_comes_back_when_its_claim_runs_out(azure):
    sent = command()
    await azure.send(sent)
    assert await azure.receive() == sent

    assert await azure.receive() is None  # claimed
    await asyncio.sleep(1.5)  # the worker died: nobody renewed
    assert await azure.receive() == sent


@pytest.mark.asyncio
async def test_renewing_keeps_a_command_claimed(azure):
    sent = command()
    await azure.send(sent)
    await azure.receive()

    for _ in range(4):  # 2 s in all, twice the claim time
        await asyncio.sleep(0.5)
        await azure.renew(sent.id)

    assert await azure.receive() is None
    await azure.complete(sent.id)


@pytest.mark.asyncio
async def test_completing_after_the_claim_was_lost_is_harmless(azure):
    sent = command()
    await azure.send(sent)
    await azure.receive()
    await asyncio.sleep(1.5)
    assert await azure.receive() == sent  # handed out again, under a new claim

    await azure.complete(sent.id)  # the claim in hand is the new one: fine
    await azure.complete(sent.id)  # nothing left to remove: still fine


@pytest.mark.asyncio
async def test_a_command_handed_out_too_many_times_is_dropped(azure):
    sent = command()
    await azure.send(sent)
    for _ in range(3):  # max_deliveries
        assert await azure.receive() == sent
        await asyncio.sleep(1.5)

    assert await azure.receive() is None  # the fourth delivery is refused and the message deleted
    await asyncio.sleep(1.5)
    assert await azure.receive() is None


@pytest.mark.asyncio
async def test_an_unreadable_message_is_removed_not_retried_forever(azure):
    azure._commands.send_message("this is not a command")
    good = command()
    await azure.send(good)

    assert await azure.receive() == good  # the bad one was skipped (and deleted) on the way


@pytest.mark.asyncio
async def test_a_reply_travels_in_a_queue_of_its_own_that_is_removed_after_reading(azure):
    sent = command()
    await azure.send(sent)
    assert azure.reply_queue_exists(sent.id)

    await azure.put_reply(Reply(id=sent.id, ok=True, value=True))
    reply = await azure.wait_reply(sent.id, 5)

    assert reply == Reply(id=sent.id, ok=True, value=True)
    assert not azure.reply_queue_exists(sent.id)


@pytest.mark.asyncio
async def test_wait_reply_returns_a_reply_that_arrives_while_it_waits(azure):
    sent = command()
    await azure.send(sent)

    async def late():
        await asyncio.sleep(0.4)
        await azure.put_reply(Reply(id=sent.id, ok=False, error="BuildFailed", message="no"))

    task = asyncio.create_task(late())
    reply = await azure.wait_reply(sent.id, 5)
    await task

    assert (reply.ok, reply.error) == (False, "BuildFailed")


@pytest.mark.asyncio
async def test_wait_reply_gives_up_with_none_and_removes_the_reply_queue(azure):
    sent = command()
    await azure.send(sent)

    assert await azure.wait_reply(sent.id, 0.3) is None
    assert not azure.reply_queue_exists(sent.id)


@pytest.mark.asyncio
async def test_a_late_reply_to_a_command_nobody_waits_for_is_ignored(azure):
    sent = command()
    await azure.send(sent)
    await azure.wait_reply(sent.id, 0.1)  # gives up, removing the reply queue

    await azure.put_reply(Reply(id=sent.id, ok=True))  # must not raise, and must not recreate the queue
    assert not azure.reply_queue_exists(sent.id)


@pytest.mark.asyncio
async def test_a_command_too_big_for_a_queue_message_is_refused_before_anything_is_stored(azure):
    big = command("start", blob="x" * MAX_MESSAGE_BYTES)

    with pytest.raises(ValueError, match="too large"):
        await azure.send(big)

    assert not azure.reply_queue_exists(big.id)
    assert await azure.receive() is None


@pytest.mark.asyncio
async def test_a_command_id_that_cannot_name_a_queue_is_refused(azure):
    with pytest.raises(ValueError, match="id"):
        await azure.send(Command(id="Not Allowed!", op="stop", args={}, expires_at=WHEN))


@pytest.mark.asyncio
async def test_build_folders_are_stored_taken_and_deleted(azure):
    await azure.put_context("a.tar.gz", b"\x1f\x8bdata")

    assert await azure.take_context("a.tar.gz") == b"\x1f\x8bdata"
    await azure.delete_context("a.tar.gz")
    await azure.delete_context("a.tar.gz")  # already gone: fine
    with pytest.raises(KeyError):
        await azure.take_context("a.tar.gz")


@pytest.mark.asyncio
async def test_a_report_is_stored_with_its_token_and_taken_once(azure):
    execution_id = str(uuid4())
    await azure.put_results(execution_id, b'{"results": []}', "tok-en_1")

    assert await azure.take_results(execution_id) == (b'{"results": []}', "tok-en_1")
    assert await azure.take_results(execution_id) is None


@pytest.mark.asyncio
async def test_a_report_can_be_as_large_as_the_receiver_allows(azure):
    execution_id = str(uuid4())
    body = b"x" * (1024 * 1024)  # blobs hold far more than the receiver lets a harness send
    await azure.put_results(execution_id, body, "tok")

    assert await azure.take_results(execution_id) == (body, "tok")


def test_storage_urls_are_derived_from_the_account_url():
    assert service_urls("https://garagesandbox.blob.core.windows.net") == (
        "https://garagesandbox.queue.core.windows.net", "https://garagesandbox.blob.core.windows.net")
    assert service_urls("https://garagesandbox.queue.core.windows.net/") == (
        "https://garagesandbox.queue.core.windows.net", "https://garagesandbox.blob.core.windows.net")
    with pytest.raises(ValueError, match="blob"):
        service_urls("https://example.com")

