"""POST /internal/v1/sandbox-executions/{id}/results: where a sandbox's harness reports its runs.

Real storage and the real app; PostgreSQL only (storage marker)."""

import logging
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.config import Settings
from app.storage.database import create_session_factory
from app.storage.models import Diagnosis, LockedSpecRecord, SandboxExecutionRecord
from app.storage.sandbox import create_execution, list_executions
from test_recommendation_storage import prepare
from test_sandbox_execution_storage import RUNS, run
from test_storage import database  # noqa: F401  (module-scoped PostgreSQL fixture)

pytestmark = pytest.mark.storage


@pytest.fixture
def stack(database):  # noqa: F811
    engine, _ = database
    sessions = create_session_factory(engine)
    with sessions.begin() as session:
        diagnosis, _ = prepare(session)
        execution_id, token = create_execution(session, diagnosis.id, "sandboxA",
                                               datetime.now(timezone.utc) + timedelta(minutes=10))
        diagnosis_id = diagnosis.id
    from app.main import create_app
    app = create_app(Settings(app_name="internal-test", environment="dev-local",
                              gemini_api_key="test-only-gemini", openai_api_key="test-only-openai"))

    async def real_db():
        session = sessions()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = real_db
    yield TestClient(app), sessions, diagnosis_id, execution_id, token
    with Session(engine) as session, session.begin():
        for model in (SandboxExecutionRecord, LockedSpecRecord):
            session.execute(model.__table__.delete().where(model.diagnosis_id == diagnosis_id))
        session.execute(Diagnosis.__table__.delete().where(Diagnosis.id == diagnosis_id))


def post(client, execution_id, token=None, body=None, scheme="Bearer"):
    headers = {"Authorization": f"{scheme} {token}"} if token else {}
    return client.post(f"/internal/v1/sandbox-executions/{execution_id}/results",
                       json={"results": RUNS} if body is None else body, headers=headers)


def status(stack) -> str:
    _, sessions, diagnosis_id, _, _ = stack
    with sessions() as session:
        return list_executions(session, diagnosis_id)[0].status


def test_the_harness_s_results_are_accepted_with_its_token(stack):
    client, _, _, execution_id, token = stack

    response = post(client, execution_id, token)

    assert (response.status_code, response.content) == (204, b"")
    assert status(stack) == "REPORTED"


@pytest.mark.parametrize("make_token, scheme", [
    (lambda token: None, "Bearer"), (lambda token: token + "x", "Bearer"), (lambda token: token, "Basic"),
], ids=["no token", "wrong token", "not a bearer token"])
def test_a_missing_or_wrong_token_is_401_and_changes_nothing(stack, make_token, scheme):
    client, _, _, execution_id, token = stack

    response = post(client, execution_id, make_token(token), scheme=scheme)

    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["title"] == "Unauthorized"
    assert status(stack) == "PENDING"


@pytest.mark.parametrize("execution_id", ["00000000-0000-4000-8000-000000000000", "not-a-uuid"],
                         ids=["unknown", "not a uuid"])
def test_an_unknown_execution_is_404(stack, execution_id):
    client, _, _, _, token = stack

    assert post(client, execution_id, token).status_code == 404


def test_a_second_report_is_409_and_the_first_stands(stack):
    client, sessions, diagnosis_id, execution_id, token = stack
    post(client, execution_id, token)

    response = post(client, execution_id, token, body={"results": [run(1), run(2), run(3, metrics={"latencyP95": 1})]})

    assert response.status_code == 409
    with sessions() as session:
        assert list_executions(session, diagnosis_id)[0].results == RUNS


@pytest.mark.parametrize("body, errors", [
    ({"results": [run(1), run(2)]}, [{"path": "results", "message": "run 3 is missing; the spec asks for 3 runs"}]),
    ({"runs": RUNS}, [{"path": "results", "message": "must be a list"}]),
    ([1, 2], [{"path": "(body)", "message": "must be an object with a results list"}]),
], ids=["missing run", "wrong key", "not an object"])
def test_invalid_results_are_422_with_every_problem(stack, body, errors):
    client, _, _, execution_id, token = stack

    response = post(client, execution_id, token, body=body)

    assert response.status_code == 422
    assert (response.json()["title"], response.json()["errors"]) == ("Unprocessable Content", errors)
    assert status(stack) == "PENDING"


def test_the_token_is_checked_before_the_body(stack):
    client, _, _, execution_id, token = stack

    assert post(client, execution_id, token + "x", body=[1, 2]).status_code == 401


def test_a_late_report_is_409_and_the_execution_stays_timed_out(stack):
    client, sessions, _, execution_id, token = stack
    with sessions.begin() as session:
        session.get(SandboxExecutionRecord, execution_id).deadline_at = datetime.now(timezone.utc) - timedelta(seconds=1)

    response = post(client, execution_id, token)

    assert response.status_code == 409
    assert status(stack) == "TIMED_OUT"


def test_the_token_is_never_echoed_or_logged(stack, caplog):
    client, _, _, execution_id, token = stack

    with caplog.at_level(logging.DEBUG):
        responses = [post(client, execution_id, token + "x"), post(client, execution_id, token, body={"results": []}),
                     post(client, execution_id, token)]

    for response in responses:
        assert token not in response.text
    assert token not in caplog.text
