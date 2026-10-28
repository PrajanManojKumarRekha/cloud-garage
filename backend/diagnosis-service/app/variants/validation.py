"""Check a variant plan against the shared contract and the recommendations it splits."""

from collections import Counter
from collections.abc import Sequence
from itertools import combinations
from pathlib import Path

from jsonschema import ValidationError

from app.spec.contracts import check_contracts_dir, load_validator
from app.spec.validation import SpecProblem, _format_path, _plain_message
from app.variants.conflicts import conflict_pairs

VARIANT_SCHEMA = "variant.schema.json"
VARIANT_IDS = ("baseline", "sandboxA", "sandboxB", "solo")
RANK_RULE = "every rank must be in exactly one variant"


def _message(error: ValidationError) -> str:
    """Spec's plain wording, plus the size limit only this contract uses."""
    if error.validator == "maxItems":
        limit = error.validator_value
        return f"must have at most {limit} {'item' if limit == 1 else 'items'}"
    return _plain_message(error)


def _shape_problems(variants: list, directory: Path) -> list[SpecProblem]:
    """What variant.schema.json says about each variant on its own: its id and how many ranks it holds."""
    validator = load_validator(VARIANT_SCHEMA, directory)
    problems: list[SpecProblem] = []
    for index, variant in enumerate(variants):
        for error in validator.iter_errors(variant):
            location = ["variants", index, *error.absolute_path]
            if error.validator == "required":
                for name in error.validator_value:
                    if name not in error.instance:
                        problems.append(SpecProblem(_format_path([*location, name]), f"'{name}' is a required property"))
            elif error.validator == "additionalProperties":
                for name in error.instance:
                    if name not in error.schema.get("properties", {}):
                        problems.append(
                            SpecProblem(_format_path([*location, name]), f"'{name}' is not an allowed property")
                        )
            else:
                problems.append(SpecProblem(_format_path(location), _message(error)))
    return problems


def _ranks_of(variant: object) -> list[int]:
    """The ranks a variant holds; a malformed variant is the schema's to report."""
    ranks = variant.get("recommendationRanks") if isinstance(variant, dict) else None
    return [rank for rank in ranks if type(rank) is int] if isinstance(ranks, list) else []


def _id_problems(variants: list) -> list[SpecProblem]:
    """All four variants are present, each once."""
    used = Counter(variant["id"] for variant in variants if isinstance(variant, dict) and variant.get("id") in VARIANT_IDS)
    problems = [
        SpecProblem("variants", f"variant '{name}' is missing; the plan needs {', '.join(VARIANT_IDS[:-1])} and solo")
        for name in VARIANT_IDS
        if name not in used
    ]
    problems += [
        SpecProblem("variants", f"variant '{name}' is used {count} times; use each variant once")
        for name, count in used.items()
        if count > 1
    ]
    return problems


def _placement_problems(variants: list, recommendations: Sequence[dict]) -> list[SpecProblem]:
    """Each recommendation's rank is in exactly one variant."""
    placed = Counter(rank for variant in variants for rank in set(_ranks_of(variant)))
    problems: list[SpecProblem] = []
    for rank in sorted(item["rank"] for item in recommendations):
        if placed[rank] == 0:
            problems.append(SpecProblem("variants", f"rank {rank} is in no variant; {RANK_RULE}"))
        elif placed[rank] > 1:
            problems.append(SpecProblem("variants", f"rank {rank} is in {placed[rank]} variants; {RANK_RULE}"))
    return problems


def _conflict_problems(variants: list, recommendations: Sequence[dict]) -> list[SpecProblem]:
    """No variant holds two recommendations that conflict, whichever of them says so."""
    conflicts = conflict_pairs(recommendations)
    problems: list[SpecProblem] = []
    for index, variant in enumerate(variants):
        name = variant.get("id") if isinstance(variant, dict) else None
        path = f"variants.{name}" if isinstance(name, str) else f"variants[{index}]"
        for low, high in combinations(sorted(set(_ranks_of(variant))), 2):
            if frozenset({low, high}) in conflicts:
                problems.append(SpecProblem(path, f"ranks {low} and {high} conflict and cannot share a variant"))
    return problems


def validate_variant_plan(
    variants: object, recommendations: Sequence[dict], contracts_dir: Path | None = None
) -> list[SpecProblem]:
    """Return every problem with the plan; an empty list means it is valid.

    `recommendations` must already be a valid list (see validate_recommendation_list):
    it is read for its ranks and conflicts, not checked again. The planner's own
    choices between valid plans, such as which strategies go together, are not checked.
    """
    directory = check_contracts_dir(contracts_dir)
    if not isinstance(variants, list):
        return [SpecProblem("variants", "must be a list")]
    problems = {
        *_shape_problems(variants, directory),
        *_id_problems(variants),
        *_placement_problems(variants, recommendations),
        *_conflict_problems(variants, recommendations),
    }
    return sorted(problems, key=lambda problem: (problem.path, problem.message))
