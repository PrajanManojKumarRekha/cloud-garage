"""The whole repository-files flow, on real storage and the real app: create, draft, confirm with code, run,
complete, and the clean-up of the stored code, including an interrupted run and a restart.

Only the HTTP calls to Project Service and the Repository Integration Service are faked (and the fake checks
the shared secret the way the Java service does); the model is scripted. PostgreSQL only (storage marker, see test_storage.py).
"""

import logging
import time
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.api import dependencies
from app.api.raw_code import purge_stale_raw_code
from app.config import Settings
from app.llm.client import LlmClient
from app.storage.database import create_session_factory
from test_jobs_runner import API, DB, SPEC_REPLY, recommendations_reply
from test_storage import database  # noqa: F401  (module-scoped PostgreSQL fixture)

pytestmark = pytest.mark.storage

PROJECT_BASE = "http://project-service:8080"
REPOSITORY_BASE = "http://repository-integration-service:8080"
SECRET = "flow-test-shared-secret"
OWNER = str(uuid4())
PROJECT = str(uuid4())
REPO = str(uuid4())

CHECKOUT = "def checkout(items):\n    return [price(i) for i in items]  # CODE-MARKER-checkout\n"
SETTINGS_PY = 'DB_PASSWORD = "hunter22x"  # CODE-MARKER-settings\nTIMEOUT = 30\n'
OUTSIDE = "def unrelated(): pass  # CODE-MARKER-outside-the-source-folder\n"
DOTENV = "TOKEN=abc123abc123  # CODE-MARKER-dotenv\n"
FILES = {"src/checkout.py": CHECKOUT, "src/settings.py": SETTINGS_PY, "README.md": OUTSIDE, "src/.env": DOTENV}
MARKERS = ["CODE-MARKER", "def checkout(items)", "hunter22x", "abc123abc123", "TIMEOUT = 30"]

CONTEXT = {
    "project": {"name": "Shop", "description": "Online store", "architectureType": "microservices"},
    "components": [
        {"id": DB, "name": "orders-db", "componentType": "DATABASE", "repositoryId": REPO, "sourcePath": "src"},
        {"id": API, "name": "checkout-api", "componentType": "SERVICE", "repositoryId": REPO, "sourcePath": "src"},
    ],
    "relationships": [], "environments": [], "integrations": [], "databaseMetadata": [],
}


