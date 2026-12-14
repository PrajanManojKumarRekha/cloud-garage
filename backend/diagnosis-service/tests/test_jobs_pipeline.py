"""The two job pipelines without storage: goal -> draft spec, and locked spec -> recommendations -> plan -> benchmark -> result."""

import json
from datetime import datetime, timezone

import pytest

from app.jobs.benchmark import SimulatedBenchmarkRunner
from app.jobs.lifecycle import classify
from app.jobs.pipeline import ExperimentOutcome, draft_spec, run_experiment
from app.llm.client import LlmClient
from app.llm.fallback import LlmServiceUnavailable
from app.recommendations import Component, ProjectContext, RecommendationsFailed
from app.scoring import ScoringInputInvalid, check_runs
from app.spec import SpecCompilationFailed, lock_spec, validate_spec
from app.spec.contracts import load_validator
from app.variants import VariantPlanFailed, plan_variants

T0 = datetime(2026, 10, 29, 12, 0, tzinfo=timezone.utc)
DB = "11111111-1111-4111-8111-111111111111"
API = "22222222-2222-4222-8222-222222222222"
SPEC = {
    "schemaVersion": "1.0",
    "name": "Checkout latency",
    "metrics": ["latencyP95", "throughput", "errorRate"],
    "primaryMetric": {"metric": "latencyP95", "direction": "min"},
    "weights": {"latencyP95": 3, "throughput": 1},
    "constraints": [{"metric": "errorRate", "operator": "lt", "threshold": 0.01}],
    "correctnessGate": [{"type": "testsPass"}, {"type": "maxErrorRate", "value": 0.01}],
    "workload": {"durationSeconds": 30, "virtualUsers": 20},
    "runs": 3,
    "seed": 5,
    "unscored": [],
}
LOCKED = lock_spec(SPEC, lambda: T0)
CONTEXT = ProjectContext(goal="make checkout faster", repo_summary="Flask shop on Postgres.", files=[],
                         components=[Component(DB, "orders-db"), Component(API, "checkout-api")])


class ScriptedClient(LlmClient):
    """Replies in order, then repeats the last; an Exception in the script is raised."""

    def __init__(self, *script):
        self.script = list(script)
        self.calls = 0

    async def complete(self, prompt: str) -> str:
        self.calls += 1
        step = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        if isinstance(step, Exception):
            raise step
        return step


def recommendations(conflicts: dict[int, list[int]] | None = None) -> list[dict]:
    strategies = ["batching", "pooling", "indexing", "caching", "other"]
    return [{
        "rank": rank,
        "title": f"Fix {rank}",
        "bottleneck": {"type": "database", "componentId": DB if rank % 2 else API},
        "rationale": "Queries run one per item.",
        "proposedChange": "Batch the queries.",
        "strategy": strategies[rank - 1],
        "expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": 10 * rank},
        "synergiesWith": [],
        "conflictsWith": (conflicts or {}).get(rank, []),
        "evidence": [],
    } for rank in range(1, 6)]


def reply(recs=None) -> str:
    return json.dumps({"recommendations": recs or recommendations()})


class RecordingRunner(SimulatedBenchmarkRunner):
    def __init__(self):
        super().__init__(clock=lambda: T0)
        self.seen = None

    async def run(self, locked, variants, recs):
        self.seen = (variants, recs)
        return await super().run(locked, variants, recs)


class BrokenRunner:
    async def run(self, locked, variants, recs):
        return [{"variantId": "baseline"}]


@pytest.mark.asyncio
async def test_draft_spec_returns_the_compiled_spec():
    spec = await draft_spec("make checkout faster under load", ScriptedClient(json.dumps(SPEC)))

    assert spec == SPEC
    assert validate_spec(spec) == []


@pytest.mark.asyncio
async def test_benchmark_draft_uses_fixed_settings_instead_of_model_suggestions():
    suggested = {**SPEC, "workload": {"durationSeconds": 90, "virtualUsers": 12}, "runs": 5}
    spec = await draft_spec("make checkout faster under load", ScriptedClient(json.dumps(suggested)), benchmark=True)
    assert spec == {**suggested, "workload": {"durationSeconds": 30, "virtualUsers": 4}, "runs": 3}
    assert validate_spec(spec) == []


