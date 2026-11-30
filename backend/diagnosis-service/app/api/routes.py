"""HTTP endpoints for diagnosis operations."""

import asyncio
import logging
from datetime import datetime, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from jsonschema import ValidationError
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_db, get_job_dispatcher, get_job_runner, get_project_service, get_repository_service, get_session_factory,
)
from app.api.identity import current_owner
from app.api.schemas import CreateDiagnosisRequest, DiagnosisPage, DiagnosisResponse, DiagnosisSummary, JobStatusResponse
from app.api.project_service import ServiceUnavailableException
from app.api.job_context import ProjectContextUnusable, package_job_context, stored_warnings, stored_source_coverage
from app.jobs.context import InvalidContext, project_context_from_json
from app.recommendations.prompting import source_coverage
from app.api.raw_code import run_and_clean
from app.api.repository_file_gatherer import gather_repository_files
from app.jobs import JobRefused
from app.jobs.service_bus import JobPublicationError
from app.storage.evidence import EvidenceStorageError, get_evidence as get_diagnosis_evidence
from app.storage.models import Diagnosis, DiagnosisJob
from app.storage.recommendations import get_recommendations
from app.storage.results import ResultStorageError, get_diagnosis_result
from app.storage.summaries import MAX_PAGE_SIZE, list_diagnosis_summaries

router = APIRouter(prefix="/api/v1/projects", tags=["diagnoses"])
logger = logging.getLogger(__name__)
DISPATCH_PENDING_WARNING = (
    "Diagnosis is saved, but worker-queue delivery is pending; the service will retry automatically."
)


async def _publish_job(dispatcher, message) -> bool:
    try:
        await dispatcher.publish(message)
        return True
    except JobPublicationError as error:
        logger.error(
            "Diagnosis job %s publication failed (%s); persisted job remains eligible for recovery.",
            message.job_id,
            type(error.__cause__ or error).__name__,
        )
        return False



def benchmark_refs(payload: object) -> dict[str, str]:
    """The branch, tag or commit to read the benchmarked repository at, by repository id: the model must see the
    code that is measured, not the linked branch's. Empty when the diagnosis benchmarks nothing or names no ref."""
    sandbox = payload.get("sandbox") if isinstance(payload, dict) else None
    if not isinstance(sandbox, dict):
        return {}
    repository_id, ref = sandbox.get("repositoryId"), sandbox.get("ref")
    if isinstance(repository_id, str) and isinstance(ref, str) and ref.strip():
        return {repository_id: ref.strip()}
    return {}

