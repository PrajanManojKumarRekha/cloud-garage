"""Tests for GET /diagnoses/{id} endpoint (single diagnosis read)."""

import pytest
from uuid import uuid4, UUID
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

from app.api.project_service import ServiceUnavailableException
from app.api.dependencies import get_project_service, get_db
from app.storage.models import Diagnosis, DiagnosisJob
from app.config import Settings


@pytest.fixture
def test_settings(monkeypatch):
    """Create test settings."""
    # Set database URL for tests (in-memory SQLite is not compatible with PostgreSQL dialects)
    # We'll mock database operations anyway, so this just needs to be a valid format
    import os
    monkeypatch.setenv("DIAGNOSIS_DATABASE_URL", "postgresql+psycopg://user:pass@localhost/test_db")

    return Settings(
        app_name="diagnosis-service-test",
        environment="dev-local",
        gemini_api_key="test-only-gemini",
        openai_api_key="test-only-openai",
    )


@pytest.fixture
def app(test_settings):
    """Create FastAPI app for testing."""
    from app.main import create_app
    return create_app(test_settings)


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_overrides(app):
    """Clear dependency overrides after each test."""
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def owner_id():
    """Consistent test owner UUID."""
    return str(uuid4())


@pytest.fixture
def project_id():
    """Consistent test project UUID."""
    return str(uuid4())


@pytest.fixture
def diagnosis_id():
    """Consistent test diagnosis UUID."""
    return str(uuid4())


@pytest.fixture
def sample_diagnosis(owner_id, project_id, diagnosis_id):
    """Create a sample Diagnosis object (not persisted)."""
    return Diagnosis(
        id=UUID(diagnosis_id),
        project_id=UUID(project_id),
        owner_id=UUID(owner_id),
        status="SPEC_DRAFT",
        request_payload={"prompt": "Make my API faster"},
        analysis_context=None,
        draft_spec_payload=None,
        completed_at=None,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


def make_db(diagnosis, job=None):
    """A fake session: Diagnosis lookups return the diagnosis, DiagnosisJob lookups return the latest job."""
    diagnosis_query = MagicMock()
    diagnosis_query.filter.return_value.first.return_value = diagnosis
    job_query = MagicMock()
    job_query.filter.return_value.order_by.return_value.first.return_value = job
    db = MagicMock()
    db.query.side_effect = lambda model: job_query if model is DiagnosisJob else diagnosis_query
    return db


def wire(app, project_id, db):
    service = AsyncMock()
    service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: service

    async def fake_get_db():
        yield db

    app.dependency_overrides[get_db] = fake_get_db


def test_get_diagnosis_without_a_job_has_no_job_block(client, app, owner_id, project_id, diagnosis_id, sample_diagnosis):
    wire(app, project_id, make_db(sample_diagnosis, job=None))
    response = client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}", headers={"X-User-Id": owner_id})
    assert response.status_code == 200
    assert response.json()["job"] is None


def test_get_returns_coverage_after_raw_source_has_been_removed(
    client, app, owner_id, project_id, diagnosis_id, sample_diagnosis,
):
    coverage = {"fetchedFiles": 1, "shownFiles": [{"path": "src/orders.py", "excerpt": "source lines 3-8 (partial)"}],
                "omittedPaths": [], "partialPaths": ["src/orders.py"]}
    sample_diagnosis.analysis_context = {"files": [], "sourceCoverage": coverage}
    wire(app, project_id, make_db(sample_diagnosis, job=None))

    response = client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}",
                          headers={"X-User-Id": owner_id})

    assert response.status_code == 200
    assert response.json()["source_coverage"] == coverage
    assert "analysis_context" not in response.json()


@pytest.mark.parametrize("job_fields, expected", [
    ({"status": "QUEUED"},
     {"status": "QUEUED", "error_code": None, "error_message": None, "next_retry_at": None}),
    ({"status": "RETRYING", "error_code": "llm_unavailable",
      "error_message": "The language model providers were unavailable.",
      "next_retry_at": datetime(2026, 10, 29, 12, 0, tzinfo=timezone.utc)},
     {"status": "RETRYING", "error_code": "llm_unavailable",
      "error_message": "The language model providers were unavailable.",
      "next_retry_at": "2026-10-29T12:00:00Z"}),
    ({"status": "FAILED", "error_code": "bad_context",
      "error_message": "The diagnosis is missing its goal or project context, or they are malformed."},
     {"status": "FAILED", "error_code": "bad_context",
      "error_message": "The diagnosis is missing its goal or project context, or they are malformed.",
      "next_retry_at": None}),
])
def test_get_diagnosis_shows_the_latest_job(
    client, app, owner_id, project_id, diagnosis_id, sample_diagnosis, job_fields, expected
):
    job = DiagnosisJob(diagnosis_id=UUID(diagnosis_id), project_id=UUID(project_id), retry_limit=2, **job_fields)
    wire(app, project_id, make_db(sample_diagnosis, job))

    response = client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}", headers={"X-User-Id": owner_id})

    assert response.status_code == 200
    assert response.json()["job"] == expected


