"""Measure every variant for real: build the user's service with its code changes, run it, and collect the runs.

For one diagnosis: download the repository at the target's ref, unpack it safely, make one patched copy per
variant, then measure the variants one at a time, baseline first. One at a time is deliberate, and holds across diagnoses
too: on one machine, variants running together would compete for CPU and bias the comparison. For each variant: build its image,
create a sandbox execution (a database row with a token), start the sandbox, and wait until its harness reports
through POST /internal/v1/sandbox-executions/{id}/results, the deadline passes, or the sandbox stops without
reporting. The sandbox and the image are always removed afterwards.

A variant whose patches did not apply, whose image did not build, or whose sandbox failed is left unrun with
that reason (patchDidNotApply, buildFailed, sandboxFailed); the others go on. The baseline is what everything
is compared with, so if it cannot be measured the diagnosis fails (SandboxFailed). If the backend or the
repository source cannot be reached, SandboxUnavailable lets the job retry.

The backend (Docker locally, Azure later) and the repository source are interfaces, so this file holds no
Docker or HTTP code.
"""

import asyncio
import logging
import secrets
import tempfile
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Protocol
from uuid import UUID

from sqlalchemy.orm import sessionmaker

from app.sandbox.archive import ArchiveSnapshot, UnsafeArchive, safe_extract
from app.sandbox.errors import (
    BackendUnavailable, BuildFailed, RepositoryNeedsReconnect, RepositoryRefNotFound, RepositoryTooLarge,
    SandboxFailed, SandboxUnavailable, SourceCredentialsMissing, SourceNotFound, SourceRefNotFound, SourceTooLarge,
    SourceUnavailable, StartFailed,
)
from app.sandbox.workspace import READY, Workspace, build_workspaces
from app.spec.locking import LockedSpec, utc_now
from app.storage.sandbox import Execution, create_execution, expire_overdue, fail_execution, list_executions
from app.storage.sources import record_repository_source

logger = logging.getLogger(__name__)

VARIANT_ORDER = ("baseline", "sandboxA", "sandboxB", "solo")
DEFAULT_POLL_SECONDS = 5
BASE_TIMEOUT_SECONDS = 300  # health wait, warmup, start-up and reporting
PER_RUN_EXTRA_SECONDS = 15
STOPPED = "the sandbox stopped without reporting its runs"


@dataclass(frozen=True)
class SandboxRequest:
    """Everything needed to measure one diagnosis's variants."""

    diagnosis_id: UUID
    project_id: UUID
    owner_id: UUID
    locked: LockedSpec
    variants: list[dict]
    patches: dict[int, dict]  # checked RecommendationPatches by rank
    target: dict  # contracts/sandbox-target.schema.json
    # A rank's patch rebased on a variant's earlier ones, by variant id (app.patches.rebase_variant_patches)
    variant_patches: dict[str, dict[int, dict]] = field(default_factory=dict)


@dataclass(frozen=True)
class Measurement:
    """Every run that was reported, and each variant left unrun with its reason."""

    runs: list[dict]
    not_benchmarked: dict[str, str]


@dataclass(frozen=True)
class ExecutionSpec:
    """What a backend needs to start one variant's sandbox: the image, the target, the workload and where to report."""

    execution_id: UUID
    variant_id: str
    image: str
    target: dict
    seeds: list[int]
    duration_seconds: int
    virtual_users: int
    metrics: list[str]
    gate: list[dict]
    results_url: str
    timeout_seconds: int
    token: str = field(repr=False)


class RepositorySource(Protocol):
    async def fetch_archive(self, project_id: UUID, repository_id: str, owner_id: UUID,
                            ref: str | None) -> ArchiveSnapshot:
        """The repository as a .tar.gz and the commit it is; raises SourceNotFound (or its subclasses, which say
        why) or SourceUnavailable."""


class SandboxBackend(Protocol):
    async def build(self, context_dir: Path, dockerfile: str, image: str) -> None:
        """Build `image`; raises BuildFailed or BackendUnavailable."""

    async def start(self, spec: ExecutionSpec, diagnosis_id: str, worker_id: str = "unknown-worker") -> str:
        """Start the sandbox (dependencies, seed and test commands, the service, the harness); returns a reference.
        Raises StartFailed or BackendUnavailable."""

    async def finished(self, ref: str) -> bool:
        """Whether the sandbox's harness has exited."""

    async def stop(self, ref: str) -> None:
        """Remove everything the sandbox started; safe to call more than once."""

    async def remove_image(self, image: str) -> None:
        """Remove a built image; safe to call when it is already gone."""


