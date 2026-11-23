"""Measuring the variants for real, with a fake backend and repository source; executions use real PostgreSQL.

The fake backend plays the sandbox: on start it reports runs through the same storage call the internal endpoint
uses, with the token it was given, or it fails, stops silently or hangs, as each test asks.
"""

import asyncio
import io
import tarfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from app.sandbox.archive import ArchiveSnapshot
from app.sandbox.errors import (
    BackendUnavailable, BuildFailed, RepositoryNeedsReconnect, RepositoryRefNotFound, RepositoryTooLarge,
    SandboxFailed, SandboxUnavailable, SourceCredentialsMissing, SourceNotFound, SourceRefNotFound, SourceTooLarge,
    SourceUnavailable, StartFailed,
)
from app.sandbox.runner import STOPPED, ExecutionSpec, SandboxBenchmarkRunner, SandboxRequest
from app.spec.defaults import default_spec
from app.spec.locking import lock_spec
from app.storage.database import create_session_factory
from app.storage.models import Diagnosis, LockedSpecRecord, SandboxExecutionRecord
from app.storage.sandbox import list_executions, record_results
from app.storage.sources import get_repository_source
from app.storage.specs import save_locked_spec
from test_sandbox_execution_storage import run
from test_storage import database  # noqa: F401  (module-scoped PostgreSQL fixture)

pytestmark = pytest.mark.storage

START = datetime(2026, 10, 30, 12, tzinfo=timezone.utc)
LOCKED = lock_spec({**default_spec(), "seed": 7}, lambda: START)  # 3 runs, seeds 7-9, 60 s each, 10 users
VARIANTS = [{"id": "baseline", "recommendationRanks": []}, {"id": "sandboxA", "recommendationRanks": [1, 2]},
            {"id": "sandboxB", "recommendationRanks": [3, 4]}, {"id": "solo", "recommendationRanks": [5]}]
FILES = {f"{letter}.py": "VALUE = 0\n" for letter in "abcde"}
PATCHES = {rank: {"rank": rank, "edits": [{"path": f"{'abcde'[rank - 1]}.py", "search": "VALUE = 0",
                                           "replace": f"VALUE = {rank}"}]} for rank in range(1, 6)}
TARGET = {"repositoryId": "33333333-3333-4333-8333-333333333333", "ref": "main", "port": 8000,
          "healthPath": "/health", "requests": [{"method": "GET", "path": "/", "expectStatus": 200}]}


