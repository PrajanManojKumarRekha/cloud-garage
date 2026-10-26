"""Benchmark spec validation against the shared contract in contracts/."""

import pytest

from app.spec.validation import SpecValidationError, require_valid_spec, validate_spec

VALID_SPEC = {
    "schemaVersion": "1.0",
    "name": "Checkout latency",
    "metrics": ["latencyP95", "errorRate"],
    "primaryMetric": {"metric": "latencyP95", "direction": "min"},
    "weights": {"latencyP95": 1, "errorRate": 0.5},
    "constraints": [{"metric": "errorRate", "operator": "lt", "threshold": 0.01}],
    "correctnessGate": [{"type": "testsPass"}, {"type": "maxErrorRate", "value": 0.01}],
    "workload": {"durationSeconds": 60, "virtualUsers": 10},
    "runs": 3,
    "seed": 0,
    "unscored": [],
}


def test_valid_spec_is_returned():
    spec = require_valid_spec(VALID_SPEC)

    assert spec["primaryMetric"]["metric"] == "latencyP95"


METRIC_LIST = "latencyP50, latencyP95, latencyP99, throughput, errorRate"
GATE_MESSAGE = "must be a testsPass, maxErrorRate or responseMatchesContract check"

PLAIN_MESSAGES = [
    ({"runs": 2}, "runs", "must be at least 3 (got 2)"),
    ({"runs": 6}, "runs", "must be at most 5 (got 6)"),
    ({"runs": "three"}, "runs", "must be an integer (got 'three')"),
    ({"seed": -1}, "seed", "must be at least 0 (got -1)"),
    ({"name": ""}, "name", "must not be empty"),
    ({"schemaVersion": "2.0"}, "schemaVersion", "must be '1.0' (got '2.0')"),
    ({"metrics": []}, "metrics", "must have at least 1 item"),
    ({"weights": {}}, "weights", "must have at least 1 entry"),
    ({"weights": {"latencyP95": 0}}, "weights.latencyP95", "must be greater than 0 (got 0)"),
    ({"weights": {"latencyP95": 1, "bogus": 2}}, "weights.bogus", f"'bogus' is not one of: {METRIC_LIST}"),
    (
        {"primaryMetric": {"metric": "latencyP95", "direction": "up"}},
        "primaryMetric.direction",
        "'up' is not one of: min, max",
    ),
    ({"workload": {"durationSeconds": 0, "virtualUsers": 10}}, "workload.durationSeconds", "must be at least 1 (got 0)"),
    ({"correctnessGate": []}, "correctnessGate", "must have at least 1 item"),
    ({"correctnessGate": [{"type": "nope"}]}, "correctnessGate[0]", GATE_MESSAGE),
]


@pytest.mark.parametrize(("change", "path", "message"), PLAIN_MESSAGES)
def test_messages_are_plain(change, path, message):
    problems = validate_spec({**VALID_SPEC, **change})

    assert [(problem.path, problem.message) for problem in problems] == [(path, message)]


def test_duplicate_metrics_are_reported_in_plain_words():
    problems = validate_spec({**P95_ONLY, "metrics": ["latencyP95", "latencyP95"]})

    assert [(problem.path, problem.message) for problem in problems] == [
        ("metrics", "must not contain duplicates")
    ]


def test_spec_that_is_not_an_object_is_one_root_problem():
    problems = validate_spec([])

    assert [(problem.path, problem.message) for problem in problems] == [("(root)", "must be an object")]


def test_bad_spec_raises_with_the_same_problems_as_validate_spec():
    spec = {**VALID_SPEC, "runs": 2, "colour": "red"}

    with pytest.raises(SpecValidationError) as raised:
        require_valid_spec(spec)

    assert raised.value.problems == validate_spec(spec)
    assert len(raised.value.problems) == 2


def test_error_text_lists_every_path_and_message():
    spec = {**VALID_SPEC, "runs": 2, "colour": "red"}

    with pytest.raises(SpecValidationError) as raised:
        require_valid_spec(spec)

    text = str(raised.value)
    assert "- colour: 'colour' is not an allowed property" in text
    assert "- runs: must be at least 3 (got 2)" in text


