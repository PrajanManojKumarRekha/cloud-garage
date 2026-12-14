"""runExperiment with real benchmarking: code changes are generated, the sandbox runner measures, and variants it
could not run are scored as notBenchmarked with the reason."""

import json
import re

import pytest

from app.jobs.pipeline import SandboxJob, run_experiment
from app.llm.client import LlmClient
from app.recommendations import Component, ProjectContext, SourceFile
from app.sandbox.runner import Measurement
from app.spec.contracts import load_validator
from test_jobs_pipeline import API, DB, LOCKED, ScriptedClient, reply

PROJECT_ID = "44444444-4444-4444-8444-444444444444"
SETTINGS = "".join(f"SETTING_{rank} = 0\n" for rank in range(1, 6))  # one line per recommendation: no collisions
CONTEXT = ProjectContext(goal="make checkout faster", repo_summary="Flask shop on Postgres.",
                         files=[SourceFile("app/db.py", SETTINGS)],
                         components=[Component(DB, "orders-db"), Component(API, "checkout-api", source_path="app")])
COLLIDING = ProjectContext(goal=CONTEXT.goal, repo_summary=CONTEXT.repo_summary, components=CONTEXT.components,
                           files=[SourceFile("app/db.py", "POOL = 5\n")])
TARGET = {"repositoryId": "33333333-3333-4333-8333-333333333333", "port": 8000, "healthPath": "/health",
          "requests": [{"method": "GET", "path": "/", "expectStatus": 200}]}


def patch(rank: int) -> str:
    return json.dumps({"rank": rank, "edits": [{"path": "app/db.py", "search": f"SETTING_{rank} = 0",
                                                "replace": f"SETTING_{rank} = {rank}"}]})


class PoolModel(LlmClient):
    """Every recommendation changes the one POOL line; asked again on top of earlier changes, it builds on them."""

    def __init__(self):
        self.calls, self.rebase_prompts = 0, []

    async def complete(self, prompt: str) -> str:
        self.calls += 1
        if "<recommendation>" not in prompt:
            return reply()
        rank = int(prompt.split("<recommendation>\nrank: ", 1)[1][0])
        if "already include the code changes" not in prompt:
            return json.dumps({"rank": rank, "edits": [{"path": "app/db.py", "search": "POOL = 5",
                                                        "replace": f"POOL = {rank}"}]})
        self.rebase_prompts.append(prompt)
        current = re.search(r"POOL = \d+", prompt.split('<source_file path="app/db.py">', 1)[1]).group(0)
        return json.dumps({"rank": rank, "edits": [{"path": "app/db.py", "search": current,
                                                    "replace": f"{current}\nEXTRA_{rank} = True"}]})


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
    assert request.patches[2]["edits"][0]["replace"] == "SETTING_2 = 2"
    assert request.variant_patches == {}
    changed = {(row["variantId"], row["rank"]): row for row in outcome.code_changes}
    assert sorted(changed) == sorted((v["id"], rank) for v in outcome.variants for rank in v["recommendationRanks"])
    assert all(row["rebased"] is False and row["files"] == [
        {"path": "app/db.py", "edits": 1, "linesAdded": 1, "linesRemoved": 1}] for row in changed.values())
    assert "baseline" not in {variant_id for variant_id, _ in changed}
    assert model.calls == 6  # the recommendations, then one code change per recommendation
    assert len(outcome.runs) == 9
    result = outcome.result
    assert result["source"] == "sandbox"
    assert {v["variantId"]: v["disposition"] for v in result["variants"]}["sandboxB"] == "notBenchmarked"
    assert result["decision"] == {"result": "winner", "variantIds": ["sandboxA"]}
    load_validator("diagnosis-result.schema.json").validate(result)


@pytest.mark.asyncio
async def test_changes_that_collide_in_a_variant_are_rebased_for_that_variant():
    model, runner = PoolModel(), Runner()

    outcome = await run_experiment(LOCKED, COLLIDING, model, None, job(runner))

    [request] = runner.requests
    pairs = {v["id"]: sorted(v["recommendationRanks"]) for v in request.variants
             if len(v["recommendationRanks"]) > 1}
    assert pairs  # the plan has variants holding several recommendations
    assert set(request.variant_patches) == set(pairs)
    for variant_id, (first, *later) in pairs.items():
        assert set(request.variant_patches[variant_id]) == set(later)  # the first change applies as it is
        assert request.variant_patches[variant_id][later[0]]["edits"][0]["search"] == f"POOL = {first}"
    assert len(model.rebase_prompts) == sum(len(ranks) - 1 for ranks in pairs.values())
    assert model.calls == 6 + len(model.rebase_prompts)
    rebased_rows = {(row["variantId"], row["rank"]) for row in outcome.code_changes if row["rebased"]}
    assert rebased_rows == {(variant_id, rank) for variant_id, by_rank in request.variant_patches.items()
                            for rank in by_rank}


@pytest.mark.asyncio
async def test_a_recommendation_without_a_valid_code_change_is_passed_on_without_a_patch():
    model = ScriptedClient(reply(), patch(1), patch(2), "not json", "not json", patch(4), patch(5))
    runner = Runner()

    outcome = await run_experiment(LOCKED, CONTEXT, model, None, job(runner))

    assert sorted(runner.requests[0].patches) == [1, 2, 4, 5]
    assert 3 not in {row["rank"] for row in outcome.code_changes}  # no patch, so no recorded change


@pytest.mark.asyncio
async def test_without_a_sandbox_job_nothing_is_measured_and_no_code_is_asked_for():
    model = ScriptedClient(reply())

    outcome = await run_experiment(LOCKED, CONTEXT, model, None)

    assert (outcome.result["source"], outcome.runs, model.calls) == ("none", [], 1)
    assert outcome.code_changes == []