class RecordingLlm(LlmClient):
    """Replies in order, then repeats the last; remembers every prompt it was given."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.prompts = []

    async def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]

    @property
    def analysis_prompt(self):
        return next(p for p in self.prompts if "<components>" in p)


LINKED = [{"id": REPO, "name": "shop", "repositoryUrl": "https://github.com/acme/shop", "provider": "github",
           "defaultBranch": "main"}]


class FakeServices:
    """Answers like Project Service (project and context, which no longer lists repositories) and the
    Repository Integration Service (linked repositories and files, behind the shared-secret check on /internal)."""

    def __init__(self, internal_status=200):
        self.internal_status = internal_status
        self.requests = []  # (url, headers, params)

    @staticmethod
    def _reply(status, body, url):
        return httpx.Response(status, json=body, request=httpx.Request("GET", url))

    async def get(self, url, headers=None, params=None):
        headers = headers or {}
        self.requests.append((url, headers, params))
        project = f"{PROJECT_BASE}/api/v1/projects/{PROJECT}"
        if url == project:
            return self._reply(200, {"id": PROJECT}, url)
        if url == f"{project}/context":
            return self._reply(200, CONTEXT, url)
        if url.startswith(f"{REPOSITORY_BASE}/internal/"):
            if headers.get("X-Internal-Secret") != SECRET:
                return self._reply(401, {"title": "Internal access refused"}, url)
            repositories = f"{REPOSITORY_BASE}/internal/v1/projects/{PROJECT}/repositories"
            files = f"{repositories}/{REPO}/files"
            if url == repositories:
                return self._reply(200, {"repositories": LINKED}, url)
            # Like a stored credential that stopped working: listing repositories still works, files do not.
            if self.internal_status != 200:
                return self._reply(self.internal_status, {"title": "refused"}, url)
            if url == files:
                return self._reply(200, {"ref": "main", "truncated": False,
                                         "files": [{"path": p, "size": len(t)} for p, t in FILES.items()]}, url)
            if url == f"{files}/content":
                wanted = [value for _, value in params]
                return self._reply(200, {"files": [{"path": p, "content": FILES[p]} for p in wanted if p in FILES],
                                         "skipped": [{"path": p, "reason": "not_found"} for p in wanted if p not in FILES]}, url)
        return self._reply(404, {"title": "not found"}, url)

    @property
    def internal_requests(self):
        return [r for r in self.requests if r[0].startswith(f"{REPOSITORY_BASE}/internal/")]

    @property
    def project_service_requests(self):
        return [r for r in self.requests if r[0].startswith(PROJECT_BASE)]

    @property
    def paths_read(self):
        return [value for path, _, params in self.requests if path.endswith("/files/content") for _, value in params]


@pytest.fixture
def stack(database, monkeypatch):  # noqa: F811
    engine, _ = database
    # conftest clears DIAGNOSIS_* variables, so take the URL from the engine the fixture already built.
    monkeypatch.setenv("DIAGNOSIS_DATABASE_URL", engine.url.render_as_string(hide_password=False))
    monkeypatch.setenv("PROJECT_SERVICE_URI", PROJECT_BASE)
    monkeypatch.setenv("REPOSITORY_SERVICE_URI", REPOSITORY_BASE)
    monkeypatch.setenv("INTERNAL_API_SECRET", SECRET)
    monkeypatch.setattr(dependencies, "_session_factory", None)
    fake = FakeServices()
    monkeypatch.setattr(httpx.AsyncClient, "get", lambda self, url, headers=None, params=None: fake.get(url, headers, params))
    factory = create_session_factory(engine)
    yield fake, engine, factory
    with factory() as session:  # the dedicated test database (test_storage enforces its name): start clean
        session.execute(text("TRUNCATE diagnoses CASCADE"))
        session.commit()


def build_app(llm):
    from app.main import create_app

    application = create_app(Settings(
        app_name="flow-test", environment="dev-local", gemini_api_key="test-only-gemini", openai_api_key="test-only-openai",
    ))
    application.state.llm_client = llm
    application.state.job_runner = None
    return application


HEADERS = {"X-User-Id": OWNER}
URL = f"/api/v1/projects/{PROJECT}/diagnoses"


def create_and_draft(client):
    created = client.post(URL, json={"request_payload": {"goal": "Make checkout faster"}}, headers=HEADERS)
    assert created.status_code == 201, created.text
    return created.json()["id"]


def confirm(client, diagnosis_id):
    return client.post(f"{URL}/{diagnosis_id}/confirm-spec", headers=HEADERS)


def row(factory, diagnosis_id):
    with factory() as session:
        status, context = session.execute(
            text("SELECT status, analysis_context FROM diagnoses WHERE id = :id"), {"id": diagnosis_id}
        ).one()
        job = session.execute(
            text("SELECT status FROM diagnosis_jobs WHERE diagnosis_id = :id ORDER BY queued_at DESC LIMIT 1"),
            {"id": diagnosis_id},
        ).scalar()
    return status, context, job


def markers_found_in_database(engine):
    """(table, marker) for every marker found in any stored row of any table."""
    hits = []
    with engine.connect() as connection:
        tables = [t for (t,) in connection.execute(text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'"))]
        for table in tables:
            for (stored,) in connection.execute(text(f'SELECT t::text FROM "{table}" t')):
                hits += [(table, marker) for marker in MARKERS if marker in stored]
    return hits


def wait_for(condition, seconds=20.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.1)
    return False


# ---------------------------------------------------------------------------------------------------------


def test_a_diagnosis_reads_the_code_it_needs_runs_and_leaves_no_raw_code_behind(stack, caplog):
    fake, engine, factory = stack
    llm = RecordingLlm(SPEC_REPLY, recommendations_reply())
    client = TestClient(build_app(llm))
    caplog.set_level(logging.DEBUG)

    diagnosis_id = create_and_draft(client)
    drafted = client.get(f"{URL}/{diagnosis_id}", headers=HEADERS).json()
    assert drafted["draft_spec_payload"] is not None and drafted["warnings"] == []

    confirmed = confirm(client, diagnosis_id)

    # 1. The answer: warnings, never the code.
    assert confirmed.status_code == 200 and confirmed.json()["status"] == "SPEC_LOCKED"
    assert confirmed.json()["warnings"] == ["Possible secrets were removed from 1 file before analysis."]
    assert not any(marker in confirmed.text for marker in MARKERS)

    # 2. Only the needed files were asked for, with the identity and the shared secret.
    assert sorted(fake.paths_read) == ["src/checkout.py", "src/settings.py"]  # not README.md, not src/.env
    # Repositories and files come only from the Repository Integration Service, never from Project Service.
    assert all("/internal/" not in url for url, _, _ in fake.project_service_requests)
    assert fake.internal_requests[0][0] == f"{REPOSITORY_BASE}/internal/v1/projects/{PROJECT}/repositories"
    assert fake.internal_requests and all(
        h.get("X-Internal-Secret") == SECRET and h.get("X-User-Id") == OWNER for _, h, _ in fake.internal_requests
    )

    # 3. The model got the code (with the secret removed) and nothing from outside the source folder.
    prompt = llm.analysis_prompt
    assert "CODE-MARKER-checkout" in prompt and "TIMEOUT = 30" in prompt
    assert "[redacted]" in prompt and "hunter22x" not in prompt
    assert "CODE-MARKER-outside" not in prompt and "CODE-MARKER-dotenv" not in prompt

    # 4. The run completed and the stored code is gone; the paths and warnings are kept.
    status, context, job = row(factory, diagnosis_id)
    assert (status, job) == ("COMPLETED", "COMPLETED")
    assert context["files"] == []
    assert context["filesRead"] == [{"repositoryId": REPO, "paths": ["src/checkout.py", "src/settings.py"]}]
    assert context["warnings"] == ["Possible secrets were removed from 1 file before analysis."]
    assert context["project"]["components"][0]["name"] == "orders-db"
    assert markers_found_in_database(engine) == []
    assert not any(marker in caplog.text for marker in MARKERS)

    # 5. Reading it back: warnings yes, code no, and the result exists.
    again = client.get(f"{URL}/{diagnosis_id}", headers=HEADERS)
    assert again.json()["warnings"] == ["Possible secrets were removed from 1 file before analysis."]
    assert not any(marker in again.text for marker in MARKERS)
    assert client.get(f"{URL}/{diagnosis_id}/result", headers=HEADERS).status_code == 200


def test_a_repository_that_needs_reconnecting_is_a_warning_and_the_diagnosis_still_completes(stack):
    fake, engine, factory = stack
    fake.internal_status = 409
    llm = RecordingLlm(SPEC_REPLY, recommendations_reply())
    client = TestClient(build_app(llm))
    diagnosis_id = create_and_draft(client)

    confirmed = confirm(client, diagnosis_id)

    assert confirmed.status_code == 200
    assert 'Files from "shop"' in confirmed.json()["warnings"][0] and "Reconnect the repository" in confirmed.json()["warnings"][0]
    status, context, job = row(factory, diagnosis_id)
    assert (status, job) == ("COMPLETED", "COMPLETED")
    assert context["files"] == [] and context["filesRead"] == []
    assert "<source_file>" not in llm.analysis_prompt


@pytest.mark.parametrize("secret", ["a-wrong-secret", None])
def test_a_missing_or_wrong_shared_secret_is_a_warning_not_a_failure(stack, monkeypatch, secret):
    fake, engine, factory = stack
    if secret is None:
        monkeypatch.delenv("INTERNAL_API_SECRET")
    else:
        monkeypatch.setenv("INTERNAL_API_SECRET", secret)
    client = TestClient(build_app(RecordingLlm(SPEC_REPLY, recommendations_reply())))
    diagnosis_id = create_and_draft(client)

    confirmed = confirm(client, diagnosis_id)

    assert confirmed.status_code == 200
    assert confirmed.json()["warnings"] == [
        "Reading repository files is not set up on this server, so the analysis uses project details only."
    ]
    assert row(factory, diagnosis_id)[0] == "COMPLETED"
    if secret is None:
        assert fake.internal_requests == []  # no secret, no request


def test_a_run_interrupted_before_it_starts_keeps_the_code_only_until_the_sweep(stack, monkeypatch):
    fake, engine, factory = stack
    llm = RecordingLlm(SPEC_REPLY)
    client = TestClient(build_app(llm))
    diagnosis_id = create_and_draft(client)

    async def process_dies_here(runner, job_id, diagnosis_id, session_factory):
        return None

    monkeypatch.setattr("app.api.routes.run_and_clean", process_dies_here)
    assert confirm(client, diagnosis_id).status_code == 200

    status, context, job = row(factory, diagnosis_id)
    assert (status, job) == ("SPEC_LOCKED", "QUEUED") and context["files"]  # stuck, code still stored

    purge_stale_raw_code(factory)  # right now it is a recent run: left alone
    assert row(factory, diagnosis_id)[1]["files"]

    purge_stale_raw_code(factory, now=datetime.now(timezone.utc) + timedelta(hours=2))  # long after
    status, context, job = row(factory, diagnosis_id)
    assert (status, job) == ("SPEC_LOCKED", "QUEUED")  # the run itself is untouched
    assert context["files"] == [] and context["filesRead"] and context["warnings"] and context["project"]
    assert markers_found_in_database(engine) == []


def test_after_a_restart_the_interrupted_run_still_gets_its_code_and_then_the_code_is_removed(stack, monkeypatch):
    fake, engine, factory = stack
    client = TestClient(build_app(RecordingLlm(SPEC_REPLY)))
    diagnosis_id = create_and_draft(client)

    async def process_dies_here(runner, job_id, diagnosis_id, session_factory):
        return None

    monkeypatch.setattr("app.api.routes.run_and_clean", process_dies_here)
    confirm(client, diagnosis_id)
    assert row(factory, diagnosis_id)[1]["files"] and row(factory, diagnosis_id)[2] == "QUEUED"

    # The service starts again: it resumes the queued job (which still needs its code), then sweeps.
    llm_after_restart = RecordingLlm(recommendations_reply())
    with TestClient(build_app(llm_after_restart)):
        assert wait_for(lambda: row(factory, diagnosis_id)[0] == "COMPLETED"), row(factory, diagnosis_id)
        assert wait_for(lambda: row(factory, diagnosis_id)[1]["files"] == [])

    assert "CODE-MARKER-checkout" in llm_after_restart.analysis_prompt  # the resumed run had its code
    status, context, job = row(factory, diagnosis_id)
    assert (status, job) == ("COMPLETED", "COMPLETED")
    assert context["filesRead"] == [{"repositoryId": REPO, "paths": ["src/checkout.py", "src/settings.py"]}]
    assert markers_found_in_database(engine) == []
