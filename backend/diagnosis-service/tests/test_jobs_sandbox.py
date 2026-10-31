"""The job with real benchmarking on real storage: measured runs and the result are saved, and sandbox failures
fail or retry the job. The sandbox runner is a fake. PostgreSQL only (storage marker)."""

import json
from uuid import uuid4

import pytest

from app.jobs.runner import InProcessJobRunner
from app.sandbox.errors import SandboxFailed, SandboxUnavailable
from app.sandbox.runner import Measurement
from app.storage.benchmarks import get_benchmark_runs
from app.storage.models import Diagnosis
from app.storage.results import get_diagnosis_result
from test_jobs_runner import CONTEXT, SPEC_REPLY, Clock, ScriptedClient, confirm, enqueue, factory, load  # noqa: F401
from test_jobs_runner import recommendations_reply
from test_storage import database  # noqa: F401  (module-scoped PostgreSQL fixture)

pytestmark = pytest.mark.storage

TARGET = {"repositoryId": "33333333-3333-4333-8333-333333333333", "port": 8000, "healthPath": "/health",
          "requests": [{"method": "GET", "path": "/", "expectStatus": 200}]}
PATCHES = [json.dumps({"rank": rank, "edits": [{"path": "app/checkout.py", "search": "def checkout(): ...",
                                                 "replace": f"def checkout(): return {rank}"}]}) for rank in range(1, 6)]


def runs(variant: str, latency: float) -> list[dict]:
    # test_jobs_runner's SPEC: latencyP95, throughput, errorRate; gate testsPass + maxErrorRate; 3 runs, seed 0.
    return [{"variantId": variant, "runNumber": n, "seed": n - 1, "source": "sandbox", "outcome": "ok",
             "metrics": {"latencyP95": latency + n, "throughput": 100.0, "errorRate": 0.0},
             "correctness": [{"type": "testsPass", "passed": True},
                             {"type": "maxErrorRate", "passed": True, "observed": 0.0}],
             "startedAt": "2026-10-30T12:00:00Z", "finishedAt": "2026-10-30T12:00:30Z"} for n in (1, 2, 3)]


class Runner:
    def __init__(self, error: Exception | None = None):
        self.error, self.requests = error, []

    async def measure(self, request):
        self.requests.append(request)
        if self.error:
            raise self.error
        return Measurement(runs("baseline", 400) + runs("sandboxA", 150) + runs("solo", 300), {"sandboxB": "buildFailed"})


def diagnosis_with(factory, payload: dict):  # noqa: F811
    sessions, created = factory
    with sessions.begin() as session:
        row = Diagnosis(project_id=uuid4(), owner_id=uuid4(), request_payload=payload, analysis_context=CONTEXT)
        session.add(row)
        session.flush()
        created.append(row.id)
        return row.id, row.project_id, row.owner_id


async def run_to_the_end(factory, runner, payload):  # noqa: F811
    diagnosis_id, project_id, owner_id = diagnosis_with(factory, payload)
    clock = Clock()
    jobs = InProcessJobRunner(factory[0], ScriptedClient(SPEC_REPLY, recommendations_reply(), *PATCHES), None,
                              clock=clock, sleep=clock.sleep, sandbox_runner=runner)
    await jobs.run_until_settled(enqueue(factory, jobs, diagnosis_id).job_id)
    state = await jobs.run_job(confirm(factory, jobs, diagnosis_id).job_id)
    return diagnosis_id, project_id, owner_id, state


@pytest.mark.asyncio
async def test_a_diagnosis_with_a_sandbox_target_is_measured_and_saved(factory):  # noqa: F811
    runner = Runner()

    diagnosis_id, project_id, owner_id, state = await run_to_the_end(
        factory, runner, {"goal": "make checkout faster", "sandbox": TARGET})

    assert state.status == "COMPLETED"
    request = runner.requests[0]
    assert (request.diagnosis_id, request.project_id, request.owner_id, request.target) == (
        diagnosis_id, project_id, owner_id, TARGET)
    assert sorted(request.patches) == [1, 2, 3, 4, 5]
    with factory[0]() as session:
        result = get_diagnosis_result(session, diagnosis_id)
        saved = get_benchmark_runs(session, diagnosis_id)
    assert result["source"] == "sandbox"
    assert {v["variantId"]: v.get("notBenchmarkedReason") for v in result["variants"]}["sandboxB"] == "buildFailed"
    assert (len(saved), {run["source"] for run in saved}) == (9, {"sandbox"})
    assert load(factory, diagnosis_id)[0].status == "COMPLETED"


@pytest.mark.asyncio
async def test_without_a_target_the_sandbox_runner_is_not_used(factory):  # noqa: F811
    runner = Runner()

    diagnosis_id, _, _, state = await run_to_the_end(factory, runner, {"goal": "make checkout faster"})

    assert (state.status, runner.requests) == ("COMPLETED", [])
    with factory[0]() as session:
        assert get_diagnosis_result(session, diagnosis_id)["source"] == "none"


@pytest.mark.parametrize("error, status, code", [
    (SandboxFailed("the baseline could not be measured"), "FAILED", "sandbox_failed"),
    (SandboxUnavailable("the Docker engine is not running"), "RETRYING", "sandbox_unavailable"),
], ids=["baseline failed", "engine down"])
@pytest.mark.asyncio
async def test_sandbox_failures_fail_or_retry_the_job(factory, error, status, code):  # noqa: F811
    _, _, _, state = await run_to_the_end(factory, Runner(error), {"goal": "make checkout faster", "sandbox": TARGET})

    assert (state.status, state.error_code) == (status, code)
