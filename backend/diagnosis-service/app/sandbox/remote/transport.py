"""How commands, replies, build folders and harness reports travel between the diagnosis service and the worker.

The diagnosis side sends commands and waits for replies; the worker receives commands, puts replies and stores
the harness's reports. A reply or a report is removed when it is read. A command is different: the worker keeps it
(hidden from other receives) while it handles it, renews that claim while the work goes on, and completes it once
its reply is stored. If the worker dies first the claim runs out and the command is handed out again, so a command
is never lost to a crash; a handled-twice command only costs a repeat of an operation that cleans up first (a
restarted worker removes every sandbox before it takes commands). MemoryTransport does this in one process, for tests.
"""

import asyncio
import logging
import math
import re
from collections import deque
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Protocol

from azure.core.exceptions import HttpResponseError, ResourceExistsError, ResourceNotFoundError
from azure.storage.blob import BlobServiceClient
from azure.storage.queue import QueueServiceClient

from app.sandbox.remote.protocol import Command, Reply

logger = logging.getLogger(__name__)

DEFAULT_POLL_SECONDS = 1.0


class SandboxTransport(Protocol):
    async def send(self, command: Command) -> None:
        """Queue a command for the worker."""

    async def receive(self) -> Command | None:
        """The next command, or None when there is none. It stays claimed until complete() or its claim runs out."""

    async def renew(self, command_id: str) -> None:
        """Keep the claim on a command that is still being handled."""

    async def complete(self, command_id: str) -> None:
        """The command's reply is stored: remove it for good."""

    async def put_reply(self, reply: Reply) -> None:
        """Store the worker's answer to one command."""

    async def wait_reply(self, command_id: str, timeout_seconds: float) -> Reply | None:
        """The answer to a command, removed once read, or None if none came within the timeout."""

    async def put_context(self, key: str, data: bytes) -> None:
        """Store a build folder (a .tar.gz) for the worker."""

    async def take_context(self, key: str) -> bytes:
        """A stored build folder; raises KeyError when there is none."""

    async def delete_context(self, key: str) -> None:
        """Remove a build folder; safe when it is already gone."""

    async def put_results(self, execution_id: str, body: bytes, token: str) -> None:
        """Store a harness's report with the token it presented."""

    async def take_results(self, execution_id: str) -> tuple[bytes, str] | None:
        """A stored report and its token, removed once read, or None."""


class MemoryTransport:
    """SandboxTransport in one process, for tests."""

    def __init__(self, *, sleep: Callable[[float], Awaitable[None]] | None = asyncio.sleep,
                 poll_seconds: float = DEFAULT_POLL_SECONDS) -> None:
        self.sleep = sleep
        self.poll_seconds = poll_seconds
        self.commands: deque[Command] = deque()
        self.inflight: dict[str, Command] = {}  # received and not yet completed
        self.renewed: list[str] = []
        self.replies: dict[str, Reply] = {}
        self.contexts: dict[str, bytes] = {}
        self.results: dict[str, tuple[bytes, str]] = {}

    async def send(self, command: Command) -> None:
        self.commands.append(command)

    async def receive(self) -> Command | None:
        if not self.commands:
            return None
        command = self.commands.popleft()
        self.inflight[command.id] = command
        return command

    async def renew(self, command_id: str) -> None:
        self.renewed.append(command_id)

    async def complete(self, command_id: str) -> None:
        self.inflight.pop(command_id, None)

    def redeliver(self) -> None:
        """Hand every claimed command out again, as when the worker that held them died."""
        self.commands.extendleft(reversed(list(self.inflight.values())))
        self.inflight.clear()

    async def put_reply(self, reply: Reply) -> None:
        self.replies[reply.id] = reply

    async def wait_reply(self, command_id: str, timeout_seconds: float) -> Reply | None:
        polls = max(1, math.ceil(timeout_seconds / self.poll_seconds))
        for poll in range(polls + 1):
            if command_id in self.replies:
                return self.replies.pop(command_id)
            if poll < polls:
                await self.sleep(self.poll_seconds)
        return None

    async def put_context(self, key: str, data: bytes) -> None:
        self.contexts[key] = data

    async def take_context(self, key: str) -> bytes:
        return self.contexts[key]

    async def delete_context(self, key: str) -> None:
        self.contexts.pop(key, None)

    async def put_results(self, execution_id: str, body: bytes, token: str) -> None:
        self.results[execution_id] = (body, token)

    async def take_results(self, execution_id: str) -> tuple[bytes, str] | None:
        return self.results.pop(execution_id, None)


# --- Azure Storage ---------------------------------------------------------------------------------------------

