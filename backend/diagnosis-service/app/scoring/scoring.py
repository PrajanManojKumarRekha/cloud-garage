"""Turn a locked spec and its benchmark runs into a DiagnosisResult.

Wiring only: the rules live in runs.py (input checks), summary.py (per variant),
ranking.py (score and Pareto) and decision.py (winner, tie or none). Callers pass
runs as read from storage (get_benchmark_runs) and can save the result with
storage's complete_diagnosis.
"""

from collections.abc import Mapping, Sequence
from pathlib import Path

from app.scoring.decision import VARIANT_ORDER, decide
from app.scoring.ranking import score_and_rank
from app.scoring.runs import ScoringInputInvalid, check_runs
from app.scoring.summary import summarize_variant
from rfc8785 import CanonicalizationError

from app.spec.locking import LockedSpec, verify_lock
from app.spec.validation import SpecProblem, validate_spec

DEFAULT_SOURCE = "simulated"
UNHASHABLE = "has a number that cannot be hashed: not finite, or an integer above 2^53"
TOO_LARGE = "numbers are too large to score"


def _spec_path(path: str) -> str:
    """validate_spec reports paths inside the spec; place them under `spec`."""
    return "spec" if path == "(root)" else f"spec.{path}"
WORKLOAD_KIND = "synthetic"


NOT_BENCHMARKED_REASONS = ("patchDidNotApply", "buildFailed", "sandboxFailed")


def _not_benchmarked_problems(runs: Sequence[dict], failed_before_run: Mapping[str, Sequence[str]],
                              not_benchmarked: Mapping[str, str]) -> list:
    with_runs = {run["variantId"] for run in runs}
    problems = []
    for variant_id, reason in not_benchmarked.items():
        path = f"not_benchmarked.{variant_id}"
        if variant_id not in VARIANT_ORDER:
            problems.append(SpecProblem(path, f"'{variant_id}' is not a variant"))
            continue
        if reason not in NOT_BENCHMARKED_REASONS:
            problems.append(SpecProblem(path, f"'{reason}' is not one of: {', '.join(NOT_BENCHMARKED_REASONS)}"))
        if variant_id in with_runs:
            problems.append(SpecProblem(path, f"{variant_id} has benchmark runs, so it cannot have been left unrun"))
        if variant_id in failed_before_run:
            problems.append(SpecProblem(path, f"{variant_id} already failed the gate before running"))
    return problems


def _pre_run_problems(spec: dict, runs: Sequence[dict], failed_before_run: Mapping[str, Sequence[str]]) -> list:
    gate = {check["type"] for check in spec["correctnessGate"]}
    with_runs = {run["variantId"] for run in runs}
    problems = []
    for variant_id, checks in failed_before_run.items():
        path = f"failed_before_run.{variant_id}"
        if variant_id not in VARIANT_ORDER:
            problems.append(SpecProblem(path, f"'{variant_id}' is not a variant"))
            continue
        if variant_id in with_runs:
            problems.append(SpecProblem(path, f"{variant_id} has benchmark runs, so it cannot have failed before any run"))
        problems += [SpecProblem(path, f"check '{check}' is not in the spec's gate") for check in checks if check not in gate]
    return problems


def score_variants(
    locked: LockedSpec,
    runs: Sequence[dict],
    *,
    failed_before_run: Mapping[str, Sequence[str]] | None = None,
    not_benchmarked: Mapping[str, str] | None = None,
    contracts_dir: Path | None = None,
) -> dict:
    """Score every variant and decide the outcome; raise rather than return a partial result.

    `not_benchmarked` names variants a sandbox could not run (variant -> patchDidNotApply, buildFailed or
    sandboxFailed); they are reported as notBenchmarked with that reason and must have no runs.

    Raises SpecHashMismatch if the locked spec was changed after locking, and
    ScoringInputInvalid listing every problem with the spec, the runs or `failed_before_run`.
    """
    try:
        verify_lock(locked)
    except CanonicalizationError as error:
        raise ScoringInputInvalid([SpecProblem("spec", UNHASHABLE)]) from error
    spec = locked.spec
    spec_problems = [SpecProblem(_spec_path(problem.path), problem.message)
                     for problem in validate_spec(spec, contracts_dir)]
    if spec_problems:
        raise ScoringInputInvalid(spec_problems)
    failed_before_run = failed_before_run or {}
    not_benchmarked = not_benchmarked or {}
    problems = check_runs(spec, runs, contracts_dir)
    if not problems:
        problems = (_pre_run_problems(spec, runs, failed_before_run)
                    + _not_benchmarked_problems(runs, failed_before_run, not_benchmarked))
    if problems:
        raise ScoringInputInvalid(sorted(problems, key=lambda problem: (problem.path, problem.message)))
    try:
        summaries = [
            summarize_variant(spec, variant_id, [run for run in runs if run["variantId"] == variant_id],
                              failed_before_run.get(variant_id, ()), not_benchmarked.get(variant_id))
            for variant_id in VARIANT_ORDER
        ]
        ranked = score_and_rank(spec, summaries)
        decision, explanation = decide(spec, ranked)
    except OverflowError as error:
        raise ScoringInputInvalid([SpecProblem("runs", TOO_LARGE)]) from error
    return {
        "specHash": locked.spec_hash,
        "source": runs[0]["source"] if runs else DEFAULT_SOURCE,
        "workloadKind": WORKLOAD_KIND,
        "runsPerVariant": spec["runs"],
        "variants": ranked,
        "decision": decision,
        "explanation": explanation,
    }
