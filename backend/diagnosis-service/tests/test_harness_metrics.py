"""Turning k6's summary into our metrics and correctness checks."""

import pytest

from app.harness.metrics import NoRequests, correctness, summary_to_metrics

SUMMARY = {
    "metrics": {
        "http_req_duration": {"avg": 40.0, "p(50)": 31.5, "p(95)": 120.25, "p(99)": 310.0},
        "http_reqs": {"count": 6000, "rate": 199.8},
        "http_req_failed": {"passes": 6, "fails": 5994, "value": 0.001},
        "checks": {"passes": 6000, "fails": 0, "value": 1.0},
    },
}
ALL = ["latencyP50", "latencyP95", "latencyP99", "throughput", "errorRate"]


def test_every_metric_comes_from_its_k6_figure():
    assert summary_to_metrics(SUMMARY, ALL) == {
        "latencyP50": 31.5, "latencyP95": 120.25, "latencyP99": 310.0, "throughput": 199.8, "errorRate": 0.001}


def test_only_the_spec_s_metrics_are_reported():
    assert summary_to_metrics(SUMMARY, ["latencyP95", "errorRate"]) == {"latencyP95": 120.25, "errorRate": 0.001}


def test_a_run_that_completed_no_requests_has_no_metrics():
    empty = {"metrics": {"http_reqs": {"count": 0, "rate": 0.0}}}

    with pytest.raises(NoRequests):
        summary_to_metrics(empty, ALL)


GATE = [{"type": "testsPass"}, {"type": "maxErrorRate", "value": 0.01}, {"type": "responseMatchesContract"}]


def test_each_gate_check_is_judged_in_the_spec_s_order():
    assert correctness(GATE, SUMMARY, tests_exit_code=0) == [
        {"type": "testsPass", "passed": True},
        {"type": "maxErrorRate", "passed": True, "observed": 0.001},
        {"type": "responseMatchesContract", "passed": True},
    ]


@pytest.mark.parametrize("exit_code", [1, None], ids=["tests failed", "no test command"])
def test_tests_pass_only_with_exit_code_0(exit_code):
    assert correctness([{"type": "testsPass"}], SUMMARY, exit_code) == [{"type": "testsPass", "passed": False}]


def test_an_error_rate_above_the_limit_fails():
    noisy = {"metrics": {**SUMMARY["metrics"], "http_req_failed": {"passes": 120, "fails": 5880, "value": 0.02}}}

    assert correctness([{"type": "maxErrorRate", "value": 0.01}], noisy, 0) == [
        {"type": "maxErrorRate", "passed": False, "observed": 0.02}]


def test_one_response_with_the_wrong_status_fails_the_contract_check():
    one_off = {"metrics": {**SUMMARY["metrics"], "checks": {"passes": 5999, "fails": 1, "value": 0.9998}}}

    assert correctness([{"type": "responseMatchesContract"}], one_off, 0) == [
        {"type": "responseMatchesContract", "passed": False}]
