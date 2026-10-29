"""Request and response schemas for diagnosis API."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator


class CreateDiagnosisRequest(BaseModel):
    """Request body for creating a new diagnosis."""
    request_payload: dict

    @field_validator("request_payload")
    @classmethod
    def request_payload_not_empty(cls, v: dict) -> dict:
        if not v:
            raise ValueError("request_payload must not be empty")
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
