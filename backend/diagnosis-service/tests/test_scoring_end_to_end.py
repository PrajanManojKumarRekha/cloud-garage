"""score_variants: locked spec + benchmark runs in, a contract-valid DiagnosisResult out."""

import copy
import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from app.scoring.runs import ScoringInputInvalid
from app.scoring.scoring import score_variants
from app.spec import LockedSpec, SpecHashMismatch
from app.spec.locking import hash_spec
from app.spec.contracts import load_validator
from scoring_fixtures import make_locked, make_run, make_spec

SERVICE_DIR = Path(__file__).resolve().parents[1]
P95 = {"baseline": (482, 470, 495), "sandboxA": (212, 205, 220), "sandboxB": (265, 258, 272), "solo": (331, 325, 338)}


def runs_for(p95=None, skip=(), **kwargs) -> list[dict]:
    table = p95 or P95
    return [make_run(variant, number, p95=float(value), **kwargs)
            for variant, values in table.items() if variant not in skip
            for number, value in enumerate(values, start=1)]


def contract_problems(result: dict) -> list[str]:
    return [error.message for error in load_validator("diagnosis-result.schema.json").iter_errors(result)]


def by_id(result: dict) -> dict:
    return {summary["variantId"]: summary for summary in result["variants"]}


def test_four_variants_one_winner():
    locked = make_locked()

    result = score_variants(locked, runs_for())

    assert contract_problems(result) == []
    assert result["decision"] == {"result": "winner", "variantIds": ["sandboxA"]}
    assert [summary["variantId"] for summary in result["variants"]] == ["baseline", "sandboxA", "sandboxB", "solo"]
    assert result["specHash"] == locked.spec_hash
    assert result["runsPerVariant"] == 3
    assert result["source"] == "simulated"
    assert result["workloadKind"] == "synthetic"
    assert all(summary["disposition"] == "scored" for summary in result["variants"])
    assert "sandboxA" in result["explanation"]


def test_runs_in_any_order_give_the_same_result():
    runs = runs_for()

    assert score_variants(make_locked(), list(reversed(runs))) == score_variants(make_locked(), runs)


def test_pre_run_failure_is_not_benchmarked():
    result = score_variants(make_locked(), runs_for(skip=("solo",)), failed_before_run={"solo": ["testsPass"]})

    assert contract_problems(result) == []
    assert by_id(result)["solo"] == {"variantId": "solo", "disposition": "notBenchmarked", "runCount": 0,
                                     "failedChecks": ["testsPass"]}


def test_variant_with_no_records_is_insufficient():
    result = score_variants(make_locked(), runs_for(skip=("sandboxB",)))

    assert contract_problems(result) == []
    assert by_id(result)["sandboxB"] == {"variantId": "sandboxB", "disposition": "insufficientRuns", "runCount": 0}


def test_every_variant_over_the_constraint_gives_no_valid_variant():
    result = score_variants(make_locked(), runs_for(error_rate=0.02))

    assert contract_problems(result) == []
    assert result["decision"] == {"result": "noValidVariant", "variantIds": []}
    assert all(summary["disposition"] == "violatedConstraint" for summary in result["variants"])


def test_no_runs_at_all_is_still_a_valid_result():
    result = score_variants(make_locked(), [])

    assert contract_problems(result) == []
    assert result["source"] == "simulated"
    assert result["decision"]["result"] == "noValidVariant"


def test_a_tampered_spec_is_refused():
    locked = make_locked()
    locked.spec["runs"] = 5

    with pytest.raises(SpecHashMismatch):
        score_variants(locked, runs_for())


def test_bad_runs_raise_with_every_problem():
    runs = runs_for()
    runs.append(make_run("sandboxA", 2))
    del runs[0]["metrics"]["throughput"]

    with pytest.raises(ScoringInputInvalid) as caught:
        score_variants(make_locked(), runs)

    assert [(p.path, p.message) for p in caught.value.problems] == [
        ("runs[0].metrics", "metric 'throughput' is missing"),
        ("runs[12]", "run 2 of sandboxA appears more than once"),
    ]


def test_bad_pre_run_failures_are_reported():
    with pytest.raises(ScoringInputInvalid) as caught:
        score_variants(make_locked(), runs_for(skip=("solo",)),
                       failed_before_run={"sandboxA": ["testsPass"], "nightly": ["testsPass"], "solo": ["speed"]})

    assert [(p.path, p.message) for p in caught.value.problems] == [
        ("failed_before_run.nightly", "'nightly' is not a variant"),
        ("failed_before_run.sandboxA", "sandboxA has benchmark runs, so it cannot have failed before any run"),
        ("failed_before_run.solo", "check 'speed' is not in the spec's gate"),
    ]


def locked_without_checks(spec: dict) -> LockedSpec:
    """A lock anyone could build: a correct hash over a spec that breaks the rules the schema cannot express."""
    return LockedSpec(spec=spec, spec_hash=hash_spec(spec), locked_at="2026-10-29T10:00:00Z")


@pytest.mark.parametrize("override, path", [
    ({"weights": {"latencyP50": 1}}, "spec.weights.latencyP50"),
    ({"primaryMetric": {"metric": "latencyP50", "direction": "min"}}, "spec.primaryMetric.metric"),
    ({"constraints": [{"metric": "latencyP50", "operator": "lt", "threshold": 1}]}, "spec.constraints[0].metric"),
])
def test_a_spec_breaking_its_cross_field_rules_is_an_input_problem(override, path):
    with pytest.raises(ScoringInputInvalid) as caught:
        score_variants(locked_without_checks(make_spec(**override)), runs_for())

    assert [(p.path, p.message) for p in caught.value.problems] == [
        (path, "'latencyP50' is not one of the measured metrics (latencyP95, throughput, errorRate)")]