@router.post("/{project_id}/diagnoses", response_model=DiagnosisResponse, status_code=201)
async def create_diagnosis(
    project_id: str,
    request: CreateDiagnosisRequest,
    background_tasks: BackgroundTasks,
    owner_id: str = Depends(current_owner),
    db: Session = Depends(get_db),
    project_service=Depends(get_project_service),
    runner=Depends(get_job_runner),
    dispatcher=Depends(get_job_dispatcher),
):
    """Create a new diagnosis in SPEC_DRAFT status and start the job that drafts its spec.

    Verifies the user owns the project first. The diagnosis and its queued job are saved in
    one transaction; the job starts in the background only after that commit succeeds.

    Args:
        project_id: Project UUID
        request: CreateDiagnosisRequest with request_payload
        owner_id: Garage UUID (from X-User-Id header, validated by dependency)
        db: SQLAlchemy session
        project_service: Project Service HTTP client

    Returns:
        DiagnosisResponse with new diagnosis data (status SPEC_DRAFT)

    Raises:
        HTTPException: 404 if not owned, 409 if the runner refuses a job, 503 if Project Service unavailable
    """
    # 1. Verify project ownership via internal Project Service call
    try:
        project = await project_service.get_project(project_id, owner_id)
    except ServiceUnavailableException:
        raise HTTPException(status_code=503, detail="Project Service unavailable")

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    sandbox = request.request_payload.get("sandbox", {})
    if "componentId" in sandbox:
        try:
            context = await project_service.get_project_context(project_id, owner_id)
        except ServiceUnavailableException:
            raise HTTPException(status_code=503, detail="Project Service unavailable")
        if context is None:
            raise HTTPException(status_code=404, detail="Project not found")
        components = context.get("components") if isinstance(context, dict) else None
        if not isinstance(components, list) or any(not isinstance(item, dict) for item in components):
            raise HTTPException(status_code=503, detail="Project component information unavailable")

        def same_uuid(value, expected):
            try:
                return UUID(str(value)) == UUID(expected)
            except (ValueError, TypeError, AttributeError):
                return False

        component = next((item for item in components
                          if same_uuid(item.get("id"), sandbox["componentId"])), None)
        if component is None:
            raise HTTPException(status_code=422,
                                detail="request_payload.sandbox.componentId: component does not belong to this project")
        if not same_uuid(component.get("repositoryId"), sandbox["repositoryId"]):
            raise HTTPException(status_code=422,
                                detail="request_payload.sandbox.repositoryId: repository does not match the selected component")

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
        db.flush()
        try:
            message = runner.enqueue(db, diagnosis.id)
        except JobRefused:
            db.rollback()
            raise
        db.commit()
        db.refresh(diagnosis)
        return diagnosis, message

    try:
        diagnosis, message = await asyncio.to_thread(_create_diagnosis)
    except JobRefused as e:
        raise HTTPException(status_code=409, detail=str(e))
    except (ValueError, TypeError) as e:
        raise HTTPException(status_code=400, detail=str(e))

    dispatched = True
    if dispatcher is None:
        background_tasks.add_task(runner.run_until_settled, message.job_id)
    else:
        dispatched = await _publish_job(dispatcher, message)
    response = DiagnosisResponse.model_validate(diagnosis)
    response.job = JobStatusResponse(status="QUEUED")
    if not dispatched:
        response.warnings.append(DISPATCH_PENDING_WARNING)
    return response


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
        diagnosis = db.query(Diagnosis).filter(
            Diagnosis.id == UUID(diagnosis_id),
            Diagnosis.project_id == UUID(project_id),
            Diagnosis.owner_id == UUID(owner_id),
        ).first()
        if diagnosis is None:
            return None, None, None
        latest_job = db.query(DiagnosisJob).filter(
            DiagnosisJob.diagnosis_id == diagnosis.id
        ).order_by(DiagnosisJob.queued_at.desc()).first()
        # Only a finished run has saved recommendations; ownership was checked above.
        stored = get_recommendations(db, diagnosis.id) if diagnosis.status == "COMPLETED" else None
        return diagnosis, latest_job, stored

    try:
        diagnosis, latest_job, stored_recommendations = await asyncio.to_thread(_get_diagnosis)
    except ValidationError:
        # Stored data disagrees with its own contract: a server problem, not a bad request.
        raise HTTPException(status_code=500, detail="Stored recommendations could not be read")
    except (ValueError, TypeError):
        # Invalid UUID format
        raise HTTPException(status_code=404, detail="Diagnosis not found")

    if not diagnosis:
        raise HTTPException(status_code=404, detail="Diagnosis not found")

    response = DiagnosisResponse.model_validate(diagnosis)
    response.warnings = stored_warnings(diagnosis.analysis_context)
    response.source_coverage = stored_source_coverage(diagnosis.analysis_context)
    if latest_job is not None:
        response.job = JobStatusResponse.model_validate(latest_job)
    if stored_recommendations is not None:
        response.recommendations = stored_recommendations["recommendations"]
    return response


async def _read_completed(project_id, diagnosis_id, owner_id, db, project_service, read, what):
    """What `read(db, diagnosis_id)` returns for a COMPLETED diagnosis the caller owns, with one set of rules.

    404 if the project or diagnosis is not found or not owned, 409 (with the current status) if the diagnosis is
    not COMPLETED yet, 503 if Project Service is unavailable, 500 if the stored `what` cannot be read.
    """
    try:
        project = await project_service.get_project(project_id, owner_id)
    except ServiceUnavailableException:
        raise HTTPException(status_code=503, detail="Project Service unavailable")

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    def _load():
        diagnosis = db.query(Diagnosis).filter(
            Diagnosis.id == UUID(diagnosis_id),
            Diagnosis.project_id == UUID(project_id),
            Diagnosis.owner_id == UUID(owner_id),
        ).first()
        if diagnosis is None:
            return None, None
        if diagnosis.status != "COMPLETED":
            return diagnosis.status, None
        return diagnosis.status, read(db, diagnosis.id)

    try:
        status, value = await asyncio.to_thread(_load)
    except (ResultStorageError, EvidenceStorageError):
        # Stored data disagrees with its own rules: a server problem, not a bad request.
        raise HTTPException(status_code=500, detail=f"Stored {what} could not be read")
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Diagnosis not found")

    if status is None:
        raise HTTPException(status_code=404, detail="Diagnosis not found")
    if status != "COMPLETED":
        raise HTTPException(
            status_code=409,
            detail=f"{what.capitalize()} not available: diagnosis status is {status}",
        )
    if value is None:
        raise HTTPException(status_code=500, detail=f"Stored {what} could not be read")

    return value


