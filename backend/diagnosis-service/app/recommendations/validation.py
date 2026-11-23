"""Check a model-written recommendation list against the shared contract and the project."""

from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from jsonschema import ValidationError

from app.recommendations.context import ProjectContext
from app.recommendations.findings import Finding, find_evidence
from app.spec.contracts import check_contracts_dir, load_metric_names, load_validator
from app.spec.validation import SpecProblem, _format_path, _got, _plain_message

RECOMMENDATION_LIST_SCHEMA = "recommendation-list.schema.json"
RANKS = range(1, 6)
RANK_RULE = "each rank from 1 to 5 must be used once"
UUID_LENGTH = 36


def _message(error: ValidationError) -> str:
    """Spec's plain wording, plus the rules only these contracts use."""
    if error.validator == "maxItems":
        limit = error.validator_value
        return f"must have at most {limit} {'item' if limit == 1 else 'items'}"
    if error.validator == "pattern" and list(error.absolute_path)[-1:] == ["componentId"]:
        return f"must be a UUID{_got(error.instance)}"
    return _plain_message(error)


def _is_rank(value: object) -> bool:
    return type(value) is int and value in RANKS


def _ranks(value: object) -> list[int]:
    """The valid ranks in a synergiesWith or conflictsWith list; anything malformed is the schema's to report."""
    return [rank for rank in value if _is_rank(rank)] if isinstance(value, list) else []


def _looks_like_uuid(value: object) -> bool:
    if not isinstance(value, str) or len(value) != UUID_LENGTH:
        return False
    try:
        int(value.replace("-", ""), 16)
    except ValueError:
        return False
    return value.count("-") == 4


def _rank_problems(items: list) -> list[SpecProblem]:
    """Each rank from 1 to 5 appears once. The schema's `contains` rules say this badly, so they are skipped."""
    used = Counter(item["rank"] for item in items if isinstance(item, dict) and _is_rank(item.get("rank")))
    problems = [
        SpecProblem("recommendations", f"rank {rank} is used {count} times; {RANK_RULE}")
        for rank, count in used.items()
        if count > 1
    ]
    problems += [
        SpecProblem("recommendations", f"rank {rank} is missing; {RANK_RULE}") for rank in RANKS if rank not in used
    ]
    return problems


def _evidence_problems(path: str, item: dict, findings: dict[str, list[Finding]]) -> list[SpecProblem]:
    """Every cited key is a finding, in the bottleneck's component unless the finding has none.

    A key can match findings in several components (the same table name in two databases), so it is enough that one
    of them is in the bottleneck's component.
    """
    evidence = item.get("evidence")
    if not isinstance(evidence, list):
        return []
    bottleneck = item.get("bottleneck")
    component_id = bottleneck.get("componentId") if isinstance(bottleneck, dict) else None
    problems = []
    for index, key in enumerate(evidence):
        if not isinstance(key, str):
            continue
        matches = findings.get(key)
        if not matches:
            problems.append(SpecProblem(f"{path}.evidence[{index}]", f"'{key}' is not a finding for this project"))
        elif isinstance(component_id, str) and not any(
            finding.component_id is None or finding.component_id.lower() == component_id.lower()
            for finding in matches
        ):
            problems.append(SpecProblem(f"{path}.evidence[{index}]",
                                        f"'{key}' is a finding in another component, not the bottleneck's"))
    return problems


def _item_problems(
    path: str, item: dict, known_components: set[str], measured: Sequence[str], metric_names: list[str]
) -> list[SpecProblem]:
    problems: list[SpecProblem] = []
    gain = item.get("expectedGain")
    if isinstance(gain, dict):
        metric = gain.get("metric")
        # A name that is not a real metric is left to the schema's own error, so each gets one line.
        if isinstance(metric, str) and metric in metric_names and metric not in measured:
            problems.append(
                SpecProblem(
                    f"{path}.expectedGain.metric",
                    f"'{metric}' is not one of the measured metrics ({', '.join(measured)})",
                )
            )
    bottleneck = item.get("bottleneck")
    if isinstance(bottleneck, dict):
        component_id = bottleneck.get("componentId")
        if _looks_like_uuid(component_id) and component_id.lower() not in known_components:
            problems.append(
                SpecProblem(f"{path}.bottleneck.componentId", f"'{component_id}' is not a component of this project")
            )

    synergies = _ranks(item.get("synergiesWith"))
    conflicts = _ranks(item.get("conflictsWith"))
    rank = item.get("rank")
    if _is_rank(rank):
        for name, ranks in (("synergiesWith", synergies), ("conflictsWith", conflicts)):
            if rank in ranks:
                problems.append(SpecProblem(f"{path}.{name}", f"must not include its own rank ({rank})"))
    for shared in sorted(set(synergies) & set(conflicts)):
        problems.append(
            SpecProblem(f"{path}.conflictsWith", f"rank {shared} is also in synergiesWith; a rank cannot be both")
        )
    return problems


def _cross_field_problems(
    raw: object, project: ProjectContext, measured: Sequence[str], metric_names: list[str]
) -> list[SpecProblem]:
    """The rules JSON Schema cannot express. Skipped where the shape is wrong, so the schema's own error stands alone."""
    if not isinstance(raw, dict) or not isinstance(raw.get("recommendations"), list):
        return []
    items = raw["recommendations"]
    known_components = {component.id.lower() for component in project.components}
    findings: dict[str, list[Finding]] = {}
    for finding in find_evidence(project):
        findings.setdefault(finding.key, []).append(finding)
    problems = _rank_problems(items)
    for index, item in enumerate(items):
        if isinstance(item, dict):
            path = f"recommendations[{index}]"
            problems += _item_problems(path, item, known_components, measured, metric_names)
            problems += _evidence_problems(path, item, findings)
    return problems


def validate_recommendation_list(
    raw: object, project: ProjectContext, *, measured_metrics: Sequence[str], contracts_dir: Path | None = None
) -> list[SpecProblem]:
    """Return every problem with the model's recommendation list; an empty list means it is valid.

    `measured_metrics` is the metrics of the locked spec the list is ranked against. It has no default, so a
    caller cannot forget it: every expectedGain.metric must be one of them.
    """
    directory = check_contracts_dir(contracts_dir)
    problems: set[SpecProblem] = set()
    for error in load_validator(RECOMMENDATION_LIST_SCHEMA, directory).iter_errors(raw):
        if error.validator == "contains":
            continue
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
            problems.add(SpecProblem(_format_path(location), _message(error)))
    problems.update(_cross_field_problems(raw, project, measured_metrics, load_metric_names(directory)))
    return sorted(problems, key=lambda problem: (problem.path, problem.message))
