"""One variant's disposition, medians, variance and constraint check."""

from app.scoring.summary import METRIC_BETTER, summarize_variant
from scoring_fixtures import make_run, make_spec


def ok_runs(variant="sandboxA", p95s=(300.0, 300.0, 300.0), **kwargs) -> list[dict]:
    return [make_run(variant, number, p95=p95, **kwargs) for number, p95 in enumerate(p95s, start=1)]


def test_failed_before_any_run_is_not_benchmarked():
    summary = summarize_variant(make_spec(), "solo", [], failed_before_run=("testsPass",))

    assert summary == {"variantId": "solo", "disposition": "notBenchmarked", "runCount": 0, "failedChecks": ["testsPass"]}


def test_fewer_than_three_ok_runs_is_insufficient():
    runs = ok_runs()[:2] + [make_run("sandboxA", 3, outcome="errored")]

    summary = summarize_variant(make_spec(), "sandboxA", runs)

    assert summary == {"variantId": "sandboxA", "disposition": "insufficientRuns", "runCount": 2}


def test_all_runs_errored_is_insufficient_with_zero_runs():
    runs = [make_run("sandboxB", number, outcome="errored") for number in (1, 2, 3)]

    summary = summarize_variant(make_spec(), "sandboxB", runs)

    assert summary == {"variantId": "sandboxB", "disposition": "insufficientRuns", "runCount": 0}


def test_no_runs_at_all_is_insufficient():
    assert summarize_variant(make_spec(), "baseline", []) == {
        "variantId": "baseline", "disposition": "insufficientRuns", "runCount": 0}


def test_any_failed_check_in_any_ok_run_fails_correctness():
    runs = ok_runs()
    runs[1] = make_run("sandboxA", 2, tests_pass=False)

    summary = summarize_variant(make_spec(), "sandboxA", runs)

    assert summary == {"variantId": "sandboxA", "disposition": "failedCorrectness", "runCount": 3,
                       "failedChecks": ["testsPass"]}


def test_failed_checks_follow_the_gate_order_without_repeats():
    runs = ok_runs()
    for run in runs:
        run["correctness"] = [{"type": "testsPass", "passed": False},
                              {"type": "maxErrorRate", "passed": False, "observed": 0.2}]

    summary = summarize_variant(make_spec(), "sandboxA", runs)

    assert summary["failedChecks"] == ["testsPass", "maxErrorRate"]


def test_a_check_listed_twice_in_the_gate_is_reported_once():
    spec = make_spec(correctnessGate=[{"type": "testsPass"}, {"type": "testsPass"}])
    runs = ok_runs(tests_pass=False)
    for run in runs:
        run["correctness"] = [{"type": "testsPass", "passed": False}, {"type": "testsPass", "passed": False}]

    assert summarize_variant(spec, "sandboxA", runs)["failedChecks"] == ["testsPass"]


def test_not_benchmarked_failed_checks_follow_the_gate_order():
    summary = summarize_variant(make_spec(), "solo", [], failed_before_run=("maxErrorRate", "testsPass", "testsPass"))

    assert summary["failedChecks"] == ["testsPass", "maxErrorRate"]


def test_constraint_broken_by_the_median_is_a_violation():
    spec = make_spec(constraints=[{"metric": "latencyP95", "operator": "lt", "threshold": 300}])

    summary = summarize_variant(spec, "sandboxA", ok_runs(p95s=(320.0, 300.0, 340.0)))

    assert summary["disposition"] == "violatedConstraint"
    assert summary["runCount"] == 3
    assert summary["violatedConstraints"] == [
        {"metric": "latencyP95", "operator": "lt", "threshold": 300, "observed": 320}]
    assert summary["metrics"]["latencyP95"] == {"median": 320, "variance": 400}
    assert "score" not in summary and "failedChecks" not in summary


def test_each_operator_at_the_threshold():
    runs = ok_runs(p95s=(300.0, 300.0, 300.0))
    outcomes = {}
    for operator in ("lt", "lte", "gt", "gte"):
        spec = make_spec(constraints=[{"metric": "latencyP95", "operator": operator, "threshold": 300}])
        outcomes[operator] = summarize_variant(spec, "sandboxA", runs)["disposition"]

    assert outcomes == {"lt": "violatedConstraint", "lte": "scored", "gt": "violatedConstraint", "gte": "scored"}


def test_each_operator_on_either_side_of_the_threshold():
    below, above = ok_runs(p95s=(290.0,) * 3), ok_runs(p95s=(310.0,) * 3)
    outcomes = {}
    for operator in ("lt", "lte", "gt", "gte"):
        spec = make_spec(constraints=[{"metric": "latencyP95", "operator": operator, "threshold": 300}])
        outcomes[operator] = (summarize_variant(spec, "sandboxA", below)["disposition"],
                              summarize_variant(spec, "sandboxA", above)["disposition"])

    assert outcomes == {
        "lt": ("scored", "violatedConstraint"),
        "lte": ("scored", "violatedConstraint"),
        "gt": ("violatedConstraint", "scored"),
        "gte": ("violatedConstraint", "scored"),
    }


def test_a_variant_inside_every_constraint_is_scored():
    summary = summarize_variant(make_spec(), "sandboxB", ok_runs("sandboxB", p95s=(200.0, 210.0, 230.0)))

    assert summary["disposition"] == "scored"
    assert summary["runCount"] == 3
    assert summary["metrics"] == {
        "latencyP95": {"median": 210, "variance": 233.33333333333334},
        "throughput": {"median": 100, "variance": 0},
        "errorRate": {"median": 0.002, "variance": 0},
    }
    assert "score" not in summary and "inParetoSet" not in summary


def test_errored_runs_are_not_counted():
    runs = ok_runs() + [make_run("sandboxA", 4, outcome="errored")]

    summary = summarize_variant(make_spec(runs=4), "sandboxA", runs)

    assert summary["disposition"] == "scored"
    assert summary["runCount"] == 3


def test_insufficient_runs_wins_over_a_failed_check():
    runs = [make_run("solo", 1, tests_pass=False), make_run("solo", 2)]

    assert summarize_variant(make_spec(), "solo", runs)["disposition"] == "insufficientRuns"


def test_a_failed_check_wins_over_a_broken_constraint():
    spec = make_spec(constraints=[{"metric": "latencyP95", "operator": "lt", "threshold": 100}])
    runs = ok_runs(tests_pass=False)

    assert summarize_variant(spec, "sandboxA", runs)["disposition"] == "failedCorrectness"


def test_runs_are_not_modified():
    runs = ok_runs()
    before = [dict(run) for run in runs]

    summarize_variant(make_spec(), "sandboxA", runs)

    assert runs == before


def test_metric_directions():
    assert METRIC_BETTER == {"latencyP50": "min", "latencyP95": "min", "latencyP99": "min",
                             "errorRate": "min", "throughput": "max"}