def test_job_block_never_exposes_job_internals(client, app, owner_id, project_id, diagnosis_id, sample_diagnosis):
    job = DiagnosisJob(diagnosis_id=UUID(diagnosis_id), project_id=UUID(project_id), retry_limit=2, status="RUNNING",
                       attempt_count=1)
    wire(app, project_id, make_db(sample_diagnosis, job))
    response = client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}", headers={"X-User-Id": owner_id})
    assert set(response.json()["job"]) == {"status", "error_code", "error_message", "next_retry_at"}


def test_get_diagnosis_success(client, app, owner_id, project_id, diagnosis_id, sample_diagnosis):
    """Successful diagnosis retrieval returns 200 with diagnosis data."""
    # Setup: Mock Project Service to return valid project
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: mock_service

    wire_db = make_db(sample_diagnosis)
    async def mock_get_db():
        yield wire_db

    app.dependency_overrides[get_db] = mock_get_db

    # Request with valid identity header
    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}",
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == diagnosis_id
    assert data["project_id"] == project_id
    assert data["owner_id"] == owner_id
    assert data["status"] == "SPEC_DRAFT"
    assert data["request_payload"] == {"prompt": "Make my API faster"}
    assert "analysis_context" not in data


def test_get_diagnosis_not_found(client, app, owner_id, project_id, diagnosis_id):
    """404 when diagnosis doesn't exist."""
    # Setup: Mock Project Service to return valid project
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: mock_service

    # Mock database query returning None
    mock_db = MagicMock()
    mock_query = MagicMock()
    mock_query.filter.return_value.first.return_value = None
    mock_db.query.return_value = mock_query

    async def mock_get_db():
        yield mock_db

    app.dependency_overrides[get_db] = mock_get_db

    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}",
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 404
    assert response.json()["status"] == 404
    assert "Diagnosis not found" in response.json()["detail"]


def test_get_diagnosis_project_not_found(client, app, owner_id, project_id, diagnosis_id):
    """404 when user doesn't own the project."""
    # Setup: Mock Project Service to return 404 (not found or not owned)
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value=None)
    app.dependency_overrides[get_project_service] = lambda: mock_service

    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}",
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 404
    assert "Project not found" in response.json()["detail"]


def test_get_diagnosis_project_service_unavailable(client, app, owner_id, project_id, diagnosis_id):
    """503 when Project Service is unavailable."""
    # Setup: Mock Project Service to raise ServiceUnavailableException
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(side_effect=ServiceUnavailableException("Timeout"))
    app.dependency_overrides[get_project_service] = lambda: mock_service

    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}",
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 503
    assert response.json()["status"] == 503
    assert "Project Service unavailable" in response.json()["detail"]


def test_get_diagnosis_missing_identity_header(client, project_id, diagnosis_id):
    """401 when X-User-Id header is missing."""
    response = client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}")

    assert response.status_code == 401
    assert "Missing" in response.json()["detail"]


def test_get_diagnosis_invalid_uuid_format(client, project_id, diagnosis_id):
    """401 when X-User-Id has invalid UUID format."""
    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}",
        headers={"X-User-Id": "not-a-uuid"}
    )

    assert response.status_code == 401
    assert "Invalid" in response.json()["detail"]


def test_get_diagnosis_invalid_diagnosis_id_format(client, app, owner_id, project_id):
    """404 when diagnosis_id is not a valid UUID."""
    # Mock project service to return valid project
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: mock_service

    # Don't need to mock db since the UUID parse will fail before querying

    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/not-a-uuid",
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 404
    assert "Diagnosis not found" in response.json()["detail"]


def test_get_diagnosis_wrong_project_ownership(client, app, owner_id, project_id, diagnosis_id):
    """404 when diagnosis exists but belongs to different project."""
    different_project_id = str(uuid4())

    # Setup: Mock Project Service to return the request project
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: mock_service

    # Mock database with diagnosis from different project
    # Query filters by project_id, owner_id, and diagnosis_id, so returns None
    mock_db = MagicMock()
    mock_query = MagicMock()
    mock_query.filter.return_value.first.return_value = None
    mock_db.query.return_value = mock_query

    async def mock_get_db():
        yield mock_db

    app.dependency_overrides[get_db] = mock_get_db

    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}",
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 404
    assert "Diagnosis not found" in response.json()["detail"]


