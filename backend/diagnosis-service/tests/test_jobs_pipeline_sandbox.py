"""runExperiment with real benchmarking: code changes are generated, the sandbox runner measures, and variants it
could not run are scored as notBenchmarked with the reason."""

import json

import pytest

from app.jobs.pipeline import SandboxJob, run_experiment
from app.recommendations import Component, ProjectContext, SourceFile
from app.sandbox.runner import Measurement
from app.spec.contracts import load_validator
from test_jobs_pipeline import API, DB, LOCKED, ScriptedClient, reply

PROJECT_ID = "44444444-4444-4444-8444-444444444444"
CONTEXT = ProjectContext(goal="make checkout faster", repo_summary="Flask shop on Postgres.",
                         files=[SourceFile("app/db.py", "POOL = 5\n")],
                         components=[Component(DB, "orders-db"), Component(API, "checkout-api", source_path="app")])
TARGET = {"repositoryId": "33333333-3333-4333-8333-333333333333", "port": 8000, "healthPath": "/health",
          "requests": [{"method": "GET", "path": "/", "expectStatus": 200}]}


def patch(rank: int) -> str:
    return json.dumps({"rank": rank, "edits": [{"path": "app/db.py", "search": "POOL = 5", "replace": f"POOL = {rank}"}]})


def runs(variant: str, latency: float) -> list[dict]:
    spec = LOCKED.spec
    return [{"variantId": variant, "runNumber": n, "seed": spec["seed"] + n - 1, "source": "sandbox", "outcome": "ok",
             "metrics": {"latencyP95": latency + n, "throughput": 100.0, "errorRate": 0.0},
             "correctness": [{"type": "testsPass", "passed": True},
                             {"type": "maxErrorRate", "passed": True, "observed": 0.0}],
             "startedAt": "2026-10-30T12:00:00Z", "finishedAt": "2026-10-30T12:00:30Z"} for n in (1, 2, 3)]


class Runner:
    def __init__(self):
        self.requests = []

    async def measure(self, request):
        self.requests.append(request)
        return Measurement(runs("baseline", 400) + runs("sandboxA", 150) + runs("solo", 300), {"sandboxB": "buildFailed"})


def job(runner) -> SandboxJob:
    return SandboxJob(runner, "d1", PROJECT_ID, "o1", TARGET)


@pytest.mark.asyncio
async def test_variants_are_measured_in_sandboxes_with_their_code_changes():
    model, runner = ScriptedClient(reply(), *(patch(rank) for rank in range(1, 6))), Runner()

    outcome = await run_experiment(LOCKED, CONTEXT, model, None, job(runner))

    [request] = runner.requests
    assert (request.diagnosis_id, request.project_id, request.owner_id, request.target) == ("d1", PROJECT_ID, "o1", TARGET)
    assert request.variants == outcome.variants and request.locked == LOCKED
    assert sorted(request.patches) == [1, 2, 3, 4, 5]
    assert request.patches[2]["edits"][0]["replace"] == "POOL = 2"
    assert model.calls == 6  # the recommendations, then one code change per recommendation
    assert len(outcome.runs) == 9
    result = outcome.result
    assert result["source"] == "sandbox"
    assert {v["variantId"]: v["disposition"] for v in result["variants"]}["sandboxB"] == "notBenchmarked"
    assert result["decision"] == {"result": "winner", "variantIds": ["sandboxA"]}
    load_validator("diagnosis-result.schema.json").validate(result)


@pytest.mark.asyncio
async def test_a_recommendation_without_a_valid_code_change_is_passed_on_without_a_patch():
    model = ScriptedClient(reply(), patch(1), patch(2), "not json", "not json", patch(4), patch(5))
    runner = Runner()

    await run_experiment(LOCKED, CONTEXT, model, None, job(runner))

    assert sorted(runner.requests[0].patches) == [1, 2, 4, 5]


@pytest.mark.asyncio
async def test_without_a_sandbox_job_nothing_is_measured_and_no_code_is_asked_for():
    model = ScriptedClient(reply())

    outcome = await run_experiment(LOCKED, CONTEXT, model, None)

    assert (outcome.result["source"], outcome.runs, model.calls) == ("none", [], 1)
