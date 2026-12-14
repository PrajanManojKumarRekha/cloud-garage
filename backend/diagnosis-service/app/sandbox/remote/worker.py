"""The sandbox worker: runs the diagnosis service's commands on this machine's Docker engine and replies.

Commands are handled one at a time, in the order they arrive, which keeps one variant measured at a time. A
command whose time has passed is dropped without a reply (the diagnosis side stopped waiting for it, so running it
now, for example after the machine restarts, would only do work nobody reads). A build's folder arrives as a
.tar.gz with one top folder; it is unpacked with the same checks as a repository archive and deleted afterwards.
A command is completed (removed for good) only after its reply is stored, and its claim is renewed while it is
handled, so a worker that dies mid-command gets it again when it comes back. A started harness reports to this
worker's receiver instead of the diagnosis service, which it cannot reach.
"""

import asyncio
import logging
import shutil
import tempfile
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from app.api.dependencies import get_session_factory
from app.sandbox.archive import ArchiveLimits, UnsafeArchive, safe_extract
from app.sandbox.errors import BackendUnavailable, BuildFailed, StartFailed
from app.sandbox.reconciliation import identify_abandoned_resources, remove_abandoned_resources
from app.sandbox.remote.backend import MAX_CONTEXT_BYTES
from app.sandbox.remote.protocol import Command, Reply, spec_from_args
from app.sandbox.remote.transport import SandboxTransport
from app.sandbox.runner import SandboxBackend
from app.spec.locking import utc_now

logger = logging.getLogger(__name__)

IDLE_SECONDS = 1.0
RENEW_SECONDS = 20.0  # well inside the transport's claim time
UNEXPECTED = "the sandbox worker failed while handling the command"
RESULTS_PATH = "/internal/v1/sandbox-executions/{execution_id}/results"
# The diagnosis side refuses folders over MAX_CONTEXT_BYTES before packing; gzip rarely grows data, but tar adds a
# header per file, so the compressed limit leaves room for that.
CONTEXT_LIMITS = ArchiveLimits(max_compressed_bytes=2 * MAX_CONTEXT_BYTES, max_extracted_bytes=MAX_CONTEXT_BYTES)
_KNOWN = (BuildFailed, StartFailed, BackendUnavailable)


class SandboxWorker:
    def __init__(self, transport: SandboxTransport, backend: SandboxBackend, receiver_url: str, *,
                 workdir: Path | None = None, clock: Callable[[], datetime] = utc_now,
                 idle_sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
                 renew_seconds: float = RENEW_SECONDS) -> None:
        self.transport = transport
        self.backend = backend
        self.receiver_url = receiver_url.rstrip("/")
        self.workdir = workdir
        self.clock = clock
        self.idle_sleep = idle_sleep
        self.renew_seconds = renew_seconds

    async def run_forever(self) -> None:
        """Remove sandboxes left from an earlier run, then handle commands until cancelled."""
        stop_all = getattr(self.backend, "stop_all", None)
        if stop_all is not None:
            await stop_all()

        # Reconcile abandoned resources from prior crashes
        await self._reconcile_on_startup()

        while True:
            try:
                handled = await self.run_once()
            except Exception:  # storage unreachable for a moment: keep the worker (and running sandboxes) alive
                logger.exception("The sandbox worker could not receive or answer a command")
                handled = False
            if not handled:
                await self.idle_sleep(IDLE_SECONDS)

    async def run_once(self) -> bool:
        """Handle the next command, if there is one; returns whether there was."""
        command = await self.transport.receive()
        if command is None:
            return False
        if command.expires_at <= self.clock():
            logger.warning("Dropped the %s command %s: it expired at %s", command.op, command.id,
                           command.expires_at.isoformat())
        else:
            keep_alive = asyncio.create_task(self._renew_while_handled(command.id))
            try:
                reply = await self._answer(command)
            finally:
                keep_alive.cancel()
            await self.transport.put_reply(reply)
        await self.transport.complete(command.id)
        return True

    async def _reconcile_on_startup(self) -> None:
        """Identify and remove abandoned resources from prior crashes."""
        try:
            session_factory = get_session_factory()
            session = session_factory()
        except RuntimeError as e:
            if "DIAGNOSIS_DATABASE_URL" in str(e):
                logger.debug("Reconciliation skipped: database not configured")
                return
            raise

        try:
            docker_client = getattr(self.backend, "docker_client", None)
            abandoned = identify_abandoned_resources(
                session=session,
                docker_client=docker_client,
                workdir=self.workdir,
            )
            if abandoned.pending_execution_ids or abandoned.container_refs:
                logger.info(
                    "Reconciliation found %d abandoned executions, %d containers",
                    len(abandoned.pending_execution_ids),
                    len(abandoned.container_refs),
                )
                result = await remove_abandoned_resources(
                    session=session,
                    backend=self.backend,
                    workdir=self.workdir,
                    abandoned=abandoned,
                )
                session.commit()
                logger.info(
                    "Reconciliation removed: %d executions, %d containers, %d images, %d dirs. Failures: %d",
                    len(result.removed_executions),
                    result.removed_containers,
                    result.removed_images,
                    result.removed_directories,
                    len(result.failures),
                )
        except Exception:
            logger.warning("Reconciliation failed during startup", exc_info=True)
            session.rollback()
        finally:
            session.close()

    async def _renew_while_handled(self, command_id: str) -> None:
        while True:
            await asyncio.sleep(self.renew_seconds)
            try:
                await self.transport.renew(command_id)
            except Exception:  # a missed renewal only risks a repeat; the command itself carries on
                logger.warning("The claim on command %s could not be renewed", command_id)

    async def _answer(self, command: Command) -> Reply:
        try:
            value = await self._run(command)
        except _KNOWN as error:
            return Reply(id=command.id, ok=False, error=type(error).__name__, message=str(error))
        except Exception:
            logger.exception("The %s command %s failed", command.op, command.id)
            return Reply(id=command.id, ok=False, error="BackendUnavailable", message=UNEXPECTED)
        return Reply(id=command.id, ok=True, value=value)

    async def _run(self, command: Command) -> object:
        args = command.args
        match command.op:
            case "build":
                await self._build(args["context_key"], args["dockerfile"], args["image"])
                return None
            case "start":
                spec = spec_from_args(args)
                results_url = self.receiver_url + RESULTS_PATH.format(execution_id=spec.execution_id)
                return await self.backend.start(replace(spec, results_url=results_url))
            case "finished":
                return bool(await self.backend.finished(args["ref"]))
            case "stop":
                await self.backend.stop(args["ref"])
                return None
            case "remove_image":
                await self.backend.remove_image(args["image"])
                return None
        raise ValueError(f"unknown command {command.op!r}")

    async def _build(self, key: str, dockerfile: str, image: str) -> None:
        try:
            data = await self.transport.take_context(key)
        except KeyError:
            raise BackendUnavailable("the build folder was no longer stored") from None
        if self.workdir is not None:
            self.workdir.mkdir(parents=True, exist_ok=True)
        folder = Path(tempfile.mkdtemp(prefix="garage-build-", dir=self.workdir))
        try:
            try:
                context = await asyncio.to_thread(safe_extract, data, folder / "context", CONTEXT_LIMITS)
            except UnsafeArchive as error:
                raise BuildFailed(f"the build folder could not be unpacked: {error}") from None
            await self.backend.build(context, dockerfile, image)
        finally:
            await asyncio.to_thread(shutil.rmtree, folder, True)