@router.get("/{project_id}/diagnoses/{diagnosis_id}/result")
async def get_diagnosis_result_endpoint(
    project_id: str,
    diagnosis_id: str,
    owner_id: str = Depends(current_owner),
    db: Session = Depends(get_db),
    project_service=Depends(get_project_service),
):
    """Return the saved final result of a COMPLETED diagnosis (rules: see _read_completed)."""
    return await _read_completed(project_id, diagnosis_id, owner_id, db, project_service,
                                 lambda session, did: get_diagnosis_result(session, did), "result")


@router.get("/{project_id}/diagnoses/{diagnosis_id}/evidence")
async def get_diagnosis_evidence_endpoint(
    project_id: str,
    diagnosis_id: str,
    owner_id: str = Depends(current_owner),
    db: Session = Depends(get_db),
    project_service=Depends(get_project_service),
):
    """Return the evidence behind a COMPLETED diagnosis: cited findings, code changes, every run and how it was
    measured (contracts/diagnosis-evidence.schema.json). Same rules as the result (see _read_completed)."""
    return await _read_completed(project_id, diagnosis_id, owner_id, db, project_service,
                                 lambda session, did: get_diagnosis_evidence(session, did), "evidence")


@router.post("/{project_id}/diagnoses/{diagnosis_id}/confirm-spec", response_model=DiagnosisResponse)
async def confirm_spec(
    project_id: str,
    diagnosis_id: str,
    background_tasks: BackgroundTasks,
    owner_id: str = Depends(current_owner),
    db: Session = Depends(get_db),
    project_service=Depends(get_project_service),
    repository_service=Depends(get_repository_service),
    runner=Depends(get_job_runner),
    dispatcher=Depends(get_job_dispatcher),
):
    """Confirm the drafted spec: save the project context, lock the spec and start the experiment.

    404 if the diagnosis or project is not found or not owned, 409 if the diagnosis is not a
    SPEC_DRAFT with a finished draft (or a job is already active), 422 if the project cannot be
    diagnosed as it is (for example it has no components), 503 if Project Service is unavailable.
    Nothing is locked unless every check passes.
    """
    def _lookup(lock: bool):
        query = db.query(Diagnosis).filter(
            Diagnosis.id == UUID(diagnosis_id),
            Diagnosis.project_id == UUID(project_id),
            Diagnosis.owner_id == UUID(owner_id),
        )
        return (query.with_for_update() if lock else query).first()

    def _confirmable(diagnosis) -> str | None:
        if diagnosis.status != "SPEC_DRAFT":
            return f"Only a diagnosis waiting for confirmation can be confirmed; this one is {diagnosis.status}"
        if diagnosis.draft_spec_payload is None:
            return "The spec draft is not ready yet"
        return None

    # 1. Cheap early check, then release the database connection before any network call.
    def _peek():
        diagnosis = _lookup(lock=False)
        problem = _confirmable(diagnosis) if diagnosis is not None else None
        payload = diagnosis.request_payload if diagnosis is not None else None
        goal = payload.get("goal", "") if isinstance(payload, dict) else ""
        db.rollback()
        return diagnosis is not None, problem, goal, benchmark_refs(payload)

    try:
        found, problem, goal, refs = await asyncio.to_thread(_peek)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Diagnosis not found")
    if not found:
        raise HTTPException(status_code=404, detail="Diagnosis not found")
    if problem:
        raise HTTPException(status_code=409, detail=problem)

    # 2. Project context (Project Service also checks that this user owns the project).
    try:
        context = await project_service.get_project_context(project_id, owner_id)
    except ServiceUnavailableException:
        raise HTTPException(status_code=503, detail="Project Service unavailable")
    if context is None:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        analysis_context = package_job_context(context)
    except ProjectContextUnusable as error:
        raise HTTPException(status_code=422, detail=str(error))

    # 2b. Repository code for the analysis, from the Repository Integration Service. It never raises:
    # whatever cannot be read becomes a warning, and the diagnosis goes on with project details only.
    # Done before the lock, like the call above.
    gathered = await gather_repository_files(context, repository_service, project_id, owner_id, goal=goal,
                                             refs=refs)
    analysis_context.update(files=gathered.files, filesRead=gathered.files_read, warnings=gathered.warnings)
    try:
        coverage = source_coverage(project_context_from_json(goal, analysis_context))
    except InvalidContext:
        # The job owns detailed context validation. Optional coverage reporting must not change it.
        coverage = None
    if coverage is not None:
        analysis_context["sourceCoverage"] = coverage
        partial, omitted = len(coverage["partialPaths"]), len(coverage["omittedPaths"])
        if partial or omitted:
            analysis_context["warnings"].append(
                f'Source coverage: {len(coverage["shownFiles"])} of {coverage["fetchedFiles"]} fetched files '
                f'are shown to the AI; {partial} are partial excerpts and {omitted} are omitted. '
                'The diagnosis covers a sample of the repository.'
            )

    # 3. Lock the diagnosis row, check again, then save the context and lock the spec in one transaction.
    def _confirm():
        diagnosis = _lookup(lock=True)
        if diagnosis is None:
            db.rollback()
            return None, None, "Diagnosis not found"
        problem = _confirmable(diagnosis)
        if problem:
            db.rollback()
            return None, None, problem
        diagnosis.analysis_context = analysis_context
        try:
            message = runner.confirm_spec(db, diagnosis.id)
        except JobRefused as refusal:
            db.rollback()
            return None, None, str(refusal)
        db.commit()
        db.refresh(diagnosis)
        return diagnosis, message, None

    diagnosis, message, problem = await asyncio.to_thread(_confirm)
    if problem:
        raise HTTPException(status_code=404 if problem == "Diagnosis not found" else 409, detail=problem)

    # Keep the existing local execution/cleanup path unless Service Bus is configured.
    dispatched = True
    if dispatcher is None:
        background_tasks.add_task(run_and_clean, runner, message.job_id, diagnosis.id, get_session_factory())
    else:
        dispatched = await _publish_job(dispatcher, message)
    response = DiagnosisResponse.model_validate(diagnosis)
    response.warnings = stored_warnings(diagnosis.analysis_context)
    if not dispatched:
        response.warnings.append(DISPATCH_PENDING_WARNING)
    response.source_coverage = stored_source_coverage(diagnosis.analysis_context)
    response.job = JobStatusResponse(status="QUEUED")
    return response