MAX_MESSAGE_BYTES = 60_000  # a queue message holds 64 KiB; commands and replies are small JSON documents
CLAIM_SECONDS = 60  # a received command stays hidden this long unless renewed (the worker renews every 20 s)
MAX_DELIVERIES = 3  # a command that has been handed out this many times and still comes back is dropped
REPLY_POLL_CLAIM_SECONDS = 30
_QUEUE_ID = re.compile(r"[a-z0-9]{1,32}")


@dataclass(frozen=True)
class StorageNames:
    commands: str = "sandbox-commands"
    reply_prefix: str = "sandbox-reply-"
    contexts: str = "sandbox-contexts"
    results: str = "sandbox-results"

    @classmethod
    def with_prefix(cls, prefix: str) -> "StorageNames":
        """The same names behind a prefix, so tests can use a private set."""
        defaults = cls()
        return cls(prefix + defaults.commands, prefix + defaults.reply_prefix, prefix + defaults.contexts,
                   prefix + defaults.results)


def service_urls(account_url: str) -> tuple[str, str]:
    """(queue URL, blob URL) from either one's account URL, e.g. https://name.blob.core.windows.net."""
    url = account_url.strip().rstrip("/")
    if ".blob." in url:
        return url.replace(".blob.", ".queue.", 1), url
    if ".queue." in url:
        return url, url.replace(".queue.", ".blob.", 1)
    raise ValueError("the storage account URL must look like https://<account>.blob.core.windows.net")


