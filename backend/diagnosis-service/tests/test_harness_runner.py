"""The harness's job: wait for the service, warm it up, measure each run, and report every run exactly once."""

import json
import logging
from datetime import datetime, timedelta, timezone

import pytest

from app.harness.k6 import K6Outcome, K6Run
from app.harness.runner import UNHEALTHY, post_results, run_benchmark
from app.harness.schedule import request_schedule
from app.harness.settings import HarnessSettings
from app.spec.contracts import load_validator

RUN_SCHEMA = load_validator("benchmark-result.schema.json")
REQUESTS = [{"method": "GET", "path": "/orders", "expectStatus": 200, "weight": 3},
            {"method": "POST", "path": "/orders", "expectStatus": 201}]
SETTINGS = HarnessSettings(
    target_url="http://app:8000", health_path="/health", requests=REQUESTS, duration_seconds=30, virtual_users=20,
    seeds=[42, 43, 44], variant_id="sandboxA", metrics=["latencyP95", "throughput", "errorRate"],
    gate=[{"type": "testsPass"}, {"type": "maxErrorRate", "value": 0.01}], results_url="http://diagnosis/results",
    results_token="secret-token", tests_exit_code=0,
)
SUMMARY = {"metrics": {"http_req_duration": {"p(50)": 30.0, "p(95)": 100.0, "p(99)": 200.0},
                       "http_reqs": {"count": 600, "rate": 20.0},
                       "http_req_failed": {"passes": 0, "fails": 600, "value": 0.0},
                       "checks": {"passes": 600, "fails": 0, "value": 1.0}}}


class Clock:
    def __init__(self):
        self.now = datetime(2026, 10, 30, 12, tzinfo=timezone.utc)
        self.slept: list[float] = []

    def __call__(self) -> datetime:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += timedelta(seconds=seconds)


class K6:
    def __init__(self, outcomes=None):
        self.runs: list[K6Run] = []
        self.outcomes = outcomes or {}

    def __call__(self, run: K6Run) -> K6Outcome:
        self.runs.append(run)
        return self.outcomes.get(len(self.runs), K6Outcome(0, SUMMARY, ""))


def healthy_after(attempts: int):
    calls = []

    def status(url: str) -> int | None:
        calls.append(url)
        return 200 if len(calls) > attempts else None
    return status, calls


def test_every_run_is_measured_with_its_own_seed_after_one_warmup():
    k6, clock = K6(), Clock()
    status, calls = healthy_after(2)

    results = run_benchmark(SETTINGS, k6, status, clock, clock.sleep)

    assert calls[0] == "http://app:8000/health" and len(calls) == 3
    warmup, *measured = k6.runs
    assert (warmup.duration_seconds, len(measured)) == (10, 3)
    assert [run.schedule for run in measured] == [request_schedule(REQUESTS, seed) for seed in (42, 43, 44)]
    assert {(run.duration_seconds, run.virtual_users) for run in measured} == {(30, 20)}
    assert [(r["runNumber"], r["seed"], r["outcome"]) for r in results] == [(1, 42, "ok"), (2, 43, "ok"), (3, 44, "ok")]
    assert results[0]["metrics"] == {"latencyP95": 100.0, "throughput": 20.0, "errorRate": 0.0}
    assert results[0]["correctness"] == [{"type": "testsPass", "passed": True},
                                         {"type": "maxErrorRate", "passed": True, "observed": 0.0}]
    for result in results:
        RUN_SCHEMA.validate(result)
        assert (result["variantId"], result["source"]) == ("sandboxA", "sandbox")


def test_a_service_that_never_becomes_healthy_errors_every_run_without_load_testing():
    k6, clock = K6(), Clock()

    results = run_benchmark(SETTINGS, k6, lambda url: 503, clock, clock.sleep)

    assert k6.runs == []
    assert [(r["outcome"], r["errorMessage"]) for r in results] == [("errored", UNHEALTHY)] * 3
    assert UNHEALTHY == "service did not become healthy within 120 s"
    assert sum(clock.slept) >= 120
    for result in results:
        RUN_SCHEMA.validate(result)


def test_a_failed_load_test_errors_only_that_run():
    k6, clock = K6({3: K6Outcome(107, None, "panic: script error")}), Clock()

    results = run_benchmark(SETTINGS, k6, lambda url: 200, clock, clock.sleep)

    assert [r["outcome"] for r in results] == ["ok", "errored", "ok"]
    assert results[1]["errorMessage"] == "load test failed (k6 exit 107): panic: script error"
    RUN_SCHEMA.validate(results[1])


def test_a_k6_failure_errors_the_run_even_when_it_wrote_a_summary():
    k6, clock = K6({2: K6Outcome(105, SUMMARY, "")}), Clock()  # e.g. stopped part-way through

    results = run_benchmark(SETTINGS, k6, lambda url: 200, clock, clock.sleep)

    assert (results[0]["outcome"], results[0]["errorMessage"]) == ("errored", "load test failed (k6 exit 105)")


def test_a_run_that_completed_no_requests_is_errored():
    empty = {"metrics": {"http_reqs": {"count": 0, "rate": 0.0}}}
    k6, clock = K6({2: K6Outcome(0, empty, "")}), Clock()

    results = run_benchmark(SETTINGS, k6, lambda url: 200, clock, clock.sleep)

    assert (results[0]["outcome"], results[0]["errorMessage"]) == ("errored", "no request completed during the run")


def test_run_times_are_utc_and_in_order():
    k6, clock = K6(), Clock()

    result = run_benchmark(SETTINGS, k6, lambda url: 200, clock, clock.sleep)[0]

    assert result["startedAt"].endswith("Z") and result["startedAt"] <= result["finishedAt"]


class Poster:
    def __init__(self, *statuses):
        self.statuses = list(statuses)
        self.calls: list[tuple[str, dict, bytes]] = []

    def __call__(self, url: str, headers: dict, body: bytes) -> int | None:
        self.calls.append((url, headers, body))
        return self.statuses.pop(0)


def test_results_are_posted_once_with_the_token(caplog):
    poster, clock = Poster(204), Clock()

    with caplog.at_level(logging.INFO):
        assert post_results("http://diagnosis/results", "secret-token", [{"a": 1}], poster, clock.sleep) is True

    url, headers, body = poster.calls[0]
    assert (url, headers["Authorization"], json.loads(body)) == (
        "http://diagnosis/results", "Bearer secret-token", {"results": [{"a": 1}]})
    assert "secret-token" not in caplog.text


@pytest.mark.parametrize("statuses, sent, posted", [
    ((503, None, 204), 3, True), ((None, None, None), 3, False), ((401,), 1, False), ((409,), 1, False),
], ids=["recovers", "never reachable", "refused token", "already reported"])
def test_posting_retries_only_what_may_succeed_later(statuses, sent, posted):
    poster, clock = Poster(*statuses), Clock()

    assert post_results("http://diagnosis/results", "t", [], poster, clock.sleep) is posted
    assert len(poster.calls) == sent
    assert clock.slept == [1, 2][:sent - 1]  # waits 1 s, then 2 s, between tries
