"""Request and response schemas for diagnosis API."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

from app.spec.prompting import MAX_GOAL_CHARS


class CreateDiagnosisRequest(BaseModel):
    """Request body for creating a new diagnosis; the job reads request_payload["goal"]."""
    request_payload: dict

    @field_validator("request_payload")
    @classmethod
    def request_payload_not_empty(cls, v: dict) -> dict:
        goal = v.get("goal")
        if not isinstance(goal, str) or not goal.strip():
            raise ValueError("request_payload.goal must be a non-empty string")
        if len(goal) > MAX_GOAL_CHARS:
            raise ValueError(f"request_payload.goal must be at most {MAX_GOAL_CHARS} characters")
        return v


class DiagnosisResponse(BaseModel):
    """A single diagnosis with its current state and metadata.

    Exposes diagnosis lifecycle only (not job internals).
    Status values: SPEC_DRAFT, SPEC_LOCKED, RUNNING, COMPLETED, FAILED.
    """
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    owner_id: UUID
    status: str
    request_payload: dict
    analysis_context: dict | None
    draft_spec_payload: dict | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
