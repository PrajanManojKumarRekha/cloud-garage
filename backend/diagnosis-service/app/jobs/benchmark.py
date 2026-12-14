"""The benchmark step of a diagnosis job, behind an interface so real sandboxes can replace the simulation.

SimulatedBenchmarkRunner is the only backend until sandboxes exist (SCRUM-103+). Its numbers
are SIMULATED and every run says so (`source: "simulated"`): each variant starts from a fixed
baseline, moves by the gains its recommendations claim on that metric (at most 60% in total),
and gets small seeded noise. Correctness checks all pass. Nothing is measured.
"""

import random
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Protocol, runtime_checkable

from app.scoring.summary import METRIC_BETTER
from app.spec.locking import LockedSpec, utc_now

BASELINE = {"latencyP50": 150.0, "latencyP95": 400.0, "latencyP99": 650.0, "throughput": 100.0, "errorRate": 0.004}
MAX_GAIN = 0.60
NOISE = 0.02


@runtime_checkable
class BenchmarkRunner(Protocol):
    """Run every variant `spec["runs"]` times and return one BenchmarkResult dict per run."""

    async def run(self, locked: LockedSpec, variants: list[dict], recommendations: list[dict]) -> list[dict]: ...


def _timestamp(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _gains(variant: dict, by_rank: dict[int, dict]) -> dict[str, float]:
    gains: dict[str, float] = {}
    for rank in variant["recommendationRanks"]:
        if rank not in by_rank:
            raise ValueError(f"variant {variant['id']} holds rank {rank}, which has no recommendation")
        claim = by_rank[rank]["expectedGain"]
        gains[claim["metric"]] = gains.get(claim["metric"], 0.0) + claim["estimatedImprovementPercent"] / 100
    return {metric: min(gain, MAX_GAIN) for metric, gain in gains.items()}


def _value(metric: str, gain: float, rng: random.Random) -> float:
    moved = BASELINE[metric] * (1 - gain if METRIC_BETTER[metric] == "min" else 1 + gain)
    return round(moved * (1 + rng.uniform(-NOISE, NOISE)), 6)


def _correctness(spec: dict, error_rate: float) -> list[dict]:
    checks = []
    for check in spec["correctnessGate"]:
        if check["type"] == "maxErrorRate":
            checks.append({"type": "maxErrorRate", "passed": error_rate <= check["value"], "observed": error_rate})
        else:
            checks.append({"type": check["type"], "passed": True})
    return checks


class SimulatedBenchmarkRunner:
    """Plausible, repeatable, clearly simulated runs for the job until real sandboxes exist."""

    def __init__(self, clock: Callable[[], datetime] = utc_now) -> None:
        self.clock = clock

    async def run(self, locked: LockedSpec, variants: list[dict], recommendations: list[dict]) -> list[dict]:
        spec = locked.spec
        by_rank = {recommendation["rank"]: recommendation for recommendation in recommendations}
        started = self.clock()
        finished = started + timedelta(seconds=spec["workload"]["durationSeconds"])
        runs = []
        for variant in variants:
            gains = _gains(variant, by_rank)
            for number in range(1, spec["runs"] + 1):
                seed = spec["seed"] + number - 1
                rng = random.Random(f"{seed}:{variant['id']}")
                values = {metric: _value(metric, gains.get(metric, 0.0), rng) for metric in BASELINE}
                runs.append({
                    "variantId": variant["id"], "runNumber": number, "seed": seed,
                    "source": "simulated", "outcome": "ok",
                    "startedAt": _timestamp(started), "finishedAt": _timestamp(finished),
                    "metrics": {metric: values[metric] for metric in spec["metrics"]},
                    "correctness": _correctness(spec, values["errorRate"]),
                })
        return runs
