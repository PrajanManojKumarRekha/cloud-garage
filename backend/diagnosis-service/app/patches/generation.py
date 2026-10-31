"""Ask the model for each recommendation's code change and keep only the ones that apply."""

import json
from dataclasses import dataclass
from pathlib import Path

from app.llm.client import LlmClient
from app.patches.prompting import build_patch_prompt, build_patch_retry_prompt
from app.patches.validation import RECOMMENDATION_PATCH_SCHEMA, validate_patch
from app.recommendations.context import ProjectContext
from app.spec.contracts import check_contracts_dir
from app.spec.extraction import UnreadableReply, extract_json_object
from app.spec.validation import SpecProblem

DEFAULT_MAX_ATTEMPTS = 2
NO_FILES = "no repository files were read, so there is no code to change"


@dataclass(frozen=True)
class PatchSet:
    """Checked patches by rank, and for each rank without one, the problems with its last reply.

    A rank in `failures` makes only the variants holding it unbenchmarkable (patchDidNotApply); the others go on.
    """

    patches: dict[int, dict]
    failures: dict[int, list[SpecProblem]]


async def generate_patches(
    project: ProjectContext,
    recommendations: list[dict],
    llm: LlmClient,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    contracts_dir: Path | None = None,
) -> PatchSet:
    """One patch per recommendation, asking again (with the problems) when a reply does not apply.

    Recommendations are handled one at a time, in rank order, so a provider's rate limit is not hit five times at
    once. Only a bad reply counts as a failed attempt: errors from the model itself (providers down, a bad key) go
    straight to the caller, as they do for the recommendations. With no files at all the model is not asked.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    ranks = sorted(recommendations, key=lambda item: item["rank"])
    if not project.files:
        return PatchSet({}, {item["rank"]: [SpecProblem("(project)", NO_FILES)] for item in ranks})
    directory = check_contracts_dir(contracts_dir)
    schema = json.loads((directory / RECOMMENDATION_PATCH_SCHEMA).read_text(encoding="utf-8"))

    patches: dict[int, dict] = {}
    failures: dict[int, list[SpecProblem]] = {}
    for recommendation in ranks:
        rank = recommendation["rank"]
        built = build_patch_prompt(project, recommendation, schema)
        prompt = built.text
        for attempt in range(1, max_attempts + 1):
            reply = await llm.complete(prompt)
            extracted = extract_json_object(reply, "patch")
            if isinstance(extracted, UnreadableReply):
                problems = extracted.problems
            else:
                problems = validate_patch(extracted, rank, built.shown, directory)
            if not problems:
                patches[rank] = extracted
                break
            if attempt < max_attempts:
                prompt = build_patch_retry_prompt(built.text, reply, problems)
        else:
            failures[rank] = problems
    return PatchSet(patches, failures)
