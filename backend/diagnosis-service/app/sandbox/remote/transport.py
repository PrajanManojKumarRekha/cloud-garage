"""How commands, replies, build folders and harness reports travel between the diagnosis service and the worker.

The diagnosis side sends commands and waits for replies; the worker receives commands, puts replies and stores
the harness's reports. Every read that consumes something (a command, a reply, a report) removes it, so nothing
is handled twice. MemoryTransport does this in one process, for tests.
"""

import asyncio
import math
from collections import deque
from collections.abc import Awaitable, Callable
from typing import Protocol

from app.sandbox.remote.protocol import Command, Reply

DEFAULT_POLL_SECONDS = 1.0


class SandboxTransport(Protocol):
    async def send(self, command: Command) -> None:
        """Queue a command for the worker."""

    async def receive(self) -> Command | None:
        """The next command, removed from the queue, or None when there is none."""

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
        self.replies: dict[str, Reply] = {}
        self.contexts: dict[str, bytes] = {}
        self.results: dict[str, tuple[bytes, str]] = {}

    async def send(self, command: Command) -> None:
        self.commands.append(command)

    async def receive(self) -> Command | None:
        return self.commands.popleft() if self.commands else None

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
