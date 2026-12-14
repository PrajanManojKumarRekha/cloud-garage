"""HTTP API for scoring: POST /scoring/score.

Stateless: the caller sends the locked spec and the benchmark runs and gets the
DiagnosisResult back; nothing is read from or written to storage here. Errors:
422 lists every problem with the input, 409 means the spec was changed after it
was locked, 503 means the contracts folder is not available to the service.
"""

from fastapi import APIRouter, HTTPException
from jsonschema import ValidationError
from pydantic import BaseModel, ConfigDict, Field

from app.scoring.runs import ScoringInputInvalid
from app.scoring.scoring import score_variants
from app.spec.contracts import ContractsNotFound, load_validator
from app.spec.locking import LockedSpec, SpecHashMismatch
from app.spec.validation import SpecProblem, _format_path, _plain_message

router = APIRouter(prefix="/scoring", tags=["scoring"])

LOCKED_SPEC_SCHEMA = "locked-benchmark-spec.schema.json"


class ScoreRequest(BaseModel):
    """The locked spec, its benchmark runs, and any variants that failed the gate before running."""

    model_config = ConfigDict(extra="forbid")

    lockedSpec: dict = Field(description="A LockedBenchmarkSpec (contracts/locked-benchmark-spec.schema.json).")
    runs: list[dict] = Field(description="BenchmarkResult records (contracts/benchmark-result.schema.json).")
    failedBeforeRun: dict[str, list[str]] = Field(
        default_factory=dict, description="Variant id -> gate checks it failed before any benchmark ran.")


def _request_path(path: str) -> str:
    """score_variants names the spec `spec`; in the request body it sits under `lockedSpec`."""
    return f"lockedSpec.{path}" if path == "spec" or path.startswith(("spec.", "spec[")) else path


def _problem_list(problems: list[SpecProblem]) -> list[dict]:
    return [{"path": _request_path(problem.path), "message": problem.message} for problem in problems]


def _locked_spec_problems(data: dict) -> list[SpecProblem]:
    problems = []
    for error in load_validator(LOCKED_SPEC_SCHEMA).iter_errors(data):
        problems += _error_problems(error)
    return sorted(problems, key=lambda problem: (problem.path, problem.message))


def _error_problems(error: ValidationError) -> list[SpecProblem]:
    location = ["lockedSpec", *error.absolute_path]
    if error.validator == "required":
        return [SpecProblem(_format_path([*location, name]), f"'{name}' is a required property")
                for name in error.validator_value if name not in error.instance]
    return [SpecProblem(_format_path(location), _plain_message(error))]


@router.post("/score", summary="Score the variants and pick a winner")
def score(request: ScoreRequest) -> dict:
    """Return the DiagnosisResult (contracts/diagnosis-result.schema.json) for the given runs."""
    try:
        problems = _locked_spec_problems(request.lockedSpec)
        if problems:
            raise HTTPException(422, {"message": "The locked spec is not valid.", "problems": _problem_list(problems)})
        return score_variants(LockedSpec.from_dict(request.lockedSpec), request.runs,
                              failed_before_run=request.failedBeforeRun)
    except ContractsNotFound as error:
        raise HTTPException(503, {"message": f"The scoring contracts are not available: {error}"}) from error
    except SpecHashMismatch as error:
        raise HTTPException(409, {"message": "The locked spec does not match its specHash; "
                                             "it was changed after it was locked."}) from error
    except ScoringInputInvalid as error:
        raise HTTPException(422, {"message": "The benchmark runs cannot be scored.",
                                  "problems": _problem_list(error.problems)}) from error
