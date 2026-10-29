"""HTTP endpoints for diagnosis operations."""

import asyncio
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_project_service
from app.api.identity import current_owner
from app.api.schemas import DiagnosisResponse
from app.api.project_service import ServiceUnavailableException
from app.storage.models import Diagnosis

router = APIRouter(prefix="/api/v1/projects", tags=["diagnoses"])


@router.get("/{project_id}/diagnoses/{diagnosis_id}", response_model=DiagnosisResponse)
async def get_diagnosis(
    project_id: str,
    diagnosis_id: str,
    owner_id: str = Depends(current_owner),
    db: Session = Depends(get_db),
    project_service=Depends(get_project_service),
):
    """Retrieve a single diagnosis by ID.

    Verifies the user owns the project before returning the diagnosis.

    Args:
        project_id: Project UUID
        diagnosis_id: Diagnosis UUID
        owner_id: Garage UUID (from X-User-Id header, validated by dependency)
        db: SQLAlchemy session
        project_service: Project Service HTTP client

    Returns:
        DiagnosisResponse with diagnosis data

    Raises:
        HTTPException: 404 if not found or not owned, 503 if Project Service unavailable
    """
    # 1. Verify project ownership via internal Project Service call
    try:
        project = await project_service.get_project(project_id, owner_id)
    except ServiceUnavailableException:
        raise HTTPException(status_code=503, detail="Project Service unavailable")

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # 2. Query diagnosis with ownership filters (in thread, since db is sync)
    def _get_diagnosis():
        return db.query(Diagnosis).filter(
            Diagnosis.id == UUID(diagnosis_id),
            Diagnosis.project_id == UUID(project_id),
            Diagnosis.owner_id == UUID(owner_id),
        ).first()

    try:
        diagnosis = await asyncio.to_thread(_get_diagnosis)
    except (ValueError, TypeError):
        # Invalid UUID format
        raise HTTPException(status_code=404, detail="Diagnosis not found")

    if not diagnosis:
        raise HTTPException(status_code=404, detail="Diagnosis not found")

    return DiagnosisResponse.from_orm(diagnosis)
