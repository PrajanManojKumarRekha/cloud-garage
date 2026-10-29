"""HTTP endpoints for diagnosis operations."""

import asyncio
from datetime import datetime, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_project_service
from app.api.identity import current_owner
from app.api.schemas import CreateDiagnosisRequest, DiagnosisResponse
from app.api.project_service import ServiceUnavailableException
from app.storage.models import Diagnosis
from app.storage.results import ResultStorageError, get_diagnosis_result

router = APIRouter(prefix="/api/v1/projects", tags=["diagnoses"])


@router.post("/{project_id}/diagnoses", response_model=DiagnosisResponse, status_code=201)
async def create_diagnosis(
    project_id: str,
    request: CreateDiagnosisRequest,
    owner_id: str = Depends(current_owner),
    db: Session = Depends(get_db),
    project_service=Depends(get_project_service),
):
    """Create a new diagnosis in SPEC_DRAFT status.

    Verifies the user owns the project before creating the diagnosis.

    Args:
        project_id: Project UUID
        request: CreateDiagnosisRequest with request_payload
        owner_id: Garage UUID (from X-User-Id header, validated by dependency)
        db: SQLAlchemy session
        project_service: Project Service HTTP client

    Returns:
        DiagnosisResponse with new diagnosis data (status SPEC_DRAFT)

    Raises:
        HTTPException: 400 if validation fails, 404 if not owned, 503 if Project Service unavailable
    """
    # 1. Verify project ownership via internal Project Service call
    try:
        project = await project_service.get_project(project_id, owner_id)
    except ServiceUnavailableException:
        raise HTTPException(status_code=503, detail="Project Service unavailable")

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # 2. Create and insert diagnosis in thread (db is sync)
    def _create_diagnosis():
        now = datetime.now(timezone.utc)
        diagnosis = Diagnosis(
            id=uuid4(),
            project_id=UUID(project_id),
            owner_id=UUID(owner_id),
            status="SPEC_DRAFT",
            request_payload=request.request_payload,
            created_at=now,
            updated_at=now,
        )
        db.add(diagnosis)
        db.commit()
        db.refresh(diagnosis)
        return diagnosis

    try:
        diagnosis = await asyncio.to_thread(_create_diagnosis)
    except (ValueError, TypeError) as e:
        raise HTTPException(status_code=400, detail=str(e))

    return DiagnosisResponse.model_validate(diagnosis)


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

    return DiagnosisResponse.model_validate(diagnosis)


@router.get("/{project_id}/diagnoses/{diagnosis_id}/result")
async def get_diagnosis_result_endpoint(
    project_id: str,
    diagnosis_id: str,
    owner_id: str = Depends(current_owner),
    db: Session = Depends(get_db),
    project_service=Depends(get_project_service),
):
    """Return the saved final result of a COMPLETED diagnosis.

    404 if the project or diagnosis is not found or not owned, 409 (with the
    current status) if the diagnosis is not COMPLETED yet, 503 if Project Service
    is unavailable.
    """
    try:
        project = await project_service.get_project(project_id, owner_id)
    except ServiceUnavailableException:
        raise HTTPException(status_code=503, detail="Project Service unavailable")

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    def _load_result():
        diagnosis = db.query(Diagnosis).filter(
            Diagnosis.id == UUID(diagnosis_id),
            Diagnosis.project_id == UUID(project_id),
            Diagnosis.owner_id == UUID(owner_id),
        ).first()
        if diagnosis is None:
            return None, None
        if diagnosis.status != "COMPLETED":
            return diagnosis.status, None
        return diagnosis.status, get_diagnosis_result(db, diagnosis.id)

    try:
        status, result = await asyncio.to_thread(_load_result)
    except ResultStorageError:
        # Stored data disagrees with its own rules: a server problem, not a bad request.
        raise HTTPException(status_code=500, detail="Stored result could not be read")
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Diagnosis not found")

    if status is None:
        raise HTTPException(status_code=404, detail="Diagnosis not found")
    if status != "COMPLETED":
        raise HTTPException(
            status_code=409,
            detail=f"Result not available: diagnosis status is {status}",
        )
    if result is None:
        raise HTTPException(status_code=500, detail="Stored result could not be read")

    return result