def test_reports_every_problem_in_one_call():
    spec = {**VALID_SPEC, "runs": 2}
    del spec["seed"]

    problems = validate_spec(spec)

    assert [problem.path for problem in problems] == ["runs", "seed"]


def test_path_points_into_list_items():
    bad_constraint = {"metric": "errorRate", "operator": "lt", "threshold": "fast"}
    spec = {**VALID_SPEC, "constraints": [VALID_SPEC["constraints"][0], bad_constraint]}

    problems = validate_spec(spec)

    assert [problem.path for problem in problems] == ["constraints[1].threshold"]


def test_missing_nested_field_points_at_the_field():
    spec = {**VALID_SPEC, "workload": {"durationSeconds": 60}}

    problems = validate_spec(spec)

    assert [problem.path for problem in problems] == ["workload.virtualUsers"]


def test_unknown_key_points_at_the_key():
    spec = {**VALID_SPEC, "colour": "red"}

    problems = validate_spec(spec)

    assert [problem.path for problem in problems] == ["colour"]


P95_ONLY = {
    **VALID_SPEC,
    "metrics": ["latencyP95"],
    "weights": {"latencyP95": 1},
    "constraints": [],
}


def test_primary_metric_must_be_measured():
    spec = {**P95_ONLY, "primaryMetric": {"metric": "latencyP99", "direction": "min"}}

    problems = validate_spec(spec)

    assert [problem.path for problem in problems] == ["primaryMetric.metric"]
    assert "latencyP99" in problems[0].message
    assert "latencyP95" in problems[0].message


def test_every_weight_must_be_for_a_measured_metric():
    spec = {**P95_ONLY, "weights": {"latencyP95": 1, "throughput": 2}}

    problems = validate_spec(spec)

    assert [problem.path for problem in problems] == ["weights.throughput"]


def test_every_constraint_must_be_on_a_measured_metric():
    ok = {"metric": "latencyP95", "operator": "lt", "threshold": 500}
    bad = {"metric": "throughput", "operator": "gt", "threshold": 100}
    spec = {**P95_ONLY, "constraints": [ok, bad]}

    problems = validate_spec(spec)

    assert [problem.path for problem in problems] == ["constraints[1].metric"]


def test_unknown_primary_metric_gets_one_problem_not_two():
    spec = {**P95_ONLY, "primaryMetric": {"metric": "bogus", "direction": "min"}}

    problems = validate_spec(spec)

    assert [problem.path for problem in problems] == ["primaryMetric.metric"]
    assert "measured" not in problems[0].message


def test_unknown_weight_metric_gets_one_problem_not_two():
    spec = {**P95_ONLY, "weights": {"latencyP95": 1, "bogus": 2}}

    problems = validate_spec(spec)

    assert len(problems) == 1
    assert "bogus" in problems[0].message
    assert "measured" not in problems[0].message


def test_cross_field_problems_are_reported_together():
    spec = {
        **P95_ONLY,
        "primaryMetric": {"metric": "latencyP99", "direction": "min"},
        "weights": {"latencyP95": 1, "throughput": 2},
        "constraints": [{"metric": "errorRate", "operator": "lt", "threshold": 0.01}],
    }

    problems = validate_spec(spec)

    assert [problem.path for problem in problems] == [
        "constraints[0].metric",
        "primaryMetric.metric",
        "weights.throughput",
    ]


def test_cross_field_rules_are_skipped_when_metrics_is_malformed():
    spec = {**P95_ONLY, "metrics": "latencyP95"}

    problems = validate_spec(spec)

    assert [problem.path for problem in problems] == ["metrics"]


def test_unknown_nested_key_points_at_the_key():
    spec = {**VALID_SPEC, "workload": {**VALID_SPEC["workload"], "gpus": 2}}

    problems = validate_spec(spec)

    assert [problem.path for problem in problems] == ["workload.gpus"]