def test_get_diagnosis_returns_the_stored_warnings_but_never_the_stored_code(
    client, app, owner_id, project_id, diagnosis_id, sample_diagnosis
):
    sample_diagnosis.analysis_context = {
        "files": [{"path": "src/app.py", "content": "SECRET BODY OF THE CODE"}],
        "filesRead": [{"repositoryId": "r1", "paths": ["src/app.py"]}],
        "warnings": ["First warning.", "Second warning."],
        "project": {"project": {"name": "shop"}},
    }
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: mock_service
    wire_db = make_db(sample_diagnosis)

    async def mock_get_db():
        yield wire_db

    app.dependency_overrides[get_db] = mock_get_db

    response = client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}", headers={"X-User-Id": owner_id})

    assert response.status_code == 200
    assert response.json()["warnings"] == ["First warning.", "Second warning."]
    assert "SECRET BODY" not in response.text
    assert "analysis_context" not in response.json() and "filesRead" not in response.json()


def test_get_diagnosis_without_stored_warnings_returns_an_empty_list(
    client, app, owner_id, project_id, diagnosis_id, sample_diagnosis
):
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: mock_service
    wire_db = make_db(sample_diagnosis)

    async def mock_get_db():
        yield wire_db

    app.dependency_overrides[get_db] = mock_get_db

    response = client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}", headers={"X-User-Id": owner_id})

    assert response.json()["warnings"] == []

def test_get_completed_diagnosis_includes_its_ranked_recommendations(
    client, app, monkeypatch, owner_id, project_id, diagnosis_id, sample_diagnosis
):
    from app.api import routes

    sample_diagnosis.status = "COMPLETED"
    stored = {"recommendations": [{"rank": 1, "title": "Cache the lookup"}, {"rank": 2, "title": "Batch the writes"}]}
    reads = []
    monkeypatch.setattr(routes, "get_recommendations", lambda db, diagnosis: reads.append(diagnosis) or stored)
    wire(app, project_id, make_db(sample_diagnosis))

    response = client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}", headers={"X-User-Id": owner_id})

    assert response.status_code == 200
    assert response.json()["recommendations"] == stored["recommendations"]
    assert reads == [UUID(diagnosis_id)]


def test_unfinished_diagnosis_does_not_read_recommendations(
    client, app, monkeypatch, owner_id, project_id, diagnosis_id, sample_diagnosis
):
    from app.api import routes

    def unexpected(*_args):
        raise AssertionError("recommendations are only read for a completed diagnosis")

    monkeypatch.setattr(routes, "get_recommendations", unexpected)
    wire(app, project_id, make_db(sample_diagnosis))

    response = client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}", headers={"X-User-Id": owner_id})

    assert response.status_code == 200
    assert response.json()["recommendations"] == []

def test_completed_diagnosis_without_saved_recommendations_returns_an_empty_list(
    client, app, monkeypatch, owner_id, project_id, diagnosis_id, sample_diagnosis
):
    from app.api import routes

    sample_diagnosis.status = "COMPLETED"
    monkeypatch.setattr(routes, "get_recommendations", lambda db, diagnosis: None)
    wire(app, project_id, make_db(sample_diagnosis))

    response = client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}", headers={"X-User-Id": owner_id})

    assert response.json()["recommendations"] == []

def test_unreadable_stored_recommendations_are_a_server_error(
    client, app, monkeypatch, owner_id, project_id, diagnosis_id, sample_diagnosis
):
    from jsonschema import ValidationError

    from app.api import routes

    def broken(*_args):
        raise ValidationError("rank is missing")

    sample_diagnosis.status = "COMPLETED"
    monkeypatch.setattr(routes, "get_recommendations", broken)
    wire(app, project_id, make_db(sample_diagnosis))

    response = client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}", headers={"X-User-Id": owner_id})

    assert response.status_code == 500
    assert response.json()["detail"] == "Stored recommendations could not be read"


def test_completed_diagnosis_with_linked_recommendation_rows_still_reads(
    client, app, monkeypatch, owner_id, project_id, diagnosis_id, sample_diagnosis
):
    """The Diagnosis row's own `recommendations` relationship must not leak into the response."""
    from app.api import routes
    from app.storage.models import RecommendationRecord

    sample_diagnosis.status = "COMPLETED"
    payload = {"rank": 1, "title": "Cache the lookup", "bottleneck": {"type": "cpu", "componentId": "c1"}}
    sample_diagnosis.recommendations = [
        RecommendationRecord(diagnosis_id=UUID(diagnosis_id), rank=1, payload=payload, bottleneck_type="cpu")
    ]
    monkeypatch.setattr(routes, "get_recommendations", lambda db, diagnosis: {"recommendations": [payload]})
    wire(app, project_id, make_db(sample_diagnosis))

    response = client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}", headers={"X-User-Id": owner_id})

    assert response.status_code == 200
    assert response.json()["recommendations"] == [payload]