class AzureStorageTransport:
    """SandboxTransport on an Azure Storage account (or Azurite).

    Commands go through one queue. Each command gets a reply queue of its own, created before the command is sent
    and removed once its reply was read or given up on, so several diagnosis-service instances never see each
    other's replies. Build folders and harness reports are blobs (a report can be larger than a queue message).
    The blocking Azure client runs in worker threads.
    """

    def __init__(self, queues: QueueServiceClient, blobs: BlobServiceClient, *, names: StorageNames = StorageNames(),
                 visibility_seconds: int = CLAIM_SECONDS, poll_seconds: float = DEFAULT_POLL_SECONDS,
                 max_deliveries: int = MAX_DELIVERIES) -> None:
        self._queues, self._blobs, self.names = queues, blobs, names
        self.visibility_seconds, self.poll_seconds = visibility_seconds, poll_seconds
        self.max_deliveries = max_deliveries
        self._commands = queues.get_queue_client(names.commands)
        self._claims: dict[str, tuple[str, str]] = {}  # command id -> (message id, pop receipt)

    @classmethod
    def from_account_url(cls, account_url: str, identity=None, **options) -> "AzureStorageTransport":
        """The Azure way: sign in as the machine's identity (managed identity, or `az login` on a laptop)."""
        if identity is None:
            from azure.identity import DefaultAzureCredential
            identity = DefaultAzureCredential()
        queue_url, blob_url = service_urls(account_url)
        transport = cls(QueueServiceClient(queue_url, credential=identity),
                        BlobServiceClient(blob_url, credential=identity), **options)
        transport._ensure_resources()
        return transport

    @classmethod
    def from_connection_string(cls, text: str, **options) -> "AzureStorageTransport":
        """For Azurite and local use only: real accounts have their keys switched off."""
        transport = cls(QueueServiceClient.from_connection_string(text), BlobServiceClient.from_connection_string(text),
                        **options)
        transport._ensure_resources()
        return transport

    def _ensure_resources(self) -> None:
        """Create the queue and containers when missing (Terraform normally has); a refusal is only a warning."""
        targets = [(self._queues.create_queue, self.names.commands),
                   (self._blobs.create_container, self.names.contexts),
                   (self._blobs.create_container, self.names.results)]
        for create, name in targets:
            try:
                create(name)
            except ResourceExistsError:
                pass
            except HttpResponseError as error:
                logger.warning("Could not create %s (%s); it must already exist", name, error.status_code)

    def delete_everything(self) -> None:
        """Remove this transport's queue, containers and reply queues (tests, and clearing a local setup)."""
        for queue in self._queues.list_queues(name_starts_with=self.names.reply_prefix):
            self._queues.delete_queue(queue.name)
        for action, name in ((self._queues.delete_queue, self.names.commands),
                             (self._blobs.delete_container, self.names.contexts),
                             (self._blobs.delete_container, self.names.results)):
            try:
                action(name)
            except ResourceNotFoundError:
                pass

    # commands ------------------------------------------------------------------------------------

    def _reply_queue(self, command_id: str) -> str:
        if not _QUEUE_ID.fullmatch(command_id):
            raise ValueError("a command id must be 1 to 32 lowercase letters and digits to name its reply queue")
        return self.names.reply_prefix + command_id

    def reply_queue_exists(self, command_id: str) -> bool:
        name = self._reply_queue(command_id)
        return any(queue.name == name for queue in self._queues.list_queues(name_starts_with=name))

    async def send(self, command: Command) -> None:
        text = command.to_json()
        if len(text.encode()) > MAX_MESSAGE_BYTES:
            raise ValueError(f"the {command.op} command is too large for a queue message")
        reply_queue = self._reply_queue(command.id)

        def send() -> None:
            try:
                self._queues.create_queue(reply_queue)
            except ResourceExistsError:
                pass
            self._commands.send_message(text)

        await asyncio.to_thread(send)

    async def receive(self) -> Command | None:
        return await asyncio.to_thread(self._receive)

    def _receive(self) -> Command | None:
        while True:
            messages = list(self._commands.receive_messages(max_messages=1, visibility_timeout=self.visibility_seconds))
            if not messages:
                return None
            message = messages[0]
            if message.dequeue_count > self.max_deliveries:
                logger.error("Dropped a command message handed out %d times", message.dequeue_count)
            else:
                try:
                    command = Command.from_json(message.content)
                except ValueError:
                    logger.error("Dropped a message that is not a command")
                else:
                    self._claims[command.id] = (message.id, message.pop_receipt)
                    return command
            self._commands.delete_message(message.id, message.pop_receipt)

    async def renew(self, command_id: str) -> None:
        def renew() -> None:
            message_id, receipt = self._claims[command_id]
            updated = self._commands.update_message(message_id, receipt, visibility_timeout=self.visibility_seconds)
            self._claims[command_id] = (message_id, updated.pop_receipt)

        await asyncio.to_thread(renew)

    async def complete(self, command_id: str) -> None:
        claim = self._claims.pop(command_id, None)
        if claim is None:
            return

        def complete() -> None:
            try:
                self._commands.delete_message(*claim)
            except HttpResponseError as error:  # the claim ran out and the command went to someone else
                logger.warning("Command %s was no longer claimed when it was completed (%s)", command_id,
                               error.status_code)

        await asyncio.to_thread(complete)

    # replies -------------------------------------------------------------------------------------

    async def put_reply(self, reply: Reply) -> None:
        def put() -> None:
            try:
                self._queues.get_queue_client(self._reply_queue(reply.id)).send_message(reply.to_json())
            except ResourceNotFoundError:
                logger.info("Nobody is waiting for the reply to %s any more", reply.id)

        await asyncio.to_thread(put)

    async def wait_reply(self, command_id: str, timeout_seconds: float) -> Reply | None:
        name = self._reply_queue(command_id)
        queue = self._queues.get_queue_client(name)
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout_seconds

        def poll() -> Reply | None:
            messages = list(queue.receive_messages(max_messages=1, visibility_timeout=REPLY_POLL_CLAIM_SECONDS))
            if not messages:
                return None
            queue.delete_message(messages[0].id, messages[0].pop_receipt)
            return Reply.from_json(messages[0].content)

        try:
            while True:
                try:
                    reply = await asyncio.to_thread(poll)
                except ResourceNotFoundError:
                    return None
                if reply is not None:
                    return reply
                if loop.time() >= deadline:
                    return None
                await asyncio.sleep(self.poll_seconds)
        finally:
            await asyncio.to_thread(self._delete_queue_quietly, name)

    def _delete_queue_quietly(self, name: str) -> None:
        try:
            self._queues.delete_queue(name)
        except ResourceNotFoundError:
            pass

    # build folders and reports -------------------------------------------------------------------

    async def put_context(self, key: str, data: bytes) -> None:
        container = self._blobs.get_container_client(self.names.contexts)
        await asyncio.to_thread(container.upload_blob, key, data, overwrite=True)

    async def take_context(self, key: str) -> bytes:
        container = self._blobs.get_container_client(self.names.contexts)
        try:
            return await asyncio.to_thread(lambda: container.download_blob(key).readall())
        except ResourceNotFoundError:
            raise KeyError(key) from None

    async def delete_context(self, key: str) -> None:
        container = self._blobs.get_container_client(self.names.contexts)
        try:
            await asyncio.to_thread(container.delete_blob, key)
        except ResourceNotFoundError:
            pass

    async def put_results(self, execution_id: str, body: bytes, token: str) -> None:
        container = self._blobs.get_container_client(self.names.results)
        await asyncio.to_thread(container.upload_blob, execution_id, body, overwrite=True, metadata={"token": token})

    async def take_results(self, execution_id: str) -> tuple[bytes, str] | None:
        container = self._blobs.get_container_client(self.names.results)

        def take() -> tuple[bytes, str] | None:
            try:
                download = container.download_blob(execution_id)
                body, saved = download.readall(), download.properties.metadata.get("token", "")
                container.delete_blob(execution_id)
            except ResourceNotFoundError:
                return None
            return body, saved

        return await asyncio.to_thread(take)
