"""The two diagnosis jobs as plain async steps, with no storage.

draftSpec:     goal -> compile_spec -> the draft spec, for the user to confirm.
runExperiment: locked spec + project context -> generate_recommendations -> plan_variants
               -> measure -> score_variants -> the DiagnosisResult.
               Measuring is real when a sandbox job is given (the user's service, built per variant with the
               recommendations' code changes from generate_patches, rebased where a variant's changes collide),
               simulated with a benchmark runner (tests),
               and skipped with neither: then the result says the variants were "not measured".

Each step's own error goes up unchanged, so the job can classify it (app/jobs/lifecycle.classify)
and retry only the ones that may pass, such as a provider outage.
"""

import copy
from dataclasses import dataclass, field
from typing import Protocol
from uuid import UUID

from app.jobs.benchmark import BenchmarkRunner
from app.llm.client import LlmClient
from app.patches import generate_patches, rebase_variant_patches, summarize_variant_changes
from app.recommendations import ProjectContext, RecommendationResult, generate_recommendations
from app.sandbox.runner import Measurement, SandboxRequest
from app.scoring import not_measured_result, score_variants
from app.spec import LockedSpec, compile_spec, require_valid_spec
from app.variants import plan_variants


@dataclass(frozen=True)
class ExperimentOutcome:
    """Everything runExperiment produced, in the order storage saves it."""

    recommendations: RecommendationResult
    variants: list[dict]
    runs: list[dict]
    result: dict
    code_changes: list[dict] = field(default_factory=list)  # per variant and rank: files, edit and line counts


class SandboxRunner(Protocol):
    async def measure(self, request: SandboxRequest) -> Measurement: ...


@dataclass(frozen=True)
class SandboxJob:
    """Real benchmarking for one diagnosis: the runner, whose diagnosis it is, and the user's sandbox target."""

    runner: SandboxRunner
    diagnosis_id: UUID
    project_id: UUID
    owner_id: UUID
    target: dict


async def draft_spec(goal: str, llm: LlmClient, *, benchmark: bool = False) -> dict:
    """Draft for review; benchmark targets use the fixed MVP workload before saving.

    This also covers a compiler fallback. The adjusted draft is checked here, then
    the job runner hashes and locks that exact draft when the user confirms it.
    """
    compiled = await compile_spec(goal, llm)
    spec = copy.deepcopy(compiled.locked.spec)
    if benchmark:
        spec["workload"] = {"durationSeconds": 30, "virtualUsers": 4}
        spec["runs"] = 3
        require_valid_spec(spec)
    return spec


async def run_experiment(
    locked: LockedSpec, context: ProjectContext, llm: LlmClient, runner: BenchmarkRunner | None,
    sandbox: SandboxJob | None = None,
) -> ExperimentOutcome:
    """Measure in sandboxes when `sandbox` is given, else with `runner`; with neither, a "not measured" result."""
    recommendations = await generate_recommendations(locked, context, llm)
    variants = plan_variants(recommendations.recommendations).variants
    if sandbox is not None:
        patches = await generate_patches(context, recommendations.recommendations, llm)
        rebased = await rebase_variant_patches(context, recommendations.recommendations, variants,
                                               patches.patches, llm)
        measured = await sandbox.runner.measure(SandboxRequest(
            sandbox.diagnosis_id, sandbox.project_id, sandbox.owner_id, locked, variants, patches.patches,
            sandbox.target, rebased))
        result = score_variants(locked, measured.runs, not_benchmarked=measured.not_benchmarked)
        return ExperimentOutcome(recommendations, variants, measured.runs, result,
                                 summarize_variant_changes(variants, patches.patches, rebased))
    if runner is None:
        return ExperimentOutcome(recommendations, variants, [], not_measured_result(locked))
    runs = await runner.run(locked, variants, recommendations.recommendations)
    result = score_variants(locked, runs)
    return ExperimentOutcome(recommendations, variants, runs, result)
