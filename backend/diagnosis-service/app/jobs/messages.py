"""The job message (contracts/diagnosis-job.schema.json): which job to run, for which diagnosis, of which kind."""

from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from jsonschema import ValidationError

from app.spec.contracts import load_validator
from app.spec.validation import SpecProblem, _format_path, _plain_message

JOB_MESSAGE_SCHEMA = "diagnosis-job.schema.json"
JOB_KINDS = ("draftSpec", "runExperiment")


class InvalidJobMessage(Exception):
    """Raised when a message does not match the job contract."""

    def __init__(self, problems: list[SpecProblem]) -> None:
        self.problems = problems
        lines = [f"- {problem.path}: {problem.message}" for problem in problems]
        super().__init__("Invalid job message. Problems:\n" + "\n".join(lines))


def _problems(error: ValidationError) -> list[SpecProblem]:
    location = list(error.absolute_path)
    if error.validator == "required":
        return [SpecProblem(_format_path([*location, name]), f"'{name}' is a required property")
                for name in error.validator_value if name not in error.instance]
    if error.validator == "additionalProperties":
        return [SpecProblem(_format_path([*location, name]), f"'{name}' is not an allowed property")
                for name in error.instance if name not in error.schema.get("properties", {})]
    if error.validator == "pattern":
        return [SpecProblem(_format_path(location), "must match the pattern for a UUID")]
    return [SpecProblem(_format_path(location), _plain_message(error))]


@dataclass(frozen=True)
class JobMessage:
    job_id: UUID
    diagnosis_id: UUID
    kind: str

    def __post_init__(self) -> None:
        if self.kind not in JOB_KINDS:
            raise ValueError(f"unknown job kind '{self.kind}'; use one of: {', '.join(JOB_KINDS)}")

    def to_dict(self) -> dict:
        return {"jobId": str(self.job_id), "diagnosisId": str(self.diagnosis_id), "kind": self.kind}

    @classmethod
    def from_dict(cls, data: object, contracts_dir: Path | None = None) -> "JobMessage":
        """Read a message from a queue; raise InvalidJobMessage listing every problem."""
        if not isinstance(data, dict):
            raise InvalidJobMessage([SpecProblem("(root)", "must be an object")])
        problems: list[SpecProblem] = []
        for error in load_validator(JOB_MESSAGE_SCHEMA, contracts_dir).iter_errors(data):
            problems += _problems(error)
        if problems:
            raise InvalidJobMessage(sorted(set(problems), key=lambda problem: (problem.path, problem.message)))
        return cls(UUID(data["jobId"]), UUID(data["diagnosisId"]), data["kind"])