@pytest.mark.parametrize("override", [
    {"constraints": [{"metric": "errorRate", "operator": "lt", "threshold": math.nan}]},
    {"weights": {"latencyP95": math.inf, "throughput": 2, "errorRate": 1}},
    {"seed": 2**60},
])
def test_spec_numbers_that_cannot_be_hashed_are_an_input_problem(override):
    locked = LockedSpec(spec=make_spec(**override), spec_hash="sha256:" + "0" * 64, locked_at="2026-10-29T10:00:00Z")

    with pytest.raises(ScoringInputInvalid) as caught:
        score_variants(locked, runs_for())

    assert [(p.path, p.message) for p in caught.value.problems] == [
        ("spec", "has a number that cannot be hashed: not finite, or an integer above 2^53")]


def test_numbers_too_large_to_score_are_an_input_problem():
    runs = runs_for()
    for run in runs:
        run["metrics"]["throughput"] = 1e308 if run["runNumber"] % 2 else 0.0

    with pytest.raises(ScoringInputInvalid) as caught:
        score_variants(make_locked(), runs)

    assert [(p.path, p.message) for p in caught.value.problems] == [("runs", "numbers are too large to score")]


def test_same_input_gives_the_same_result():
    assert score_variants(make_locked(), runs_for()) == score_variants(make_locked(), runs_for())


def test_result_survives_a_json_round_trip():
    result = score_variants(make_locked(), runs_for())

    assert json.loads(json.dumps(result)) == result


def test_runs_are_not_modified():
    runs = runs_for()
    before = copy.deepcopy(runs)

    score_variants(make_locked(), runs)

    assert runs == before


TIE = {"baseline": (482, 470, 495), "sandboxA": (212, 205, 220), "sandboxB": (265, 258, 272), "solo": (214, 209, 218)}


@pytest.mark.parametrize("case", ["winner", "tie", "noValidVariant", "mixed"])
def test_result_satisfies_the_rules_storage_checks(case):
    """The checks app/storage/results.py makes in complete_diagnosis (it needs Postgres, so not run here)."""
    spec = make_spec()
    failed_before_run = None
    if case == "winner":
        runs = runs_for()
    elif case == "tie":
        runs = runs_for(TIE)
    elif case == "noValidVariant":
        runs = runs_for(error_rate=0.02)
    else:
        runs = runs_for(skip=("solo", "sandboxB")) + [make_run("sandboxB", 1)]
        runs[0]["correctness"][0]["passed"] = False
        failed_before_run = {"solo": ["testsPass"]}

    result = score_variants(make_locked(spec), runs, failed_before_run=failed_before_run)

    assert contract_problems(result) == []
    ok_counts = Counter(run["variantId"] for run in runs if run["outcome"] == "ok")
    gate = {check["type"] for check in spec["correctnessGate"]}
    scored = {s["variantId"] for s in result["variants"] if s["disposition"] == "scored"}
    for summary in result["variants"]:
        assert summary["runCount"] == ok_counts[summary["variantId"]]
        assert set(summary.get("failedChecks", [])) <= gate
        assert set(summary.get("metrics", {})) <= set(spec["metrics"])
        if summary["disposition"] == "notBenchmarked":
            assert summary["variantId"] not in {run["variantId"] for run in runs}
    assert set(result["decision"]["variantIds"]) <= scored
    assert (result["decision"]["result"] == "noValidVariant") == (not scored)
    assert result["runsPerVariant"] == spec["runs"]
    assert {s["variantId"] for s in result["variants"]} == {"baseline", "sandboxA", "sandboxB", "solo"}


def test_tie_case_is_a_tie():
    result = score_variants(make_locked(), runs_for(TIE))

    assert result["decision"] == {"result": "tie", "variantIds": ["sandboxA", "solo"]}


NO_STORAGE_OR_PROVIDERS = ("app.storage", "app.llm.providers", "app.llm.factory", "app.llm.fallback",
                           "sqlalchemy", "alembic", "google.generativeai", "openai")
HTTP_ADAPTER = "api"


def loaded_after_importing(modules: list[str]) -> list[str]:
    """Import the given app.scoring modules in a fresh process and return every module it loaded."""
    code = (
        "import importlib, sys\n"
        f"for name in {modules!r}:\n"
        "    importlib.import_module('app.scoring.' + name)\n"
        "print('\\n'.join(sys.modules))\n"
    )
    done = subprocess.run([sys.executable, "-c", code], cwd=SERVICE_DIR, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return done.stdout.split()


def scoring_modules() -> list[str]:
    import pkgutil

    import app.scoring

    return [module.name for module in pkgutil.iter_modules(app.scoring.__path__)]


def test_scoring_logic_does_not_pull_in_web_storage_or_providers():
    """CI boundary check: everything except the HTTP adapter is plain Python on top of app.spec."""
    core = [name for name in scoring_modules() if name != HTTP_ADAPTER]

    loaded = loaded_after_importing(core)

    assert core and HTTP_ADAPTER not in core
    assert [m for m in loaded if m.startswith((*NO_STORAGE_OR_PROVIDERS, "fastapi", "app.scoring.api"))] == []


def test_the_http_adapter_does_not_pull_in_storage_or_providers():
    loaded = loaded_after_importing([HTTP_ADAPTER])

    assert [m for m in loaded if m.startswith(NO_STORAGE_OR_PROVIDERS)] == []
