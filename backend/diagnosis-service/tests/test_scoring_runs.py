"""Checks on BenchmarkResult runs that the contract leaves to the scoring step."""

import math

import pytest

from app.scoring.runs import ScoringInputInvalid, check_runs
from app.spec import SpecProblem
from scoring_fixtures import all_runs, make_run, make_spec


def problems_for(runs, spec=None) -> list[tuple[str, str]]:
    return [(problem.path, problem.message) for problem in check_runs(spec or make_spec(), runs)]


def test_valid_runs_have_no_problems():
    assert problems_for(all_runs()) == []


def test_two_mistakes_are_both_reported():
    runs = all_runs()
    runs.append(make_run("sandboxA", 2))
    del runs[0]["metrics"]["throughput"]

    assert problems_for(runs) == [
        ("runs[0].metrics", "metric 'throughput' is missing"),
        ("runs[12]", "run 2 of sandboxA appears more than once"),
    ]


def test_run_number_above_the_spec_is_reported():
    runs = all_runs()
    runs.append(make_run("solo", 4))

    assert problems_for(runs) == [("runs[12].runNumber", "run number 4 is above the 3 runs the spec asks for")]


def test_a_metric_not_in_the_spec_is_reported():
    runs = all_runs()
    runs[4]["metrics"]["latencyP99"] = 410.0

    assert problems_for(runs) == [("runs[4].metrics", "metric 'latencyP99' is not in the spec")]


def test_a_missing_correctness_check_is_reported():
    runs = all_runs()
    runs[5]["correctness"] = runs[5]["correctness"][:1]

    assert problems_for(runs) == [("runs[5].correctness", "check 'maxErrorRate' from the spec's gate is missing")]


def test_an_extra_or_repeated_correctness_check_is_reported():
    runs = all_runs()
    runs[1]["correctness"].append({"type": "testsPass", "passed": True})
    runs[2]["correctness"].append({"type": "responseMatchesContract", "passed": True})

    assert problems_for(runs) == [
        ("runs[1].correctness", "check 'testsPass' appears 2 times but the spec's gate has it 1 time"),
        ("runs[2].correctness", "check 'responseMatchesContract' is not in the spec's gate"),
    ]


def test_seed_follows_the_agreed_formula():
    runs = all_runs()
    runs[10]["seed"] = 99  # solo, run 2

    assert problems_for(runs) == [("runs[10].seed", "seed 99 should be 43 (the spec's seed 42 + run number 2 - 1)")]


def test_a_source_outside_the_contract_is_reported():
    runs = all_runs()
    runs[3]["source"] = "container"

    assert problems_for(runs) == [("runs[3].source", "'container' is not one of: simulated, sandbox")]


def test_a_missing_required_field_is_reported():
    runs = all_runs()
    del runs[6]["finishedAt"]

    assert problems_for(runs) == [("runs[6].finishedAt", "'finishedAt' is a required property")]


@pytest.mark.parametrize("value", [math.nan, math.inf])
def test_a_metric_that_is_not_finite_is_reported(value):
    runs = all_runs()
    runs[2]["metrics"]["latencyP95"] = value

    assert problems_for(runs) == [("runs[2].metrics.latencyP95", "must be a finite number")]


def test_an_observed_value_that_is_not_finite_is_reported():
    runs = all_runs()
    runs[3]["correctness"][1]["observed"] = math.nan

    assert problems_for(runs) == [("runs[3].correctness[1].observed", "must be a finite number")]


def test_an_errored_run_needs_no_metrics():
    runs = all_runs()
    runs[7] = make_run("sandboxB", 2, outcome="errored")

    assert problems_for(runs) == []


def test_runs_must_be_a_list():
    assert problems_for({"runs": []}) == [("runs", "must be a list")]


def test_results_are_sorted_by_path_then_message():
    runs = all_runs()
    runs[11]["seed"] = 7
    runs[2]["metrics"]["latencyP99"] = 1.0
    del runs[2]["metrics"]["throughput"]

    paths = problems_for(runs)
    assert paths == sorted(paths)
    assert len(paths) == 3


def test_scoring_input_invalid_lists_every_problem():
    error = ScoringInputInvalid([SpecProblem("runs[0].seed", "seed 1 should be 42"), SpecProblem("runs", "must be a list")])

    assert error.problems[0].path == "runs[0].seed"
    assert str(error) == "Invalid benchmark runs. Problems:\n- runs[0].seed: seed 1 should be 42\n- runs: must be a list"


@pytest.mark.parametrize("variant", ["baseline", "sandboxA", "sandboxB", "solo"])
def test_any_variant_can_be_checked(variant):
    assert problems_for([make_run(variant, 1)]) == []