# What a refused download means to the user, most specific first; anything else is a plain SandboxFailed.
_DOWNLOAD_FAILURES: tuple[tuple[type[SourceNotFound], type[SandboxFailed]], ...] = (
    (SourceCredentialsMissing, RepositoryNeedsReconnect),
    (SourceRefNotFound, RepositoryRefNotFound),
    (SourceTooLarge, RepositoryTooLarge),
)


def _download_failure(error: SourceNotFound) -> SandboxFailed:
    failure = next((failed for source_error, failed in _DOWNLOAD_FAILURES if isinstance(error, source_error)),
                   SandboxFailed)
    return failure(f"the repository could not be downloaded: {error}")


class _Unrun(Exception):
    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


class SandboxBenchmarkRunner:
    def __init__(
        self,
        backend: SandboxBackend,
        source: RepositorySource,
        sessions: sessionmaker,
        results_base_url: str,
        *,
        workdir: Path | None = None,
        clock: Callable[[], datetime] = utc_now,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        poll_seconds: float = DEFAULT_POLL_SECONDS,
        worker_id: str = "unknown-worker",
    ) -> None:
        self.backend = backend
        self.source = source
        self.sessions = sessions
        self.results_base_url = results_base_url.rstrip("/")
        self.workdir = workdir
        self.clock = clock
        self.sleep = sleep
        self.poll_seconds = poll_seconds
        self.worker_id = worker_id
        # One variant built and measured at a time on this machine, even across diagnoses: two at once would share
        # the same cores and distort each other's numbers.
        self._measuring = asyncio.Lock()

    async def measure(self, request: SandboxRequest) -> Measurement:
        try:
            return await self._measure(request)
        except (BackendUnavailable, SourceUnavailable) as error:
            raise SandboxUnavailable(str(error)) from error

    async def _measure(self, request: SandboxRequest) -> Measurement:
        target = request.target
        try:
            archive = await self.source.fetch_archive(request.project_id, target["repositoryId"], request.owner_id,
                                                      target.get("ref"))
        except SourceNotFound as error:
            raise _download_failure(error) from error
        logger.info("Diagnosis %s: downloaded %s at %s from %s", request.diagnosis_id, target["repositoryId"],
                    archive.commit_sha or "an unnamed commit", archive.provider or "an unnamed provider")
        await asyncio.to_thread(self._record_source, request.diagnosis_id, archive)
        with tempfile.TemporaryDirectory(prefix="garage-sandbox-", dir=self.workdir) as folder:
            root = Path(folder)
            try:
                snapshot = await asyncio.to_thread(safe_extract, archive.data, root / "snapshot")
            except UnsafeArchive as error:
                raise SandboxFailed(f"the repository archive was refused: {error}") from error
            spaces = await asyncio.to_thread(build_workspaces, snapshot, request.variants, request.patches,
                                             root / "workspaces", request.variant_patches, target["repositoryId"])
            runs: list[dict] = []
            unrun: dict[str, str] = {}
            for variant_id in sorted(spaces, key=VARIANT_ORDER.index):
                space = spaces[variant_id]
                try:
                    runs += await self._variant(request, space)
                    logger.info("Diagnosis %s: %s measured", request.diagnosis_id, variant_id)
                except _Unrun as skipped:
                    logger.info("Diagnosis %s: %s not measured (%s): %s", request.diagnosis_id, variant_id,
                                skipped.reason, skipped.detail)
                    if variant_id == "baseline":
                        raise SandboxFailed(f"the baseline could not be measured: {skipped.detail}") from skipped
                    unrun[variant_id] = skipped.reason
        return Measurement(runs, unrun)

    async def _variant(self, request: SandboxRequest, space: Workspace) -> list[dict]:
        if space.status != READY:
            raise _Unrun("patchDidNotApply", space.detail or "the code changes did not apply")
        async with self._measuring:
            return await self._build_and_measure(request, space)

    async def _build_and_measure(self, request: SandboxRequest, space: Workspace) -> list[dict]:
        target = request.target
        context = space.path / target.get("contextPath", ".")
        if not context.is_dir():
            raise _Unrun("buildFailed", f"the build folder {target.get('contextPath')} does not exist")
        image = f"garage-sandbox/{request.diagnosis_id.hex[:12]}-{space.variant_id.lower()}:{secrets.token_hex(4)}"
        try:
            await self.backend.build(context, target.get("dockerfile", "Dockerfile"), image)
        except BuildFailed as error:
            raise _Unrun("buildFailed", str(error)) from error
        try:
            return await self._execute(request, space.variant_id, image)
        finally:
            await self.backend.remove_image(image)

    async def _execute(self, request: SandboxRequest, variant_id: str, image: str) -> list[dict]:
        spec = request.locked.spec
        duration = spec["workload"]["durationSeconds"]
        timeout = BASE_TIMEOUT_SECONDS + spec["runs"] * (duration + PER_RUN_EXTRA_SECONDS)
        deadline = self.clock() + timedelta(seconds=timeout)
        execution_id, token = await asyncio.to_thread(self._create, request.diagnosis_id, variant_id, deadline)
        execution = ExecutionSpec(
            execution_id=execution_id, variant_id=variant_id, image=image, target=request.target,
            seeds=[spec["seed"] + number for number in range(spec["runs"])], duration_seconds=duration,
            virtual_users=spec["workload"]["virtualUsers"], metrics=list(spec["metrics"]),
            gate=list(spec["correctnessGate"]),
            results_url=f"{self.results_base_url}/internal/v1/sandbox-executions/{execution_id}/results",
            timeout_seconds=timeout, token=token,
        )
        try:
            ref = await self.backend.start(execution, str(request.diagnosis_id), self.worker_id)
        except StartFailed as error:
            await asyncio.to_thread(self._fail, execution_id, str(error))
            raise _Unrun("sandboxFailed", str(error)) from error
        try:
            return await self._wait(request.diagnosis_id, execution_id, ref, deadline)
        finally:
            await self.backend.stop(ref)

    async def _wait(self, diagnosis_id: UUID, execution_id: UUID, ref: str, deadline: datetime) -> list[dict]:
        while True:
            execution = await asyncio.to_thread(self._read, diagnosis_id, execution_id)
            if execution.status == "REPORTED":
                return execution.results
            if execution.status != "PENDING":
                raise _Unrun("sandboxFailed", execution.error or execution.status)
            if self.clock() > deadline:  # overdue means strictly after, as in expire_overdue and the endpoint
                await asyncio.to_thread(self._expire, diagnosis_id)
                continue
            if await self.backend.finished(ref):
                # The harness may have reported just before it exited: read once more before giving up.
                execution = await asyncio.to_thread(self._read, diagnosis_id, execution_id)
                if execution.status == "REPORTED":
                    return execution.results
                await asyncio.to_thread(self._fail, execution_id, STOPPED)
                raise _Unrun("sandboxFailed", STOPPED)
            await self.sleep(self.poll_seconds)

    # Database steps, each one transaction, run in a worker thread.

    def _record_source(self, diagnosis_id: UUID, archive: ArchiveSnapshot) -> None:
        with self.sessions.begin() as session:
            record_repository_source(session, diagnosis_id, commit_sha=archive.commit_sha,
                                     ref=archive.resolved_ref, provider=archive.provider)

    def _create(self, diagnosis_id: UUID, variant_id: str, deadline: datetime) -> tuple[UUID, str]:
        with self.sessions.begin() as session:
            return create_execution(session, diagnosis_id, variant_id, deadline)

    def _read(self, diagnosis_id: UUID, execution_id: UUID) -> Execution:
        with self.sessions() as session:
            return next(e for e in list_executions(session, diagnosis_id) if e.id == execution_id)

    def _fail(self, execution_id: UUID, message: str) -> None:
        with self.sessions.begin() as session:
            fail_execution(session, execution_id, message)

    def _expire(self, diagnosis_id: UUID) -> None:
        with self.sessions.begin() as session:
            expire_overdue(session, diagnosis_id, self.clock())
