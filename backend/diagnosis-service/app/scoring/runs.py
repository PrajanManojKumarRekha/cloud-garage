"""Check BenchmarkResult runs before they are scored.

The contract leaves rules across records to the step that reads them: run numbers
are unique per variant, metrics and correctness checks match the spec, and the
seed is the spec's seed + run number - 1 (the formula storage also enforces).
"""

import math
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from jsonschema import ValidationError

from app.spec.contracts import load_validator
from app.spec.validation import SpecProblem, _format_path, _plain_message

BENCHMARK_RESULT_SCHEMA = "benchmark-result.schema.json"


class ScoringInputInvalid(Exception):
    """Raised when the benchmark runs cannot be scored."""

    def __init__(self, problems: list[SpecProblem]) -> None:
        self.problems = problems
        lines = [f"- {problem.path}: {problem.message}" for problem in problems]
        super().__init__("Invalid benchmark runs. Problems:\n" + "\n".join(lines))


def _schema_problems(index: int, error: ValidationError) -> list[SpecProblem]:
    location = ["runs", index, *error.absolute_path]
    if error.validator == "required":
        return [
            SpecProblem(_format_path([*location, name]), f"'{name}' is a required property")
            for name in error.validator_value
            if name not in error.instance
        ]
    if error.validator == "additionalProperties":
        return [
            SpecProblem(_format_path([*location, name]), f"'{name}' is not an allowed property")
            for name in error.instance
            if name not in error.schema.get("properties", {})
        ]
    return [SpecProblem(_format_path(location), _plain_message(error))]


def _metric_problems(path: str, metrics: dict, spec: dict) -> list[SpecProblem]:
    expected = spec["metrics"]
    problems = [SpecProblem(path, f"metric '{name}' is missing") for name in expected if name not in metrics]
    problems += [SpecProblem(path, f"metric '{name}' is not in the spec") for name in metrics if name not in expected]
    return problems


def _check_problems(path: str, correctness: list, spec: dict) -> list[SpecProblem]:
    gate = Counter(check["type"] for check in spec["correctnessGate"])
    supplied = Counter(check["type"] for check in correctness)
    problems: list[SpecProblem] = []
    for name, wanted in gate.items():
        got = supplied[name]
        if got == 0:
            problems.append(SpecProblem(path, f"check '{name}' from the spec's gate is missing"))
        elif got != wanted:
            problems.append(SpecProblem(
                path, f"check '{name}' appears {got} times but the spec's gate has it {wanted} time"
                + ("" if wanted == 1 else "s")))
    problems += [SpecProblem(path, f"check '{name}' is not in the spec's gate") for name in supplied if name not in gate]
    return problems


def _record_problems(index: int, run: dict, spec: dict, seen: set) -> list[SpecProblem]:
    path = f"runs[{index}]"
    problems: list[SpecProblem] = []
    variant, number = run["variantId"], run["runNumber"]
    if (variant, number) in seen:
        problems.append(SpecProblem(path, f"run {number} of {variant} appears more than once"))
    seen.add((variant, number))
    if number > spec["runs"]:
        problems.append(SpecProblem(f"{path}.runNumber",
                                    f"run number {number} is above the {spec['runs']} runs the spec asks for"))
    expected_seed = spec["seed"] + number - 1
    if run["seed"] != expected_seed:
        problems.append(SpecProblem(
            f"{path}.seed",
            f"seed {run['seed']} should be {expected_seed} (the spec's seed {spec['seed']} + run number {number} - 1)"))
    if run["outcome"] == "ok":
        problems += _metric_problems(f"{path}.metrics", run["metrics"], spec)
        problems += _check_problems(f"{path}.correctness", run["correctness"], spec)
        problems += _finite_problems(path, run)
    return problems


def _finite_problems(path: str, run: dict) -> list[SpecProblem]:
    """JSON parsers accept NaN and Infinity and the schema's minimum lets them through; scoring cannot use them."""
    numbers = [(f"{path}.metrics.{name}", value) for name, value in run["metrics"].items()]
    numbers += [(f"{path}.correctness[{index}].observed", check["observed"])
                for index, check in enumerate(run["correctness"]) if "observed" in check]
    return [SpecProblem(where, "must be a finite number") for where, value in numbers if not math.isfinite(value)]


def check_runs(spec: dict, runs: Sequence[dict], contracts_dir: Path | None = None) -> list[SpecProblem]:
    """Return every problem with the runs; an empty list means they can be scored.

    `spec` must already be a valid benchmark spec (it comes from a locked spec).
    A run that breaks its own schema is reported for that and skipped by the
    rules across records.
    """
    if not isinstance(runs, list):
        return [SpecProblem("runs", "must be a list")]
    validator = load_validator(BENCHMARK_RESULT_SCHEMA, contracts_dir)
    problems: list[SpecProblem] = []
    seen: set = set()
    for index, run in enumerate(runs):
        errors = list(validator.iter_errors(run))
        if errors:
            for error in errors:
                problems += _schema_problems(index, error)
            continue
        problems += _record_problems(index, run, spec, seen)
    return sorted(set(problems), key=lambda problem: (problem.path, problem.message))
