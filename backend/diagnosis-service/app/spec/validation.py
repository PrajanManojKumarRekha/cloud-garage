"""Check a candidate benchmark spec against the shared contract."""

import json
from dataclasses import dataclass
from pathlib import Path

from jsonschema import ValidationError

from app.spec.contracts import check_contracts_dir, load_benchmark_spec_validator, load_metric_names


@dataclass(frozen=True)
class SpecProblem:
    """One thing wrong with a spec: where it is and what to change."""

    path: str
    message: str


class SpecValidationError(Exception):
    """Raised for a spec with at least one problem; `problems` lists all of them."""

    def __init__(self, problems: list[SpecProblem]) -> None:
        self.problems = problems
        lines = [f"- {problem.path}: {problem.message}" for problem in problems]
        super().__init__("Invalid benchmark spec:\n" + "\n".join(lines))


def _format_path(parts: list) -> str:
    """Join path parts as `constraints[1].metric`; an empty path is the whole spec."""
    path = ""
    for part in parts:
        if isinstance(part, int):
            path += f"[{part}]"
        else:
            path += f".{part}" if path else str(part)
    return path or "(root)"


_TYPE_NAMES = {
    "integer": "an integer",
    "number": "a number",
    "string": "a string",
    "array": "a list",
    "object": "an object",
    "boolean": "true or false",
}


def _show(value: object) -> str:
    return f"'{value}'" if isinstance(value, str) else json.dumps(value)


def _got(value: object) -> str:
    """Echo a scalar the model sent; lists and objects are too long to repeat."""
    return "" if isinstance(value, (dict, list)) else f" (got {_show(value)})"


def _plain_message(error: ValidationError) -> str:
    """Rewrite a jsonschema error as a short instruction; unknown rules keep jsonschema's text."""
    rule, limit, value = error.validator, error.validator_value, error.instance
    if rule == "type":
        names = [limit] if isinstance(limit, str) else limit
        return "must be " + " or ".join(_TYPE_NAMES.get(name, name) for name in names) + _got(value)
    if rule == "enum":
        return f"{_show(value)} is not one of: {', '.join(str(option) for option in limit)}"
    if rule == "const":
        return f"must be {_show(limit)}{_got(value)}"
    if rule == "minimum":
        return f"must be at least {limit}{_got(value)}"
    if rule == "maximum":
        return f"must be at most {limit}{_got(value)}"
    if rule == "exclusiveMinimum":
        return f"must be greater than {limit}{_got(value)}"
    if rule == "minLength":
        return "must not be empty" if limit == 1 else f"must be at least {limit} characters"
    if rule == "maxLength":
        return f"must be at most {limit} characters"
    if rule == "minItems":
        return f"must have at least {limit} {'item' if limit == 1 else 'items'}"
    if rule == "uniqueItems":
        return "must not contain duplicates"
    if rule == "minProperties":
        return f"must have at least {limit} {'entry' if limit == 1 else 'entries'}"
    if rule == "oneOf":
        kinds = [branch.get("properties", {}).get("type", {}).get("const") for branch in limit]
        if all(isinstance(kind, str) for kind in kinds):
            return f"must be a {', '.join(kinds[:-1])} or {kinds[-1]} check"
        return "does not match any allowed form"
    return error.message


def _cross_field_problems(raw: object, metric_names: list[str]) -> list[SpecProblem]:
    """Check that every metric the spec refers to is one it measures.

    JSON Schema cannot express this. Skipped when `metrics` is not a list, so a
    malformed spec reports its real problem without extra noise. Names that are
    not real metrics are left to the schema's own error, so each gets one line.
    """
    if not isinstance(raw, dict) or not isinstance(raw.get("metrics"), list):
        return []
    measured = [metric for metric in raw["metrics"] if isinstance(metric, str)]
    if not measured:
        return []

    def unmeasured(path: str, metric: object) -> list[SpecProblem]:
        if not isinstance(metric, str) or metric in measured or metric not in metric_names:
            return []
        return [SpecProblem(path, f"'{metric}' is not one of the measured metrics ({', '.join(measured)})")]

    problems: list[SpecProblem] = []
    primary = raw.get("primaryMetric")
    if isinstance(primary, dict):
        problems += unmeasured("primaryMetric.metric", primary.get("metric"))
    weights = raw.get("weights")
    if isinstance(weights, dict):
        for metric in weights:
            problems += unmeasured(f"weights.{metric}", metric)
    constraints = raw.get("constraints")
    if isinstance(constraints, list):
        for index, constraint in enumerate(constraints):
            if isinstance(constraint, dict):
                problems += unmeasured(f"constraints[{index}].metric", constraint.get("metric"))
    return problems


def validate_spec(raw: dict, contracts_dir: Path | None = None) -> list[SpecProblem]:
    """Return every problem with the spec; an empty list means it is valid."""
    directory = check_contracts_dir(contracts_dir)
    problems: set[SpecProblem] = set()
    for error in load_benchmark_spec_validator(directory).iter_errors(raw):
        location = list(error.absolute_path)
        if error.validator == "required":
            for name in error.validator_value:
                if name not in error.instance:
                    problems.add(SpecProblem(_format_path([*location, name]), f"'{name}' is a required property"))
        elif error.validator == "additionalProperties":
            for name in error.instance:
                if name not in error.schema.get("properties", {}):
                    problems.add(SpecProblem(_format_path([*location, name]), f"'{name}' is not an allowed property"))
        else:
            if "propertyNames" in error.schema_path:
                location.append(error.instance)
            problems.add(SpecProblem(_format_path(location), _plain_message(error)))
    problems.update(_cross_field_problems(raw, load_metric_names(directory)))
    return sorted(problems, key=lambda problem: (problem.path, problem.message))


def require_valid_spec(raw: dict, contracts_dir: Path | None = None) -> dict:
    """Return the spec if it has no problems, else raise SpecValidationError."""
    problems = validate_spec(raw, contracts_dir)
    if problems:
        raise SpecValidationError(problems)
    return raw
