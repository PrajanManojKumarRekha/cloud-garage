# Diagnosis Service

Python 3.13 and FastAPI service skeleton. Verified with Python 3.13.1.

## Local setup

From the repository root:

```sh
cd backend/diagnosis-service
python3.13 --version
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Use Python 3.13.1 or a later 3.13 patch release. Python 3.14 is not supported yet.
`.python-version` records 3.13.1 as the development version for compatible tools;
it does not install or select Python by itself. The project's `requires-python`
setting permits `>=3.13.1,<3.14`. Only 3.13.1 has been verified so far.

The virtual environment (`.venv`) keeps this service's installed libraries separate
from other projects. The `-e` option installs the project in editable mode, so
changes to application files are available without reinstalling the project.
Dependencies are declared in `pyproject.toml`; their version ranges are not a
complete dependency lock.

## Run locally

With the virtual environment active, from this service directory:

```sh
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/docs> for FastAPI's generated API documentation.
Port 8000 is a local development example, not a deployment contract.
Stop the server with Ctrl+C. Run `deactivate` to leave the virtual environment.

## Run in Docker

From the repository root:

```sh
docker build -t garage/diagnosis-service:dev backend/diagnosis-service
docker run --rm -d --name garage-diagnosis-check -p 127.0.0.1:8082:8080 -e DIAGNOSIS_ENVIRONMENT=dev-local garage/diagnosis-service:dev
curl --fail http://127.0.0.1:8082/health
docker inspect --format '{{.State.Health.Status}}' garage-diagnosis-check
docker exec garage-diagnosis-check id
docker stop garage-diagnosis-check
```

The container listens on port 8080; this example maps host port 8082 to avoid
the gateway's host port 8080. The runtime user has UID/GID 10001, without root
privileges. Application files are owned by root and readable by the runtime user.
The image installs runtime dependencies only and excludes local environments,
tests, caches, and Git files from its build context.

Pass `DIAGNOSIS_ENVIRONMENT=prod` instead to disable API documentation. Both
environments retain `/health` as liveness only. The Docker health check requests
that endpoint using Python's standard library; it needs no curl installation.
Health status can initially be `starting`; allow time for the scheduled check.
Azure probes must be configured separately to use port 8080 and `/health`.

## Run behind the gateway with Compose

From the repository root, supply the gateway's existing `JWT_ISSUER_URI` and
`JWT_AUDIENCE` environment variables, then run:

```sh
docker compose -f infrastructure/docker/compose.yml config --quiet
docker compose -f infrastructure/docker/compose.yml up --build -d
docker compose -f infrastructure/docker/compose.yml ps
```

Compose starts Diagnosis Service in `dev-local` mode, matching the other services. The gateway waits for its
inherited Dockerfile health check to pass. Diagnosis has no published host port;
other containers reach it at `http://diagnosis-service:8080`.

With a valid access token for the configured issuer and audience in
`ACCESS_TOKEN`, check through the gateway:

```sh
curl --fail --header "Authorization: Bearer ${ACCESS_TOKEN}" http://localhost:8080/api/v1/diagnoses/health
```

The gateway maps this GET request to Diagnosis `/health`, returning
`{"status":"UP"}`. All `/api/**` requests require authentication under existing
gateway security rules. Direct Docker/Azure probes use `/health` without a token.
The health route takes priority over the general diagnosis route. Other
`/api/v1/diagnoses` requests retain their original path; diagnosis endpoints are
not implemented yet and return 404 after successful gateway authentication.

The gateway reads `DIAGNOSIS_SERVICE_URI`, defaulting to
`http://diagnosis-service:8080`. Compose accepts an override through the same
environment variable. For Azure Container Apps, the deployment owner can set
the gateway variable to `http://diagnosis-service` once a Container App with that
name and internal HTTP ingress targeting port 8080 is configured in the same
environment. Azure resources are outside this change. The Diagnosis environment
setting accepts `dev-local` or `prod`; `dev` remains a compatibility alias for
local development. `dev-cloud` is not currently a supported Diagnosis setting.

Stop the local stack with `docker compose -f infrastructure/docker/compose.yml down`.
Do not add `--volumes` unless you intend to delete local database data.

### Verified integration

Local SCRUM-104 verification on 2026-10-22 confirmed:

- Diagnosis starts under Compose and its Docker health check reports healthy.
- An authenticated GET to `http://localhost:8080/api/v1/diagnoses/health`
  returns HTTP 200 with `{"status":"UP"}` through the gateway.
- The same request without a token returns HTTP 401.
- A live Project Service list request through the gateway returns HTTP 200.
- Gateway `clean verify` passes all 17 tests, formatting and Checkstyle.

