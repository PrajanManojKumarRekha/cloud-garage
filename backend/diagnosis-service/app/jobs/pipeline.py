"""The two diagnosis jobs as plain async steps, with no storage.

draftSpec:     goal -> compile_spec -> the draft spec, for the user to confirm.
runExperiment: locked spec + project context -> generate_recommendations -> plan_variants
               -> benchmark runner -> score_variants -> the DiagnosisResult.
               With no benchmark runner it stops after the plan with a "not measured" result.

Each step's own error goes up unchanged, so the job can classify it (app/jobs/lifecycle.classify)
and retry only the ones that may pass, such as a provider outage.
"""

import copy
from dataclasses import dataclass

from app.jobs.benchmark import BenchmarkRunner
from app.llm.client import LlmClient
from app.recommendations import ProjectContext, RecommendationResult, generate_recommendations
from app.scoring import not_measured_result, score_variants
from app.spec import LockedSpec, compile_spec
from app.variants import plan_variants


@dataclass(frozen=True)
class ExperimentOutcome:
    """Everything runExperiment produced, in the order storage saves it."""

    recommendations: RecommendationResult
    variants: list[dict]
    runs: list[dict]
    result: dict


async def draft_spec(goal: str, llm: LlmClient) -> dict:
    """The spec compiled from the goal. It is locked again when the user confirms it."""
    compiled = await compile_spec(goal, llm)
    return copy.deepcopy(compiled.locked.spec)


async def run_experiment(
    locked: LockedSpec, context: ProjectContext, llm: LlmClient, runner: BenchmarkRunner | None,
) -> ExperimentOutcome:
    """With no runner nothing is benchmarked: no runs, and a result that says the variants were not measured."""
    recommendations = await generate_recommendations(locked, context, llm)
    variants = plan_variants(recommendations.recommendations).variants
    if runner is None:
        return ExperimentOutcome(recommendations, variants, [], not_measured_result(locked))
    runs = await runner.run(locked, variants, recommendations.recommendations)
    result = score_variants(locked, runs)
    return ExperimentOutcome(recommendations, variants, runs, result)