@pytest.mark.asyncio
async def test_benchmark_fallback_draft_also_uses_fixed_settings():
    reply = json.dumps({"vague": True, "reason": "no measurable goal"})
    spec = await draft_spec("make it faster", ScriptedClient(reply), benchmark=True)
    ordinary = await draft_spec("make it faster", ScriptedClient(reply))
    assert spec == {**ordinary, "workload": {"durationSeconds": 30, "virtualUsers": 4}, "runs": 3}
    assert validate_spec(spec) == []


@pytest.mark.asyncio
async def test_draft_spec_failures_go_up_unchanged():
    with pytest.raises(SpecCompilationFailed):
        await draft_spec("make it faster", ScriptedClient(json.dumps({**SPEC, "runs": 2})))
    with pytest.raises(LlmServiceUnavailable):
        await draft_spec("make it faster", ScriptedClient(LlmServiceUnavailable("down")))


@pytest.mark.asyncio
async def test_run_experiment_produces_a_contract_valid_result():
    runner = RecordingRunner()

    outcome = await run_experiment(LOCKED, CONTEXT, ScriptedClient(reply()), runner)

    assert isinstance(outcome, ExperimentOutcome)
    assert list(load_validator("diagnosis-result.schema.json").iter_errors(outcome.result)) == []
    assert outcome.result["specHash"] == LOCKED.spec_hash
    assert outcome.result["source"] == "simulated"
    assert [r["rank"] for r in outcome.recommendations.recommendations] == [1, 2, 3, 4, 5]
    assert check_runs(SPEC, outcome.runs) == []


@pytest.mark.asyncio
async def test_the_plan_benchmarked_is_the_planner_s_plan_for_these_recommendations():
    runner = RecordingRunner()

    outcome = await run_experiment(LOCKED, CONTEXT, ScriptedClient(reply()), runner)

    assert outcome.variants == plan_variants(outcome.recommendations.recommendations).variants
    assert runner.seen == (outcome.variants, outcome.recommendations.recommendations)


@pytest.mark.asyncio
async def test_bad_recommendations_fail_as_recommendations_failed():
    with pytest.raises(RecommendationsFailed) as caught:
        await run_experiment(LOCKED, CONTEXT, ScriptedClient("not json"), RecordingRunner())

    assert classify(caught.value).code == "recommendations_failed"


@pytest.mark.asyncio
async def test_recommendations_that_cannot_be_split_fail_as_no_variant_plan():
    everything_but = {2: [1, 3, 4, 5], 3: [1, 2, 4, 5]}
    with pytest.raises(VariantPlanFailed) as caught:
        await run_experiment(LOCKED, CONTEXT, ScriptedClient(reply(recommendations(everything_but))), RecordingRunner())

    assert classify(caught.value).code == "no_variant_plan"


@pytest.mark.asyncio
async def test_runs_that_cannot_be_scored_fail_as_scoring_input_invalid():
    with pytest.raises(ScoringInputInvalid) as caught:
        await run_experiment(LOCKED, CONTEXT, ScriptedClient(reply()), BrokenRunner())

    assert classify(caught.value).code == "scoring_input_invalid"


@pytest.mark.asyncio
async def test_a_provider_outage_goes_up_unchanged_so_it_can_be_retried():
    with pytest.raises(LlmServiceUnavailable) as caught:
        await run_experiment(LOCKED, CONTEXT, ScriptedClient(LlmServiceUnavailable("down")), RecordingRunner())

    assert classify(caught.value).retryable is True


@pytest.mark.asyncio
async def test_the_benchmark_is_not_run_when_planning_fails():
    runner = RecordingRunner()
    with pytest.raises(VariantPlanFailed):
        await run_experiment(LOCKED, CONTEXT, ScriptedClient(reply(recommendations({2: [1, 3, 4, 5], 3: [1, 2, 4, 5]}))),
                             runner)

    assert runner.seen is None


@pytest.mark.asyncio
async def test_with_no_benchmark_runner_the_experiment_stops_after_the_plan_and_says_not_measured():
    from app.scoring import not_measured_result

    outcome = await run_experiment(LOCKED, CONTEXT, ScriptedClient(reply()), None)

    assert outcome.runs == []
    assert outcome.result == not_measured_result(LOCKED)
    assert [r["rank"] for r in outcome.recommendations.recommendations] == [1, 2, 3, 4, 5]
    assert outcome.variants == plan_variants(outcome.recommendations.recommendations).variants