The browser's Project list initially displayed a timeout although its gateway
request completed with HTTP 200; this verification does not establish that the
frontend timeout is resolved. Azure deployment and a production-mode container
run were not verified.

## Health endpoint

With the server running locally:

```sh
curl --fail --include http://127.0.0.1:8000/health
```

`GET /health` returns HTTP 200 with JSON `{"status":"UP"}` in both dev-local and prod,
even when API documentation is disabled. Its handler is async and returns
immediately, without network calls or credentials.

This is a liveness check: it confirms that the app can answer a request. It does
not check database, LLM, queue, or diagnosis-pipeline readiness. If the service
cannot start, there is no running endpoint to return a health response.

## Environment configuration

Settings are read from environment variables when the app is created. No `.env`
file is loaded automatically. With no settings supplied, the app uses dev-local defaults.

| Variable | Default | Allowed values |
|---|---|---|
| `DIAGNOSIS_ENVIRONMENT` | `dev-local` | `dev-local`, `prod`, or legacy `dev` (lowercase) |
| `DIAGNOSIS_APP_NAME` | `Garage Diagnosis Service` | Nonblank text; surrounding whitespace is removed |
| `DIAGNOSIS_LLM_PROVIDER` | `mock` | `mock` or `openai`; `openai` is reserved and stops startup until implemented |
| `DIAGNOSIS_LLM_MOCK_RESPONSE` | `simulated response` | Text returned by the mock, including empty text; surrounding whitespace is removed |

In `dev-local` (or legacy `dev`), FastAPI exposes `/docs`, `/redoc`, and `/openapi.json`. In `prod`, those
three routes are disabled. This setting does not add authentication or change
diagnosis behavior. Invalid settings cause a validation error and prevent startup.
Unrecognized environment variable names do not override these settings.

Examples from the service directory, with the virtual environment active:

```sh
DIAGNOSIS_ENVIRONMENT=dev-local python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
DIAGNOSIS_ENVIRONMENT=prod DIAGNOSIS_APP_NAME="Garage Diagnosis" python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Run one command at a time; stop the server before starting another on the same port.
Settings are fixed for each app instance; restart to apply environment changes.
The same startup command `app.main:app` works in both environments. Tests can also
call `create_app(settings)` with a supplied `Settings` object.

## LLM interface

App creation automatically selects the client using `Settings` in `app/config.py`.
`DIAGNOSIS_LLM_PROVIDER=mock` creates a `MockLlmClient` and stores it on
`application.state.llm_client`. When the variable is absent, `mock` is the default
in both dev-local and prod. Future diagnosis code should use this selected client.
Changing the selection requires restarting the app, not editing callers.

Example, with the virtual environment active:

```sh
DIAGNOSIS_LLM_PROVIDER=mock DIAGNOSIS_LLM_MOCK_RESPONSE='{"recommendations": []}' python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

`openai` is reserved for later provider work and raises `NotImplementedError`
during app creation. It never silently selects the mock. Other provider names are
rejected during settings validation. No provider SDK, key, or network call is
needed for the mock. The factory currently supports only the mock implementation.

The engine uses `LlmClient` from `app.llm.client`. Implementations must provide
`async def complete(self, prompt: str) -> str`. Callers await the result:

```python
from app.llm.client import LlmClient
from app.llm.mock import MockLlmClient


async def request_text(client: LlmClient, prompt: str) -> str:
    return await client.complete(prompt)


# Inside an async function:
# client = MockLlmClient(response="simulated response")
# text = await request_text(client, "Suggest improvements")
```

`MockLlmClient` requires response text and returns it unchanged on every call,
regardless of the prompt. It makes no network calls, validates no response schema,
and performs no retries. Callers supply response text appropriate to their use case.
A test needing successive different responses can provide its own test client.

## Tests

With the virtual environment active, from this service directory:

```sh
python -m pip install -e '.[test]'
python -m pytest
```

The optional `test` dependencies install pytest, pytest-asyncio, and HTTPX. Async tests use
`@pytest.mark.asyncio`; pytest-asyncio runs them in an event loop so they can await
the client. HTTPX sends health-test requests directly to the app without a network
server. These requests do not run startup/shutdown hooks; separate live checks
verify server startup and shutdown. Tests run sequentially, and the mock needs no
credentials or network.

## Current scope

The service provides environment-based configuration, async `GET /health`, the
async LLM interface, a mock, and configuration/health/interface/mock tests.
Configuration-driven mock selection is implemented. Tests demonstrate that the
same caller accepts a different test implementation, not a real provider.
The literal "real for mock" acceptance interpretation still needs team agreement;
real LLM providers remain outside SCRUM-89.
There are no diagnosis endpoints yet; requesting `/` returns 404.
Docker and gateway integration belong to SCRUM-104.
