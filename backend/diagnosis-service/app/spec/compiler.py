"""Compile a plain-language goal into a locked benchmark spec."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from app.llm.client import LlmClient
from app.spec.contracts import load_benchmark_spec_schema, load_metric_names
from app.spec.defaults import default_spec
from app.spec.extraction import UnreadableReply, VagueGoal, extract_reply
from app.spec.locking import LockedSpec, lock_spec, utc_now
from app.spec.prompting import build_prompt, build_retry_prompt
from app.spec.validation import SpecProblem, validate_spec

DEFAULT_MAX_ATTEMPTS = 3


@dataclass(frozen=True)
class CompileResult:
    """A locked spec, and whether it is the default offered for a vague goal.

    `is_default` means the user should confirm the spec before treating it as
    final; confirming locks it again so `locked_at` is the confirmation time.
    `attempts` is how many times the model was asked (0 when it was not).
    """

    locked: LockedSpec
    is_default: bool
    vague_reason: str | None
    attempts: int


class SpecCompilationFailed(Exception):
    """Raised when the model never produced a valid spec within the attempt limit."""

    def __init__(self, problems: list[SpecProblem], attempts: int) -> None:
        self.problems = problems
        self.attempts = attempts
        lines = [f"- {problem.path}: {problem.message}" for problem in problems]
        noun = "attempt" if attempts == 1 else "attempts"
        super().__init__(f"No valid benchmark spec after {attempts} {noun}. Problems with the last reply:\n" + "\n".join(lines))


def _default_result(
    clock: Callable[[], datetime], contracts_dir: Path | None, reason: str, attempts: int
) -> CompileResult:
    locked = lock_spec(default_spec(), clock, contracts_dir)
    return CompileResult(locked=locked, is_default=True, vague_reason=reason, attempts=attempts)


async def compile_spec(
    goal: str,
    llm: LlmClient,
    clock: Callable[[], datetime] = utc_now,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    contracts_dir: Path | None = None,
) -> CompileResult:
    """Turn the user's goal into a locked spec, asking the model again when its reply is invalid.

    Only a bad reply counts as a failed attempt. Errors from the model itself
    (providers down, a bad key) are not caught: they go straight to the caller.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    if not goal.strip():
        return _default_result(clock, contracts_dir, "no goal was given", attempts=0)

    schema = load_benchmark_spec_schema(contracts_dir)
    metric_names = load_metric_names(contracts_dir)
    prompt = build_prompt(goal, schema, metric_names)

    problems: list[SpecProblem] = []
    for attempt in range(1, max_attempts + 1):
        reply = await llm.complete(prompt)
        extracted = extract_reply(reply)
        if isinstance(extracted, VagueGoal):
            return _default_result(clock, contracts_dir, extracted.reason, attempts=attempt)
        if isinstance(extracted, UnreadableReply):
            problems = extracted.problems
        else:
            problems = validate_spec(extracted.spec, contracts_dir)
            if not problems:
                locked = lock_spec(extracted.spec, clock, contracts_dir)
                return CompileResult(locked=locked, is_default=False, vague_reason=None, attempts=attempt)
        if attempt < max_attempts:
            prompt = build_retry_prompt(goal, schema, metric_names, reply, problems)
    raise SpecCompilationFailed(problems, max_attempts)
