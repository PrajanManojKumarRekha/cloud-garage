"""The sandbox backend for a worker on another machine (the Azure sandbox VM).

Each SandboxBackend call is sent as a command and answered by the worker, which runs it on its own Docker engine.
A build sends the variant's folder along as a .tar.gz, packed under one top folder ("context/") so the worker
unpacks it to the same shape. Waiting too long for a reply raises BackendUnavailable, which the runner turns into
a retryable SandboxUnavailable: a worker that is switched off delays a diagnosis instead of failing it.

The harness on the worker cannot reach this service, so the worker keeps its report. finished() hands a kept
report to this service's own results endpoint (the same one the Docker backend's harness calls), so checking and
storing a report happens in one place for both backends.
"""

import asyncio
import io
import logging
import os
import tarfile
import uuid
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from pathlib import Path

import httpx

from app.sandbox.archive import ArchiveLimits
from app.sandbox.errors import BackendUnavailable, BuildFailed
from app.sandbox.remote.protocol import Command, spec_to_args
from app.sandbox.remote.transport import SandboxTransport
from app.sandbox.runner import ExecutionSpec
from app.spec.locking import utc_now

# Seconds to wait for each reply: a build may download base images; a start pulls dependencies and runs the seed
# and test commands (up to 600 s each).
WAITS = {"build": 900, "start": 1500, "finished": 120, "stop": 120, "remove_image": 120}
# Calls that are cheap and safe to repeat are sent again, as a new command, when no reply comes: a worker that
# was only busy or briefly unreachable then does not cost a finished measurement. build and start are sent once:
# a slow build would be built twice, and a slow start could start a second sandbox; the job's own retry covers them.
TRIES = {"finished": 3, "stop": 3, "remove_image": 3}
MAX_CONTEXT_BYTES = ArchiveLimits().max_extracted_bytes
CONTEXT_FOLDER = "context"
RELAY_TIMEOUT_SECONDS = 30.0
logger = logging.getLogger(__name__)

Relay = Callable[[str, bytes, str], Awaitable[int]]


async def post_report(url: str, body: bytes, token: str) -> int:
    """Hand a harness's report to this service's results endpoint; returns the HTTP status."""
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=RELAY_TIMEOUT_SECONDS) as client:
            response = await client.post(url, content=body, headers=headers)
    except httpx.RequestError as error:
        raise BackendUnavailable("the results endpoint could not be reached") from error
    return response.status_code


def _folder_size(folder: Path) -> int:
    """Bytes in the regular files under `folder`; links are not followed."""
    total = 0
    for root, _, files in os.walk(folder, followlinks=False):
        for name in files:
            path = Path(root) / name
            if not path.is_symlink():
                total += path.lstat().st_size
    return total


def _pack(folder: Path) -> bytes:
    if _folder_size(folder) > MAX_CONTEXT_BYTES:
        raise BuildFailed(f"the build folder is larger than {MAX_CONTEXT_BYTES // (1024 * 1024)} MB")
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        archive.add(folder, arcname=CONTEXT_FOLDER)  # links are stored as links, never followed
    return buffer.getvalue()


class RemoteBackend:
    """SandboxBackend that sends every call to the sandbox worker through `transport`."""

    def __init__(self, transport: SandboxTransport, *, relay: Relay = post_report,
                 clock: Callable[[], datetime] = utc_now) -> None:
        self.transport = transport
        self.relay = relay
        self.clock = clock
        self._executions: dict[str, tuple[str, str]] = {}  # ref -> (execution id, results URL)

    async def _call(self, op: str, args: dict) -> object:
        wait = WAITS[op]
        tries = TRIES.get(op, 1)
        for attempt in range(1, tries + 1):
            command = Command(id=uuid.uuid4().hex, op=op, args=args,
                              expires_at=self.clock() + timedelta(seconds=wait))
            await self.transport.send(command)
            reply = await self.transport.wait_reply(command.id, wait)
            if reply is not None:
                reply.raise_for_error()  # an error the worker reported is final: asking again would repeat it
                return reply.value
            logger.warning("No answer to %s within %s s (try %d of %d)", op, wait, attempt, tries)
        raise BackendUnavailable(f"the sandbox worker did not answer {op} within {wait} s"
                                 + (f" after {tries} tries" if tries > 1 else ""))

    async def build(self, context_dir: Path, dockerfile: str, image: str) -> None:
        data = await asyncio.to_thread(_pack, context_dir)
        key = f"{uuid.uuid4().hex}.tar.gz"
        await self.transport.put_context(key, data)
        try:
            await self._call("build", {"context_key": key, "dockerfile": dockerfile, "image": image})
        finally:
            await self.transport.delete_context(key)

    async def start(self, spec: ExecutionSpec, diagnosis_id: str | None = None,
                    worker_id: str = "unknown-worker") -> str:
        """`diagnosis_id` and `worker_id` are accepted for the runner's shared call; the worker labels its own
        sandboxes, so they are not sent."""
        ref = str(await self._call("start", spec_to_args(spec)))
        self._executions[ref] = (str(spec.execution_id), spec.results_url)
        return ref

    async def _relay_stored(self, ref: str) -> bool:
        """Hand a report the worker kept for `ref` to the results endpoint; False when none is stored yet."""
        execution = self._executions.get(ref)
        if execution is None:
            return False
        execution_id, results_url = execution
        stored = await self.transport.take_results(execution_id)
        if stored is None:
            return False
        body, token = stored
        try:
            status = await self.relay(results_url, body, token)
        except BackendUnavailable:
            await self.transport.put_results(execution_id, body, token)
            raise
        if status >= 500:
            await self.transport.put_results(execution_id, body, token)
            raise BackendUnavailable(f"the results endpoint answered {status}")
        if status >= 300:  # the endpoint refused the report (a bad token, a closed execution, invalid runs)
            logger.warning("The results endpoint answered %d for execution %s", status, execution_id)
        return True

    async def finished(self, ref: str) -> bool:
        if await self._relay_stored(ref):
            return True
        done = bool(await self._call("finished", {"ref": ref}))
        if done:
            # The harness may have reported and exited while the worker was asked (a round trip of seconds):
            # collect that report now, or the runner sees a stopped sandbox with no report.
            await self._relay_stored(ref)
        return done

    async def stop(self, ref: str) -> None:
        await self._call("stop", {"ref": ref})
        self._executions.pop(ref, None)

    async def remove_image(self, image: str) -> None:
        await self._call("remove_image", {"image": image})