def tarball(files: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for name, text in {"Dockerfile": "FROM scratch\n", **files}.items():
            data = text.encode()
            info = tarfile.TarInfo(f"shop-abc/{name}")
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


COMMIT = "7fd1a60b01f91b314f59955a4e4d4e80d8edf11d"


class Source:
    def __init__(self, error: Exception | None = None, data: bytes | None = None):
        self.error, self.data, self.calls = error, data or tarball(FILES), []

    async def fetch_archive(self, project_id, repository_id, owner_id, ref):
        self.calls.append((repository_id, ref))
        if self.error:
            raise self.error
        return ArchiveSnapshot(self.data, COMMIT, "main", "github")


class Clock:
    def __init__(self):
        self.now = START

    def __call__(self):
        return self.now

    async def sleep(self, seconds):
        self.now += timedelta(seconds=seconds)


class Backend:
    """behaviour per variant: report (default), build_fails, start_fails, stops_silently, hangs, unavailable."""

    def __init__(self, sessions, behaviour=None):
        self.sessions, self.behaviour = sessions, behaviour or {}
        self.built: list[tuple[str, dict]] = []
        self.started: list[ExecutionSpec] = []
        self.owners: list[tuple[str, str]] = []
        self.stopped: list[str] = []
        self.removed: list[str] = []
        self.active = self.most_active = 0

    def _for(self, image: str) -> str:
        return next(v for v in ("baseline", "sandboxA", "sandboxB", "solo") if f"-{v.lower()}:" in image)

    async def build(self, context_dir: Path, dockerfile: str, image: str) -> None:
        self.active += 1
        self.most_active = max(self.most_active, self.active)
        await asyncio.sleep(0)  # let another measurement run here if nothing stops it
        variant = self._for(image)
        self.built.append((variant, {p.name: p.read_text() for p in context_dir.glob("*.py")}))
        if self.behaviour.get(variant) == "unavailable":
            raise BackendUnavailable("the Docker engine is not running")
        if self.behaviour.get(variant) == "build_fails":
            raise BuildFailed("step 2/5 failed: pip install")

    async def start(self, spec: ExecutionSpec, diagnosis_id: str, worker_id: str) -> str:
        self.started.append(spec)
        self.owners.append((diagnosis_id, worker_id))
        behaviour = self.behaviour.get(spec.variant_id, "report")
        if behaviour == "start_fails":
            raise StartFailed("the seed command exited with 1")
        if behaviour == "report":
            with self.sessions.begin() as session:
                record_results(session, spec.execution_id, spec.token,
                               [run(n, variant=spec.variant_id, seed=spec.seeds[n - 1]) for n in (1, 2, 3)],
                               now=START)
        return f"ref-{spec.variant_id}"

    async def finished(self, ref: str) -> bool:
        return self.behaviour.get(ref.removeprefix("ref-"), "report") != "hangs"

    async def stop(self, ref: str) -> None:
        self.stopped.append(ref)

    async def remove_image(self, image: str) -> None:
        self.removed.append(image)
        self.active -= 1


@pytest.fixture
def setup(database, tmp_path):  # noqa: F811
    engine, _ = database
    sessions = create_session_factory(engine)
    with sessions.begin() as session:
        diagnosis = Diagnosis(project_id=uuid4(), owner_id=uuid4(), request_payload={"goal": "faster"})
        session.add(diagnosis)
        session.flush()
        save_locked_spec(session, diagnosis.id, LOCKED)
        ids = (diagnosis.id, diagnosis.project_id, diagnosis.owner_id)
    yield sessions, ids, tmp_path
    with Session(engine) as session, session.begin():
        for model in (SandboxExecutionRecord, LockedSpecRecord):
            session.execute(model.__table__.delete().where(model.diagnosis_id == ids[0]))
        session.execute(Diagnosis.__table__.delete().where(Diagnosis.id == ids[0]))


async def measure(setup, behaviour=None, source=None, patches=PATCHES):
    sessions, (diagnosis_id, project_id, owner_id), workdir = setup
    backend, clock = Backend(sessions, behaviour), Clock()
    runner = SandboxBenchmarkRunner(backend, source or Source(), sessions, "http://diagnosis:8080/",
                                    workdir=workdir, clock=clock, sleep=clock.sleep)
    request = SandboxRequest(diagnosis_id, project_id, owner_id, LOCKED, VARIANTS, patches, TARGET)
    return await runner.measure(request), backend, clock


def statuses(setup) -> dict[str, tuple[str, str | None]]:
    sessions, (diagnosis_id, _, _), _ = setup
    with sessions() as session:
        return {e.variant_id: (e.status, e.error) for e in list_executions(session, diagnosis_id)}


@pytest.mark.asyncio
async def test_every_variant_is_built_with_its_changes_and_measured_one_at_a_time(setup):
    measured, backend, _ = await measure(setup)

    assert measured.not_benchmarked == {}
    assert sorted((r["variantId"], r["runNumber"]) for r in measured.runs) == sorted(
        (v, n) for v in ("baseline", "sandboxA", "sandboxB", "solo") for n in (1, 2, 3))
    assert [variant for variant, _ in backend.built] == ["baseline", "sandboxA", "sandboxB", "solo"]
    built = dict(backend.built)
    assert built["baseline"] == FILES
    assert built["sandboxA"] == {**FILES, "a.py": "VALUE = 1\n", "b.py": "VALUE = 2\n"}
    assert built["solo"] == {**FILES, "e.py": "VALUE = 5\n"}
    assert len(backend.removed) == len(backend.stopped) == 4
    assert set(statuses(setup).values()) == {("REPORTED", None)}


@pytest.mark.asyncio
async def test_the_sandbox_is_told_the_workload_and_where_to_report(setup):
    _, backend, _ = await measure(setup)

    spec = backend.started[0]
    assert (spec.variant_id, spec.seeds, spec.duration_seconds, spec.virtual_users) == ("baseline", [7, 8, 9], 60, 10)
    assert (spec.metrics, spec.gate) == (LOCKED.spec["metrics"], LOCKED.spec["correctnessGate"])
    assert spec.results_url == f"http://diagnosis:8080/internal/v1/sandbox-executions/{spec.execution_id}/results"
    assert {owner for owner, _ in backend.owners} == {str(setup[1][0])}
    assert spec.timeout_seconds == 300 + 3 * (60 + 15)
    assert spec.target == TARGET
    assert spec.token not in repr(spec)


@pytest.mark.asyncio
async def test_a_variant_whose_changes_did_not_apply_is_not_built(setup):
    measured, backend, _ = await measure(setup, patches={rank: PATCHES[rank] for rank in (1, 2, 5)})

    assert measured.not_benchmarked == {"sandboxB": "patchDidNotApply"}
    assert "sandboxB" not in [variant for variant, _ in backend.built]


@pytest.mark.parametrize("behaviour, reason, status", [
    ("build_fails", "buildFailed", None),
    ("start_fails", "sandboxFailed", ("FAILED", "the seed command exited with 1")),
    ("stops_silently", "sandboxFailed", ("FAILED", STOPPED)),
    ("hangs", "sandboxFailed", ("TIMED_OUT", "no results before the deadline")),
], ids=["image does not build", "sandbox does not start", "stops without reporting", "never reports"])
@pytest.mark.asyncio
async def test_a_variant_that_cannot_be_measured_is_left_out_and_the_others_go_on(setup, behaviour, reason, status):
    measured, backend, _ = await measure(setup, {"sandboxA": behaviour})

    assert measured.not_benchmarked == {"sandboxA": reason}
    assert {r["variantId"] for r in measured.runs} == {"baseline", "sandboxB", "solo"}
    if status:
        assert statuses(setup)["sandboxA"] == status
    assert len(backend.removed) == 4 - (behaviour == "build_fails")  # every image that was built is removed
    assert len(backend.stopped) == len(backend.started) - (behaviour == "start_fails")


@pytest.mark.asyncio
async def test_a_sandbox_that_never_reports_is_given_up_on_at_its_deadline(setup):
    _, _, clock = await measure(setup, {"solo": "hangs"})

    assert START + timedelta(seconds=525) < clock.now <= START + timedelta(seconds=535)


@pytest.mark.parametrize("behaviour", ["build_fails", "start_fails", "stops_silently", "hangs"])
@pytest.mark.asyncio
async def test_without_a_measured_baseline_the_diagnosis_fails(setup, behaviour):
    with pytest.raises(SandboxFailed, match="the baseline could not be measured"):
        await measure(setup, {"baseline": behaviour})


@pytest.mark.asyncio
async def test_an_unreachable_backend_can_be_retried(setup):
    with pytest.raises(SandboxUnavailable):
        await measure(setup, {"sandboxB": "unavailable"})


@pytest.mark.parametrize("source, error", [
    (Source(SourceNotFound()), SandboxFailed), (Source(SourceUnavailable()), SandboxUnavailable),
    (Source(data=b"not an archive"), SandboxFailed),
], ids=["repository not found", "source unreachable", "unsafe archive"])
@pytest.mark.asyncio
async def test_a_repository_that_cannot_be_read_fails_or_retries(setup, source, error):
    with pytest.raises(error):
        await measure(setup, source=source)


@pytest.mark.parametrize("source_error, failure", [
    (SourceCredentialsMissing(), RepositoryNeedsReconnect), (SourceRefNotFound(), RepositoryRefNotFound),
    (SourceTooLarge(), RepositoryTooLarge),
], ids=["credentials missing", "ref not found", "too large"])
@pytest.mark.asyncio
async def test_each_refused_download_fails_with_its_own_reason(setup, source_error, failure):
    with pytest.raises(failure) as raised:
        await measure(setup, source=Source(source_error))

    assert isinstance(raised.value, SandboxFailed)


@pytest.mark.asyncio
async def test_the_commit_that_was_downloaded_is_recorded(setup):
    sessions, (diagnosis_id, _, _), _ = setup

    await measure(setup)

    with sessions() as session:
        assert get_repository_source(session, diagnosis_id) == {"commitSha": COMMIT, "ref": "main",
                                                               "provider": "github"}


@pytest.mark.asyncio
async def test_a_refused_download_records_nothing(setup):
    sessions, (diagnosis_id, _, _), _ = setup

    with pytest.raises(SandboxFailed):
        await measure(setup, source=Source(SourceNotFound()))

    with sessions() as session:
        assert get_repository_source(session, diagnosis_id) is None


@pytest.mark.asyncio
async def test_the_target_s_repository_and_ref_are_downloaded(setup):
    source = Source()

    await measure(setup, source=source)

    assert source.calls == [(TARGET["repositoryId"], "main")]


@pytest.mark.asyncio
async def test_nothing_is_left_in_the_work_folder(setup):
    _, _, workdir = setup

    await measure(setup)

    assert list(workdir.iterdir()) == []


@pytest.mark.asyncio
async def test_two_diagnoses_never_measure_at_the_same_time(setup):
    sessions, (diagnosis_id, project_id, owner_id), workdir = setup
    with sessions.begin() as session:
        other = Diagnosis(project_id=uuid4(), owner_id=uuid4(), request_payload={"goal": "faster"})
        session.add(other)
        session.flush()
        save_locked_spec(session, other.id, LOCKED)
        other_id = other.id
    backend, clock = Backend(sessions), Clock()
    runner = SandboxBenchmarkRunner(backend, Source(), sessions, "http://diagnosis:8080", workdir=workdir,
                                    clock=clock, sleep=clock.sleep)
    try:
        await asyncio.gather(*(runner.measure(SandboxRequest(d, project_id, owner_id, LOCKED, VARIANTS, PATCHES, TARGET))
                               for d in (diagnosis_id, other_id)))
    finally:
        with sessions.begin() as session:
            session.execute(SandboxExecutionRecord.__table__.delete().where(SandboxExecutionRecord.diagnosis_id == other_id))
            session.execute(LockedSpecRecord.__table__.delete().where(LockedSpecRecord.diagnosis_id == other_id))
            session.execute(Diagnosis.__table__.delete().where(Diagnosis.id == other_id))

    assert len(backend.started) == 8
    assert backend.most_active == 1  # one variant built and measured at a time, across both diagnoses
