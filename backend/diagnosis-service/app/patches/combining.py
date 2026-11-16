"""Make a variant's patches apply one after another, asking the model again where a later one collides.

Each recommendation's patch is written against the original files, so two recommendations that change the same
lines collide in a variant that holds both: after the first, the second's search text is gone. For such a variant
the later patch is asked for again (with the usual retry) against the files as the earlier patches left them, and
used for that variant only. Variants whose patches already apply in order cost no model call; a rebase that still
does not apply is dropped, so the variant fails as patchDidNotApply exactly as before.
"""

import dataclasses
import json
from pathlib import Path

from app.llm.client import LlmClient
from app.patches.edits import apply_edits
from app.patches.generation import DEFAULT_MAX_ATTEMPTS
from app.patches.prompting import build_patch_prompt, build_patch_retry_prompt
from app.patches.validation import RECOMMENDATION_PATCH_SCHEMA, validate_patch
from app.recommendations.context import ProjectContext, SourceFile
from app.spec.contracts import check_contracts_dir
from app.spec.extraction import UnreadableReply, extract_json_object


def _with_files(project: ProjectContext, files: dict[str, str]) -> ProjectContext:
    """`project` with `files`' contents, in the original order and with new files after."""
    known = [SourceFile(f.path, files[f.path]) for f in project.files if f.path in files]
    added = [SourceFile(path, content) for path, content in files.items()
             if path not in {f.path for f in project.files}]
    return dataclasses.replace(project, files=known + added)


async def _rebase(project: ProjectContext, recommendation: dict, earlier: tuple[int, ...], schema: dict,
                  llm: LlmClient, max_attempts: int, directory: Path) -> dict | None:
    rank = recommendation["rank"]
    built = build_patch_prompt(project, recommendation, schema, earlier_ranks=earlier)
    prompt = built.text
    for attempt in range(1, max_attempts + 1):
        reply = await llm.complete(prompt)
        extracted = extract_json_object(reply, "patch")
        if isinstance(extracted, UnreadableReply):
            problems = extracted.problems
        else:
            problems = validate_patch(extracted, rank, built.shown, directory)
        if not problems:
            return extracted
        if attempt < max_attempts:
            prompt = build_patch_retry_prompt(built.text, reply, problems)
    return None


async def rebase_variant_patches(
    project: ProjectContext,
    recommendations: list[dict],
    variants: list[dict],
    patches: dict[int, dict],
    llm: LlmClient,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    contracts_dir: Path | None = None,
) -> dict[str, dict[int, dict]]:
    """Patches to use instead, by variant id and rank, for each variant whose patches collide in order."""
    by_rank = {item["rank"]: item for item in recommendations}
    original = {source.path: source.content for source in project.files}
    schema: dict | None = None
    directory: Path | None = None
    rebased: dict[str, dict[int, dict]] = {}
    for variant in variants:
        ranks = sorted(variant["recommendationRanks"])
        if len(ranks) < 2 or any(rank not in patches for rank in ranks):
            continue  # one change cannot collide; a missing patch is the workspace's to report
        current, applied = original, []
        for rank in ranks:
            changed, problems = apply_edits(current, patches[rank]["edits"])
            if problems:
                if schema is None:
                    directory = check_contracts_dir(contracts_dir)
                    schema = json.loads((directory / RECOMMENDATION_PATCH_SCHEMA).read_text(encoding="utf-8"))
                patch = await _rebase(_with_files(project, current), by_rank[rank], tuple(applied), schema, llm,
                                      max_attempts, directory)
                if patch is None:
                    break  # left as it was: the workspace marks the variant patchDidNotApply
                rebased.setdefault(variant["id"], {})[rank] = patch
                changed, _ = apply_edits(current, patch["edits"])
            current = changed
            applied.append(rank)
    return rebased
