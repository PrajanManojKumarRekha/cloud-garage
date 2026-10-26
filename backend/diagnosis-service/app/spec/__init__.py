"""Benchmark spec compilation: turn a goal into a locked spec."""

from app.spec.compiler import CompileResult, SpecCompilationFailed, compile_spec
from app.spec.defaults import default_spec
from app.spec.locking import LockedSpec, SpecHashMismatch, lock_spec, utc_now, verify_lock
from app.spec.prompting import GoalTooLong
from app.spec.validation import SpecProblem, SpecValidationError, require_valid_spec, validate_spec

__all__ = [
    "CompileResult",
    "GoalTooLong",
    "LockedSpec",
    "SpecCompilationFailed",
    "SpecHashMismatch",
    "SpecProblem",
    "SpecValidationError",
    "compile_spec",
    "default_spec",
    "lock_spec",
    "require_valid_spec",
    "utc_now",
    "validate_spec",
    "verify_lock",
]