@router.get("/{project_id}/diagnoses", response_model=DiagnosisPage)
async def list_diagnoses(
    project_id: str,
    page: int = Query(0, ge=0),
    size: int = Query(20, ge=1),
    sort: str = Query("created_at,desc", pattern=r"^(created_at|createdAt),desc$"),
    owner_id: str = Depends(current_owner),
    db: Session = Depends(get_db),
    project_service=Depends(get_project_service),
):
    """A page of the project's diagnoses, newest first.

    `sort` has one supported value, created_at,desc (default); createdAt,desc is accepted because the
    history page already sends it. Any other value, a negative page or a size below 1 is a 422.
    A size above 100 is cut to 100. 404 if the project is not found or not owned, 503 if Project
    Service is unavailable.
    """
    size = min(size, MAX_PAGE_SIZE)
    try:
        project = await project_service.get_project(project_id, owner_id)
    except ServiceUnavailableException:
        raise HTTPException(status_code=503, detail="Project Service unavailable")
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    try:
        project_uuid = UUID(project_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Project not found")
    rows, total = await asyncio.to_thread(
        list_diagnosis_summaries, db, project_uuid, UUID(owner_id), page, size)

    total_pages = (total + size - 1) // size
    return DiagnosisPage(
        content=[DiagnosisSummary(**row) for row in rows],
        page=page, size=size, total_elements=total, total_pages=total_pages,
        last=page + 1 >= total_pages,
    )
