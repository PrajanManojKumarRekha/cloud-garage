"""Ask the model for five ranked recommendations and check what it returns."""

import json
from dataclasses import dataclass
from pathlib import Path

from app.llm.client import LlmClient
from app.recommendations.context import ProjectContext
from app.recommendations.prompting import build_prompt, build_retry_prompt
from app.recommendations.validation import RECOMMENDATION_LIST_SCHEMA, validate_recommendation_list
from app.spec.contracts import check_contracts_dir
from app.spec.extraction import UnreadableReply, extract_json_object
from app.spec.locking import LockedSpec, verify_lock
from app.spec.validation import SpecProblem

DEFAULT_MAX_ATTEMPTS = 3
RECOMMENDATION_SCHEMA = "recommendation.schema.json"


@dataclass(frozen=True)
class RecommendationResult:
    """Five checked recommendations, sorted by rank, and what they were made from.

    `spec_hash` is the locked spec they were ranked against. `attempts` is how
    many times the model was asked. `omitted_paths` and `clipped_paths` are the
    files the model was not shown in full, so a caller can say so.
    """

    recommendations: list[dict]
    spec_hash: str
    attempts: int
    omitted_paths: tuple[str, ...]
    clipped_paths: tuple[str, ...]


class RecommendationsFailed(Exception):
    """Raised when the model never produced a valid list within the attempt limit."""

    def __init__(self, problems: list[SpecProblem], attempts: int) -> None:
        self.problems = problems
        self.attempts = attempts
        lines = [f"- {problem.path}: {problem.message}" for problem in problems]
        noun = "attempt" if attempts == 1 else "attempts"
        super().__init__(
            f"No valid recommendation list after {attempts} {noun}. Problems with the last reply:\n" + "\n".join(lines)
        )


def _load_schemas(contracts_dir: Path | None) -> tuple[dict, dict]:
    """The list schema and the recommendation schema it refers to, for showing to the model."""
    directory = check_contracts_dir(contracts_dir)
    list_schema = json.loads((directory / RECOMMENDATION_LIST_SCHEMA).read_text(encoding="utf-8"))
    item_schema = json.loads((directory / RECOMMENDATION_SCHEMA).read_text(encoding="utf-8"))
    return list_schema, item_schema


async def generate_recommendations(
    locked: LockedSpec,
    project: ProjectContext,
    llm: LlmClient,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    contracts_dir: Path | None = None,
) -> RecommendationResult:
    """Ask the model for five ranked recommendations, asking again when its reply is invalid.

    The spec's hash is checked first, so nothing is ranked against a spec edited
    after it was locked. Only a bad reply counts as a failed attempt. Errors from
    the model itself (providers down, a bad key) are not caught: they go straight
    to the caller.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    verify_lock(locked)
    list_schema, item_schema = _load_schemas(contracts_dir)
    built = build_prompt(project, locked.spec, list_schema, item_schema)
    measured_metrics = locked.spec["metrics"]

    prompt = built.text
    problems: list[SpecProblem] = []
    for attempt in range(1, max_attempts + 1):
        reply = await llm.complete(prompt)
        extracted = extract_json_object(reply, "recommendation list")
        if isinstance(extracted, UnreadableReply):
            problems = extracted.problems
        else:
            problems = validate_recommendation_list(
                extracted, project, measured_metrics=measured_metrics, contracts_dir=contracts_dir
            )
            if not problems:
                return RecommendationResult(
                    recommendations=sorted(extracted["recommendations"], key=lambda item: item["rank"]),
                    spec_hash=locked.spec_hash,
                    attempts=attempt,
                    omitted_paths=built.omitted_paths,
                    clipped_paths=built.clipped_paths,
                )
        if attempt < max_attempts:
            prompt = build_retry_prompt(built.text, reply, problems)
    raise RecommendationsFailed(problems, max_attempts)
