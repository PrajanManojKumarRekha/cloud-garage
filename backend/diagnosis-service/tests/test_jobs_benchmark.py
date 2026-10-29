"""The benchmark runner the job depends on, and its simulated backend (the only one until sandboxes exist)."""

import statistics
from datetime import datetime, timedelta, timezone

import pytest

from app.jobs.benchmark import BenchmarkRunner, SimulatedBenchmarkRunner
from app.scoring import check_runs, score_variants
from app.spec.contracts import load_validator
from scoring_fixtures import make_locked, make_spec

T0 = datetime(2026, 10, 29, 12, 0, tzinfo=timezone.utc)
PLAN = [{"id": "baseline", "recommendationRanks": []}, {"id": "sandboxA", "recommendationRanks": [2, 5]},
        {"id": "sandboxB", "recommendationRanks": [3, 4]}, {"id": "solo", "recommendationRanks": [1]}]


def rec(rank: int, metric: str = "latencyP95", percent: float = 20) -> dict:
    return {"rank": rank, "expectedGain": {"metric": metric, "estimatedImprovementPercent": percent}}


RECS = [rec(1, percent=10), rec(2, percent=30), rec(3, percent=15), rec(4, "throughput", 25), rec(5, percent=5)]


async def simulate(spec=None, plan=PLAN, recs=RECS) -> list[dict]:
    return await SimulatedBenchmarkRunner(clock=lambda: T0).run(make_locked(spec or make_spec()), plan, recs)


def median(runs, variant, metric):
    return statistics.median(run["metrics"][metric] for run in runs if run["variantId"] == variant)


def test_the_simulated_runner_is_a_benchmark_runner():
    assert isinstance(SimulatedBenchmarkRunner(), BenchmarkRunner)


@pytest.mark.asyncio
@pytest.mark.parametrize("runs, metrics", [
    (3, ["latencyP95", "throughput", "errorRate"]),
    (5, ["latencyP50", "latencyP95", "latencyP99", "throughput", "errorRate"]),
    (3, ["throughput"]),
])
async def test_runs_are_valid_benchmark_results_for_the_spec(runs, metrics):
    spec = make_spec(runs=runs, metrics=metrics, weights={metrics[0]: 1}, constraints=[],
                     primaryMetric={"metric": metrics[0], "direction": "max" if metrics[0] == "throughput" else "min"})

    results = await simulate(spec)

    assert check_runs(spec, results) == []
    assert len(results) == 4 * runs
    assert {(r["variantId"], r["runNumber"]) for r in results} == {
        (v["id"], n) for v in PLAN for n in range(1, runs + 1)}
    assert all(set(r["metrics"]) == set(metrics) for r in results)


@pytest.mark.asyncio
async def test_every_run_says_simulated_and_ok():
    assert {(r["source"], r["outcome"]) for r in await simulate()} == {("simulated", "ok")}


@pytest.mark.asyncio
async def test_seeds_follow_the_agreed_formula():
    results = await simulate(make_spec(seed=7))

    assert all(r["seed"] == 7 + r["runNumber"] - 1 for r in results)


@pytest.mark.asyncio
async def test_same_input_gives_the_same_runs():
    assert await simulate() == await simulate()


@pytest.mark.asyncio
async def test_a_variant_claiming_a_latency_gain_beats_the_baseline():
    results = await simulate()

    assert median(results, "sandboxA", "latencyP95") < median(results, "solo", "latencyP95") \
        < median(results, "baseline", "latencyP95")


@pytest.mark.asyncio
async def test_a_throughput_gain_raises_throughput():
    results = await simulate()

    assert median(results, "sandboxB", "throughput") > median(results, "baseline", "throughput")


@pytest.mark.asyncio
async def test_gains_are_capped_at_sixty_percent():
    recs = [rec(1, percent=90), rec(2, percent=90), rec(3), rec(4), rec(5)]
    plan = [{"id": "baseline", "recommendationRanks": []}, {"id": "sandboxA", "recommendationRanks": [1, 2]},
            {"id": "sandboxB", "recommendationRanks": [3, 4]}, {"id": "solo", "recommendationRanks": [5]}]

    results = await simulate(plan=plan, recs=recs)

    ratio = median(results, "sandboxA", "latencyP95") / median(results, "baseline", "latencyP95")
    assert 0.4 * 0.95 <= ratio <= 0.4 * 1.05


@pytest.mark.asyncio
async def test_runs_vary_a_little_between_run_numbers():
    values = [r["metrics"]["latencyP95"] for r in await simulate() if r["variantId"] == "baseline"]

    assert len(set(values)) == 3
    assert max(values) / min(values) < 1.05


@pytest.mark.asyncio
async def test_correctness_covers_the_gate_and_passes():
    spec = make_spec(correctnessGate=[{"type": "testsPass"}, {"type": "maxErrorRate", "value": 0.01},
                                      {"type": "responseMatchesContract"}])

    for run in await simulate(spec):
        assert [check["type"] for check in run["correctness"]] == ["testsPass", "maxErrorRate", "responseMatchesContract"]
        assert all(check["passed"] for check in run["correctness"])
        assert run["correctness"][1]["observed"] == run["metrics"]["errorRate"]


@pytest.mark.asyncio
async def test_timestamps_span_the_workload_duration():
    for run in await simulate(make_spec(workload={"durationSeconds": 45, "virtualUsers": 10})):
        started = datetime.fromisoformat(run["startedAt"].replace("Z", "+00:00"))
        finished = datetime.fromisoformat(run["finishedAt"].replace("Z", "+00:00"))
        assert started == T0 and finished - started == timedelta(seconds=45)


@pytest.mark.asyncio
async def test_a_rank_in_the_plan_with_no_recommendation_is_refused():
    with pytest.raises(ValueError, match="rank 9"):
        await simulate(plan=[{"id": "baseline", "recommendationRanks": []},
                             {"id": "sandboxA", "recommendationRanks": [9]}])


@pytest.mark.asyncio
async def test_scoring_accepts_the_simulated_runs():
    locked = make_locked()
    results = await SimulatedBenchmarkRunner(clock=lambda: T0).run(locked, PLAN, RECS)

    result = score_variants(locked, results)

    assert list(load_validator("diagnosis-result.schema.json").iter_errors(result)) == []
    assert result["decision"] == {"result": "winner", "variantIds": ["sandboxA"]}
    assert result["source"] == "simulated"
