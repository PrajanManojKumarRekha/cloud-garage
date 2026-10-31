"""Tests for GET /projects/{projectId}/diagnoses (history list): paging, sort and error rules."""

import pytest
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.dependencies import get_db, get_project_service
from app.api.project_service import ServiceUnavailableException
from app.api.schemas import DiagnosisSummary
from app.config import Settings


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv("DIAGNOSIS_DATABASE_URL", "postgresql+psycopg://user:pass@localhost/test_db")
    from app.main import create_app
    return create_app(Settings(
        app_name="diagnosis-service-test",
        environment="dev-local",
        gemini_api_key="test-only-gemini",
        openai_api_key="test-only-openai",
    ))


@pytest.fixture
def client(app):
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_overrides(app):
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def owner_id():
    return str(uuid4())


@pytest.fixture
def project_id():
    return str(uuid4())


def row(project_id, **changes):
    now = datetime(2026, 10, 28, 18, 30, tzinfo=timezone.utc)
    base = {
        "id": uuid4(), "project_id": project_id, "goal": "Make checkout faster", "status": "COMPLETED",
        "created_at": now, "updated_at": now, "completed_at": now, "job_status": "COMPLETED",
        "top_bottleneck_type": "database", "finding_count": 5,
    }
    base.update(changes)
    return base


@pytest.fixture
def helper(monkeypatch):
    fake = MagicMock(return_value=([], 0))
    monkeypatch.setattr("app.api.routes.list_diagnosis_summaries", fake)
    return fake


@pytest.fixture
def wired(app, project_id):
    service = AsyncMock()
    service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: service

    async def fake_get_db():
        yield MagicMock()

    app.dependency_overrides[get_db] = fake_get_db
    return service


def _list(client, project_id, owner_id=None, **params):
    headers = {"X-User-Id": owner_id} if owner_id else {}
    return client.get(f"/api/v1/projects/{project_id}/diagnoses", params=params, headers=headers)


def test_returns_the_agreed_envelope_and_row_fields(client, wired, helper, owner_id, project_id):
    helper.return_value = ([row(project_id)], 1)

    response = _list(client, project_id, owner_id)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"content", "page", "size", "total_elements", "total_pages", "last"}
    assert (body["page"], body["size"], body["total_elements"], body["total_pages"], body["last"]) == (0, 20, 1, 1, True)
    assert set(body["content"][0]) == {
        "id", "project_id", "goal", "status", "created_at", "updated_at", "completed_at",
        "job_status", "top_bottleneck_type", "finding_count"}
    assert body["content"][0]["created_at"] == "2026-10-28T18:30:00Z"
    assert "highest_severity" not in body["content"][0]


def test_timestamps_from_a_non_utc_database_are_sent_in_utc(client, wired, helper, owner_id, project_id):
    chicago = timezone(timedelta(hours=-5))
    local = datetime(2026, 10, 28, 13, 30, tzinfo=chicago)
    helper.return_value = ([row(project_id, created_at=local, updated_at=local, completed_at=local)], 1)

    item = _list(client, project_id, owner_id).json()["content"][0]

    assert [item[key] for key in ("created_at", "updated_at", "completed_at")] == ["2026-10-28T18:30:00Z"] * 3


@pytest.mark.parametrize("naive", [datetime(2026, 10, 28, 18, 30), "2026-10-28T18:30:00"])
def test_a_timestamp_without_a_time_zone_is_rejected_not_guessed(project_id, naive):
    with pytest.raises(ValidationError, match="timezone"):
        DiagnosisSummary(**row(project_id, completed_at=None, created_at=naive))


def test_unfinished_rows_have_null_summaries(client, wired, helper, owner_id, project_id):
    helper.return_value = ([row(project_id, status="SPEC_DRAFT", completed_at=None, job_status=None,
                                top_bottleneck_type=None, finding_count=None, goal=None)], 1)

    item = _list(client, project_id, owner_id).json()["content"][0]

    assert [item[key] for key in ("completed_at", "job_status", "top_bottleneck_type", "finding_count", "goal")] \
        == [None] * 5


def test_the_helper_gets_the_caller_the_project_and_the_page(client, wired, helper, owner_id, project_id):
    _list(client, project_id, owner_id, page=2, size=10)

    session, project, owner, page, size = helper.call_args.args
    assert (str(project), str(owner), page, size) == (project_id, owner_id, 2, 10)


@pytest.mark.parametrize("total, size, page, pages, last", [
    (0, 20, 0, 0, True),
    (1, 20, 0, 1, True),
    (20, 20, 0, 1, True),
    (21, 20, 0, 2, False),
    (21, 20, 1, 2, True),
    (45, 10, 3, 5, False),
    (45, 10, 4, 5, True),
    (5, 10, 3, 1, True),
])
def test_page_arithmetic(client, wired, helper, owner_id, project_id, total, size, page, pages, last):
    helper.return_value = ([], total)

    body = _list(client, project_id, owner_id, page=page, size=size).json()

    assert (body["total_elements"], body["total_pages"], body["last"]) == (total, pages, last)


def test_defaults_are_page_0_size_20(client, wired, helper, owner_id, project_id):
    body = _list(client, project_id, owner_id).json()
    assert (body["page"], body["size"]) == (0, 20)


def test_a_size_above_100_is_cut_to_100_and_reported_as_100(client, wired, helper, owner_id, project_id):
    body = _list(client, project_id, owner_id, size=500).json()

    assert body["size"] == 100
    assert helper.call_args.args[4] == 100


@pytest.mark.parametrize("params", [{"page": -1}, {"size": 0}, {"size": -5}, {"page": "x"}])
def test_a_bad_page_or_size_is_422_and_nothing_is_read(client, wired, helper, owner_id, project_id, params):
    response = _list(client, project_id, owner_id, **params)

    assert response.status_code == 422
    helper.assert_not_called()


@pytest.mark.parametrize("sort", ["created_at,desc", "createdAt,desc"])
def test_the_supported_sort_and_its_alias_are_accepted(client, wired, helper, owner_id, project_id, sort):
    assert _list(client, project_id, owner_id, sort=sort).status_code == 200


@pytest.mark.parametrize("sort", ["created_at,asc", "status,desc", "createdAt", "id,desc", ""])
def test_any_other_sort_is_422_and_names_the_parameter(client, wired, helper, owner_id, project_id, sort):
    response = _list(client, project_id, owner_id, sort=sort)

    assert response.status_code == 422
    assert "sort" in str(response.json()["detail"])
    helper.assert_not_called()


def test_a_project_that_is_not_theirs_is_404(client, wired, helper, owner_id, project_id):
    wired.get_project = AsyncMock(return_value=None)
    response = _list(client, project_id, owner_id)
    assert response.status_code == 404
    helper.assert_not_called()


def test_an_invalid_project_id_is_404(client, wired, helper, owner_id):
    response = _list(client, "not-a-uuid", owner_id)
    assert response.status_code == 404
    helper.assert_not_called()


def test_project_service_down_is_503(client, wired, helper, owner_id, project_id):
    wired.get_project = AsyncMock(side_effect=ServiceUnavailableException("down"))
    assert _list(client, project_id, owner_id).status_code == 503
    helper.assert_not_called()


def test_missing_identity_is_401(client, wired, helper, project_id):
    assert _list(client, project_id).status_code == 401
