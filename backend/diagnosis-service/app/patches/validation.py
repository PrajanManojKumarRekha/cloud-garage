"""Check a model-written patch: the RecommendationPatch contract first, then whether its edits apply."""

from pathlib import Path

from app.patches.edits import apply_edits
from app.spec.contracts import load_validator
from app.spec.validation import SpecProblem, _format_path, _plain_message

RECOMMENDATION_PATCH_SCHEMA = "recommendation-patch.schema.json"
EDIT_FORMS = "must be a replace edit {path, search, replace} or a create edit {path, create}"


def _contract_problems(raw: object, contracts_dir: Path | None) -> list[SpecProblem]:
    problems: set[SpecProblem] = set()
    for error in load_validator(RECOMMENDATION_PATCH_SCHEMA, contracts_dir).iter_errors(raw):
        location = list(error.absolute_path)
        if error.validator == "required":
            for name in error.validator_value:
                if name not in error.instance:
                    problems.add(SpecProblem(_format_path([*location, name]), f"'{name}' is a required property"))
        elif error.validator == "additionalProperties":
            for name in error.instance:
                if name not in error.schema.get("properties", {}):
                    problems.add(SpecProblem(_format_path([*location, name]), f"'{name}' is not an allowed property"))
        elif error.validator == "oneOf":
            # An edit matching neither form (or with an unsafe path): one plain message beats both branches' errors.
            problems.add(SpecProblem(_format_path(location), EDIT_FORMS))
        else:
            problems.add(SpecProblem(_format_path(location), _plain_message(error)))
    return sorted(problems, key=lambda problem: (problem.path, problem.message))


def validate_patch(
    raw: object, rank: int, shown: dict[str, str], contracts_dir: Path | None = None,
) -> list[SpecProblem]:
    """Every problem with the patch for the recommendation of this `rank`; an empty list means it applies.

    `shown` is the files the model was shown in full (path -> content); only those can be replaced in. The edits
    are only tried once the contract is met, so their problems never hide a malformed reply.
    """
    problems = _contract_problems(raw, contracts_dir)
    if problems:
        return problems
    if raw["rank"] != rank:
        return [SpecProblem("rank", f"must be {rank}, the rank of the recommendation this change is for "
                                    f"(got {raw['rank']})")]
    return apply_edits(shown, raw["edits"])[1]
