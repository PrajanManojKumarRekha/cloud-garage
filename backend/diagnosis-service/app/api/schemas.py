"""Request and response schemas for diagnosis API."""

from datetime import datetime, timezone
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from app.spec.contracts import load_validator
from app.spec.prompting import MAX_GOAL_CHARS

SANDBOX_TARGET_SCHEMA = "sandbox-target.schema.json"
MAX_PROBLEM_CHARS = 300


def sandbox_target_problems(sandbox: object) -> list[str]:
    """Every way `sandbox` breaks the SandboxTarget contract, as `request_payload.sandbox.<path>: <message>`."""
    problems = []
    for error in load_validator(SANDBOX_TARGET_SCHEMA).iter_errors(sandbox):
        path = "request_payload.sandbox" + "".join(
            f"[{part}]" if isinstance(part, int) else f".{part}" for part in error.absolute_path)
        problems.append(f"{path}: {error.message[:MAX_PROBLEM_CHARS]}")
    return sorted(problems)


class CreateDiagnosisRequest(BaseModel):
    """Request body for creating a new diagnosis; the job reads request_payload["goal"].

    An optional request_payload["sandbox"] says how to build and load-test the service
    (contracts/sandbox-target.schema.json); it is checked here so a bad one is refused before anything is saved.
    """
    request_payload: dict

    @field_validator("request_payload")
    @classmethod
    def request_payload_not_empty(cls, v: dict) -> dict:
        goal = v.get("goal")
        if not isinstance(goal, str) or not goal.strip():
            raise ValueError("request_payload.goal must be a non-empty string")
        if len(goal) > MAX_GOAL_CHARS:
            raise ValueError(f"request_payload.goal must be at most {MAX_GOAL_CHARS} characters")
        if "sandbox" in v:
            problems = sandbox_target_problems(v["sandbox"])
            if problems:
                raise ValueError("; ".join(problems))
        return v


class JobStatusResponse(BaseModel):
    """The latest background job of a diagnosis: progress and, if it failed, why.

    status is a job state (QUEUED, RUNNING, RETRYING, COMPLETED, FAILED), not a diagnosis state.
    error_message is our own sentence, never provider text.
    """
    model_config = ConfigDict(from_attributes=True)

    status: str
    error_code: str | None = None
    error_message: str | None = None
    next_retry_at: datetime | None = None


class DiagnosisResponse(BaseModel):
    """A single diagnosis with its current state and metadata.

    Exposes the diagnosis lifecycle plus a small `job` block with the latest job's status and error, and
    `warnings`: plain sentences about repository files that could not be used (shown after confirm-spec), and
    `recommendations`: the saved ranked fixes, in rank order, once the diagnosis is COMPLETED (empty before).
    Status values: SPEC_DRAFT, SPEC_LOCKED, RUNNING, COMPLETED, FAILED.
    """
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    owner_id: UUID
    status: str
    request_payload: dict
    draft_spec_payload: dict | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    job: JobStatusResponse | None = None
    warnings: list[str] = []
    source_coverage: dict | None = None
    # The Diagnosis table has its own `recommendations` (raw rows), so this field is never read from it;
    # the route fills it with the validated payloads. JSON still names it `recommendations`.
    recommendations: list[dict] = Field(default_factory=list, validation_alias="saved_recommendations")


class DiagnosisSummary(BaseModel):
    """One row of a project's diagnosis history.

    top_bottleneck_type (the rank 1 recommendation's bottleneck type) and finding_count (how many
    recommendations were saved) are null until the diagnosis has completed. job_status is the latest
    job's status, or null if the diagnosis has no job. Timestamps are always UTC (serialized ending in Z),
    whatever time zone the database session uses. A timestamp without a time zone is rejected, not guessed.
    """
    id: UUID
    project_id: UUID
    goal: str | None
    status: str
    created_at: AwareDatetime
    updated_at: AwareDatetime
    completed_at: AwareDatetime | None
    job_status: str | None
    top_bottleneck_type: str | None
    finding_count: int | None

    @field_validator("created_at", "updated_at", "completed_at")
    @classmethod
    def in_utc(cls, v: datetime | None) -> datetime | None:
        return v.astimezone(timezone.utc) if v is not None else None


class DiagnosisPage(BaseModel):
    """A page of diagnosis summaries; page starts at 0."""
    content: list[DiagnosisSummary]
    page: int
    size: int
    total_elements: int
    total_pages: int
    last: bool
