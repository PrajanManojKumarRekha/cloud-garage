"""Tests for GET /projects/{projectId}/diagnoses/{diagnosisId}/evidence: the same rules as /result."""

from unittest.mock import MagicMock

import pytest

from app.storage.evidence import EvidenceStorageError
from test_diagnosis_result import (  # noqa: F401  (fixtures and helpers shared with the /result tests)
    _diagnosis, _wire, app, client, clear_overrides, diagnosis_id, owner_id, project_id,
)

EVIDENCE = {"measuredWith": {"durationSeconds": 30, "virtualUsers": 4, "runs": 3, "seed": 0, "source": "sandbox"},
            "recorded": {"findings": True, "codeChanges": True}, "findings": [], "recommendations": [], "variants": []}


def _get(client, project_id, diagnosis_id, owner_id=None):
    headers = {"X-User-Id": owner_id} if owner_id else {}
    return client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}/evidence", headers=headers)


def test_evidence_success(client, app, monkeypatch, owner_id, project_id, diagnosis_id):
    _wire(app, project_id, _diagnosis(owner_id, project_id, diagnosis_id, "COMPLETED"))
    reader = MagicMock(return_value=EVIDENCE)
    monkeypatch.setattr("app.api.routes.get_diagnosis_evidence", lambda db, did: reader(str(did)))

    response = _get(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 200
    assert response.json() == EVIDENCE
    reader.assert_called_once_with(diagnosis_id)


@pytest.mark.parametrize("status", ["SPEC_DRAFT", "SPEC_LOCKED", "RUNNING", "FAILED"])
def test_evidence_not_completed_returns_409_with_status(
    client, app, monkeypatch, owner_id, project_id, diagnosis_id, status
):
    _wire(app, project_id, _diagnosis(owner_id, project_id, diagnosis_id, status))
    reader = MagicMock()
    monkeypatch.setattr("app.api.routes.get_diagnosis_evidence", reader)

    response = _get(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 409
    assert status in response.json()["detail"]
    reader.assert_not_called()


def test_evidence_diagnosis_not_found(client, app, owner_id, project_id, diagnosis_id):
    _wire(app, project_id, None)
    response = _get(client, project_id, diagnosis_id, owner_id)
    assert response.status_code == 404
    assert "Diagnosis not found" in response.json()["detail"]


def test_evidence_of_another_owners_diagnosis_is_not_found(client, app, monkeypatch, owner_id, project_id, diagnosis_id):
    """The query filters on the caller's owner id, so a diagnosis owned by someone else is simply not found."""
    _wire(app, project_id, None)
    reader = MagicMock()
    monkeypatch.setattr("app.api.routes.get_diagnosis_evidence", reader)

    response = _get(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 404
    reader.assert_not_called()


def test_evidence_invalid_diagnosis_id(client, app, owner_id, project_id):
    _wire(app, project_id, None)
    assert _get(client, project_id, "not-a-uuid", owner_id).status_code == 404


def test_evidence_project_not_found(client, app, owner_id, project_id, diagnosis_id):
    _wire(app, project_id, project="missing")
    response = _get(client, project_id, diagnosis_id, owner_id)
    assert response.status_code == 404
    assert "Project not found" in response.json()["detail"]


def test_evidence_project_service_unavailable(client, app, owner_id, project_id, diagnosis_id):
    _wire(app, project_id, project="down")
    assert _get(client, project_id, diagnosis_id, owner_id).status_code == 503


def test_evidence_missing_identity(client, project_id, diagnosis_id):
    assert _get(client, project_id, diagnosis_id).status_code == 401


def test_evidence_that_cannot_be_read_is_500_without_leaking_detail(
    client, app, monkeypatch, owner_id, project_id, diagnosis_id
):
    _wire(app, project_id, _diagnosis(owner_id, project_id, diagnosis_id, "COMPLETED"))

    def broken(db, did):
        raise EvidenceStorageError("internal detail that must stay private")

    monkeypatch.setattr("app.api.routes.get_diagnosis_evidence", broken)

    response = _get(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 500
    assert "Stored evidence" in response.json()["detail"]
    assert "internal detail" not in response.text
