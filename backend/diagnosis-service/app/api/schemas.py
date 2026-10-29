"""Request and response schemas for diagnosis API."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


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
