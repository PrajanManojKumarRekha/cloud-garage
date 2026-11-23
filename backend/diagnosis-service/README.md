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
docker build -f backend/diagnosis-service/Dockerfile -t garage/diagnosis-service:dev .
docker run --rm -d --name garage-diagnosis-check -p 127.0.0.1:8082:8080 -e DIAGNOSIS_ENVIRONMENT=dev-local garage/diagnosis-service:dev
curl --fail http://127.0.0.1:8082/health
docker inspect --format '{{.State.Health.Status}}' garage-diagnosis-check
docker exec garage-diagnosis-check id
docker stop garage-diagnosis-check
```

**The build command changed.** It used to be `docker build -t garage/diagnosis-service:dev backend/diagnosis-service`
(context: the service folder). That command no longer works, because the image now needs the repository-root
`contracts/` folder; use the command above, run from the repository root. `docker compose` already does this.

The container listens on port 8080; this example maps host port 8082 to avoid
the gateway's host port 8080. The runtime user has UID/GID 10001, without root
privileges. Application files are owned by root and readable by the runtime user.
The image installs runtime dependencies only and excludes local environments,
tests, caches, and Git files from its build context. **The build context is the
repository root** (note the final `.`), because the image includes the shared
`contracts/` folder (schemas the service validates against; `DIAGNOSIS_CONTRACTS_DIR`
points at it) and the database migrations (`alembic.ini`, `migrations/`). Its ignore
rules are in `backend/diagnosis-service/Dockerfile.dockerignore`. Any deployment
pipeline that builds this image must use the same context. Diagnoses also need
`DIAGNOSIS_DATABASE_URL` (PostgreSQL) and `PROJECT_SERVICE_URI`, and repository code needs
`REPOSITORY_SERVICE_URI` and `INTERNAL_API_SECRET`; the example above sets none of them, so it only
shows `/health`.

Pass `DIAGNOSIS_ENVIRONMENT=prod` instead to disable API documentation. Both
environments retain `/health` as liveness only. The Docker health check requests
that endpoint using Python's standard library; it needs no curl installation.
Health status can initially be `starting`; allow time for the scheduled check.
Azure probes must be configured separately to use port 8080 and `/health`.

## Credential setup for local development

To test the Diagnosis Service with real LLM providers (Gemini and OpenAI), you need API keys.

1. **Obtain API keys:**
   - Google Gemini: Sign up at https://aistudio.google.com/ and create an API key.
   - OpenAI: Sign up at https://platform.openai.com/ and create an API key.

2. **Create `.env` file** in the repository root (it is gitignored):
   ```
   DIAGNOSIS_GEMINI_API_KEY=your-gemini-key-here
   DIAGNOSIS_OPENAI_API_KEY=your-openai-key-here
   ```

3. **Load the environment** before running:
   ```sh
   export $(cat .env | xargs)
   ```

4. **Run with fallback mode** to use real providers:
   ```sh
   DIAGNOSIS_LLM_PROVIDER=fallback docker compose -f infrastructure/docker/compose.yml up --build -d
   ```

**Security note**: API keys are never logged, committed, or baked into Docker images. They are read from environment variables at startup. The `.env` file is gitignored.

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

This Compose stack is local-only: Diagnosis uses a dedicated PostgreSQL 17 database named
`garage_diagnosis` with a `diagnosis-postgres-data` volume, separate from the shared Supabase
database used in cloud development. Three services start in order: `diagnosis-postgres` (development
credentials only, like `project-postgres`), then
`diagnosis-migrate` (runs once, `python -m alembic upgrade head`, then exits), then `diagnosis-service`
(`DIAGNOSIS_DATABASE_URL`, `PROJECT_SERVICE_URI` pointing at `http://project-service:8080` and
`REPOSITORY_SERVICE_URI` pointing at `http://repository-integration-service:8080`). The database is
not published to the host. `docker compose down` stops the stack while preserving the database volume.
Do not add `-v` when existing local data must be retained: `docker compose down -v` deletes the
volume and every stored diagnosis. Both model API keys are still required; the service refuses to
start without them.

With a valid access token for the configured issuer and audience in
`ACCESS_TOKEN`, check through the gateway:

```sh
curl --fail --header "Authorization: Bearer ${ACCESS_TOKEN}" http://localhost:8080/api/v1/diagnoses/health
```

The gateway maps this GET request to Diagnosis `/health`, returning
`{"status":"UP"}`. All `/api/**` requests require authentication under existing
gateway security rules. Direct Docker/Azure probes use `/health` without a token.
The health route takes priority over the general diagnosis route. Requests under
`/api/v1/projects/{projectId}/diagnoses` are routed to Diagnosis as well (see the endpoint sections below); that
routing is covered by the gateway's route tests and has not been tried through a running gateway with a real token.

The gateway reads `DIAGNOSIS_SERVICE_URI`, defaulting to
`http://diagnosis-service:8080`. Compose accepts an override through the same
environment variable. The cloud-dev Terraform root configures the gateway to use
`http://diagnosis-service` and provisions the Container App with internal HTTP ingress
targeting port 8080. Diagnosis uses `DIAGNOSIS_ENVIRONMENT=dev` in cloud-dev; this
setting is supported and enables the development API documentation. The accepted
environment values are `dev-local`, `dev`, and `prod`.

Stop the local stack without deleting its database volume with
`docker compose -f infrastructure/docker/compose.yml down`. Do not add `-v` if you need to preserve
existing diagnoses.

## Diagnosis database schema

Cloud development shares a Supabase PostgreSQL database among services, with each service isolated
in its own schema (`user_service`, `project_service`, and `diagnosis_service`). Diagnosis uses only
the `diagnosis_service` schema; it does not rely on or fall back to `public`. The application never
creates this schema. Before the first cloud migration, a database administrator must create it and
grant the configured service role `USAGE` on the schema and the required table privileges. The role
running migrations also needs `CREATE` on the schema (or schema ownership) and the privileges
needed to alter its objects. If application and migration credentials are the same, that role needs
both sets of privileges.

SQLAlchemy sets `search_path` to `diagnosis_service` locally for every database transaction and
checks that the schema exists and is accessible. `SET LOCAL` is transaction-scoped, so pooled
connections do not retain a schema setting after commit or rollback. The same setup applies to HTTP
requests, in-process diagnosis jobs, startup recovery, and raw-code cleanup because they all use the
service's shared SQLAlchemy engine/session factory. Alembic uses that schema for unqualified
migration operations and explicitly stores `alembic_version` there.

For cloud development, have the approved database administrator provision the schema and grants
before running migrations. Do not run these example statements against production without the
normal approval process; substitute the actual role names:

```sql
CREATE SCHEMA diagnosis_service AUTHORIZATION diagnosis_migrator;
GRANT USAGE ON SCHEMA diagnosis_service TO diagnosis_app;
GRANT CREATE ON SCHEMA diagnosis_service TO diagnosis_migrator;
```

Grant the application role the required DML privileges on the tables after migration, and arrange
default privileges for newly created tables if the migrator and application roles differ. Keep
`DIAGNOSIS_DATABASE_URL` in the approved secret store and use the existing
`postgresql+psycopg` URL format. Migrations remain an explicit operation, from
`backend/diagnosis-service`:

```sh
python -m alembic upgrade head
```

Azure deployment does not run Alembic automatically. Provision the cloud schema and permissions,
then apply the existing migration history explicitly before sending requests that need persistent
storage. No new migration or recreated model definitions are needed for schema isolation.

Migration `0012` adds `diagnosis_sources` (which commit of the user's repository a sandbox benchmark measured). Apply
it before the first sandbox benchmark in Azure. Nothing else reads that table, so a diagnosis that is not measured
in a sandbox, including every one while `DIAGNOSIS_SANDBOX_BACKEND` is `none`, works whether or not it has been
applied yet.

Verify placement with a database client using an appropriately authorized account:

```sql
SELECT schemaname, tablename
FROM pg_tables
WHERE schemaname = 'diagnosis_service'
ORDER BY tablename;

SELECT schemaname, tablename
FROM pg_tables
WHERE tablename = 'alembic_version';
```

The second query should report `diagnosis_service` for `alembic_version`. The service sets the
search path inside each transaction rather than relying on startup connection options, which avoids
session-state leakage and supports transaction-pooling semantics. Supabase pooler behavior can
depend on the selected endpoint and pooler configuration; verify the deployed URL with a
non-production database before rollout. The schema must already exist and be accessible or
application and migration transactions fail with an actionable error.

Docker Compose is different: it uses a dedicated local `garage_diagnosis` PostgreSQL database, not
the shared Supabase database. Its PostgreSQL initialization SQL creates `diagnosis_service` in that
local database before the explicit `diagnosis-migrate` container runs. The init SQL is applied only
when PostgreSQL initializes a new data volume. For an existing volume, the init script is not
replayed: preserve the volume and check where existing diagnosis tables and records reside. If
legacy tables are in `public`, do not just create a new schema and migrate; Alembic does not move
those tables or records, and the service would use a separate dataset. Plan any data migration
separately. If the existing database has no legacy diagnosis data and needs the schema, provision it
in the local `garage_diagnosis` database:

```sql
CREATE SCHEMA IF NOT EXISTS diagnosis_service AUTHORIZATION garage;
```

Then start the migration service normally. With an existing `diagnosis_service.alembic_version`,
Alembic applies only pending revisions and preserves existing records; for a newly created schema,
it creates the tables but does not copy data from elsewhere. Running `docker compose down` does not
remove the volume; do not use `docker compose down -v` as a way to replay initialization.

## API Foundation

All API endpoints follow RFC 9457 Problem Details for error responses and require the gateway-supplied `X-User-Id` header.

### Identity & Ownership

The gateway (ResolveUserIdentity filter) validates the JWT and maps Auth0's `sub` claim to a Garage UUID, then forwards all requests with the `X-User-Id` header.

**Request flow:**
1. Client sends JWT in Authorization header
2. Gateway validates JWT with Auth0 public keys
3. Gateway resolves Auth0 sub → Garage UUID
4. Gateway adds `X-User-Id: {uuid}` header
5. Gateway calls Project Service internally to verify ownership
6. Request forwarded to Diagnosis Service with trusted header

**Diagnosis Service perspective:**
- Read `X-User-Id` header (required; 401 if missing)
- Validate it's a UUID (401 if invalid format)
- Call Project Service with that header to verify project ownership
- All diagnosis operations filter by owner UUID

### Error Responses

All errors follow RFC 9457 Problem Details format with content-type `application/problem+json`.

**Example 401 (missing identity):**
```json
{
  "type": "https://garage-api.example.com/errors/missing-identity",
  "title": "Missing Identity",
  "status": 401,
  "detail": "Missing X-User-Id header"
}
```

**Example 404 (project not found or not owned):**
```json
{
  "type": "https://garage-api.example.com/errors/not-found",
  "title": "Not Found",
  "status": 404,
  "detail": "Project not found"
}
```

**Example 503 (Project Service unavailable):**
```json
{
  "type": "https://garage-api.example.com/errors/service-unavailable",
  "title": "Service Unavailable",
  "status": 503,
  "detail": "A required service is temporarily unavailable"
}
```

**Example 422 (request or field validation):** an `errors` list, each entry a `{"path", "message"}`
naming the field that failed. Covers both request-body/query validation and structured validation
errors raised by a route (e.g. a bad `request_payload.sandbox`).
```json
{
  "type": "https://garage-api.example.com/errors/unprocessable-content",
  "title": "Unprocessable Content",
  "status": 422,
  "detail": "The request is invalid.",
  "errors": [{"path": "query.page", "message": "Input should be greater than or equal to 0"}]
}
```

**Error responses never expose:**
- Stack traces
- Database URLs or connection strings
- Raw provider error messages
- Credentials or tokens

### Project Service Verification

Before processing any diagnosis request, the service calls Project Service to verify the user owns the project:

```
GET /api/v1/projects/{projectId}
Header: X-User-Id: {owner_id}
Timeout: 5 seconds
Retry: once on connection error, then 503
```

Project Service responses:
- **200**: Project exists and user owns it; proceed
- **404**: User doesn't own project or project doesn't exist; return 404 to client
- **503**: Project Service unavailable; return 503 to client

The ownership check happens for every diagnosis operation (create, read, delete, etc.).

### HTTP Client Performance

The service uses async HTTP (`httpx.AsyncClient`) to call Project Service, keeping the event loop responsive during network I/O. Database operations (`SQLAlchemy`) run in worker threads to avoid blocking the event loop with synchronous I/O.

## Diagnosis Endpoints

### GET /api/v1/projects/{projectId}/diagnoses

A page of the project's diagnoses (the history list), newest first. The contract was confirmed with the
history page's author (Himson, 2026-10-29).

```http
GET /api/v1/projects/proj-uuid/diagnoses?page=0&size=20&sort=created_at,desc
X-User-Id: owner-uuid
```

```json
{
  "content": [{
    "id": "uuid", "project_id": "uuid", "goal": "Make checkout faster", "status": "COMPLETED",
    "created_at": "2026-10-28T18:30:00Z", "updated_at": "2026-10-28T18:31:12Z",
    "completed_at": "2026-10-28T18:31:12Z", "job_status": "COMPLETED",
    "top_bottleneck_type": "database", "finding_count": 5
  }],
  "page": 0, "size": 20, "total_elements": 1, "total_pages": 1, "last": true
}
```

- **Every field is always present.** `goal`, `completed_at`, `job_status`, `top_bottleneck_type` and `finding_count` may be `null`.
- `goal` is the first 200 characters of `request_payload.goal` (no ellipsis added), or `null` if there is none.
- `status` is a diagnosis state (`SPEC_DRAFT`, `SPEC_LOCKED`, `RUNNING`, `COMPLETED`, `FAILED`). `job_status` is the
  latest job's state (`QUEUED`, `RUNNING`, `RETRYING`, `COMPLETED`, `FAILED`), or `null` if there is no job.
- `top_bottleneck_type` is the bottleneck type of the rank 1 recommendation and `finding_count` is the number of saved
  recommendations. Both are `null` until the diagnosis has completed. There is no severity: findings have none.
- **Order is deterministic:** `created_at` newest first, ties broken by `id` descending. The latest job is the one with
  the greatest `queued_at`, ties broken by the greatest job `id`. A page never repeats or skips a row.
- **Paging:** `page` starts at 0; `size` is 1 or more and values above 100 are cut to 100 (the response reports the
  size used). A negative `page` or a `size` below 1 is a 422.
- **`sort`** has one supported order: `created_at,desc`, the default. `createdAt,desc` is accepted as an alias because the
  history page already sends it. Any other value is a 422 that names `sort`; it is never silently ignored.
- **Errors:** 401 without `X-User-Id`; 404 if the project is not found or not owned; 503 if Project Service is unavailable;
  422 for a bad `page`, `size` or `sort`.

Only the caller's own diagnoses for that project are listed or counted. Not done: other sort orders, filtering by
status, and a severity field. The query is tested on PostgreSQL; those tests are skipped without
`DIAGNOSIS_TEST_DATABASE_URL`.

### POST /api/v1/projects/{projectId}/diagnoses

Create a diagnosis in `SPEC_DRAFT` and queue the job that drafts its benchmark spec.

**Request body:** `{"request_payload": {"goal": "Make my checkout API faster"}}`.
`goal` is required: a non-empty string of at most 2000 characters (the spec compiler's limit).
Other `request_payload` fields are stored unchanged.

**What happens:** after the ownership check, the diagnosis and its queued job are saved in one
transaction (`InProcessJobRunner.enqueue`). Only after that commit succeeds does the draft job
start in the background (`run_until_settled`). The diagnosis stays `SPEC_DRAFT` while the draft
is written to `draft_spec_payload`.

- **201**: the new diagnosis (`status` `SPEC_DRAFT`, `draft_spec_payload` empty until the job finishes).
- **422**: `request_payload.goal` is missing, blank, not a string, or too long. Nothing is saved.
- **404**: project not found or not owned. **409**: the runner refused the job; nothing is saved.
- **401 / 503**: missing or invalid `X-User-Id` / Project Service unavailable.

**Startup:** when `DIAGNOSIS_DATABASE_URL` is set, the service settles jobs left queued or retrying
by a restart (`resume_jobs`) in the background, without delaying startup. A failure there is logged and
never stops the service. Without a database setting this step is skipped, so a health-only
deployment still starts. A job left `RUNNING` by a stopped process is not recovered (SCRUM-88 limit).

The job runner needs a configured database (`DIAGNOSIS_DATABASE_URL`). The service builds the runner with no
benchmark runner, so a finished diagnosis ends as "not measured" (no benchmark runs) until real sandboxes exist
(SCRUM-103).

### POST /api/v1/projects/{projectId}/diagnoses/{diagnosisId}/confirm-spec

Confirm the drafted spec: save the project context, lock the spec and start the experiment. No request body.

1. The diagnosis must exist, belong to the caller, be `SPEC_DRAFT` and have a finished draft
   (`draft_spec_payload` not null). Otherwise **404** or **409**, before any call to Project Service.
2. The project context comes from Project Service `GET /api/v1/projects/{id}/context`, which also checks
   that the caller owns the project (**404** if not, **503** if Project Service is unavailable).
3. The answer is packaged as `analysis_context` = `{"files": [], "project": <the Project Service answer, unchanged>}`,
   the shape the job reads. A project with no components, or more than 50, or an answer in an unexpected form,
   gets **422** with a message saying what to fix; nothing is locked.
4. The repository code the analysis needs is read through the Repository Integration Service (see *Repository files* below,
   at most 40 files and 20 seconds, so this step can make the call slower). It never fails the confirm: what
   cannot be read becomes a `warnings` entry. `files`, `filesRead` (repository id and paths) and `warnings`
   are added to `analysis_context`.
5. In one transaction the diagnosis row is locked and checked again, `analysis_context` is saved and
   `confirm_spec` locks the spec (`SPEC_LOCKED`) and queues the run job. A refused job (for example an
   active one) is **409** and nothing is saved.
6. Only after the commit succeeds, the experiment starts in the background, and when it ends (or fails)
   the stored file contents are removed.

**200**: the diagnosis with `status` `SPEC_LOCKED`, `job.status` `QUEUED` and `warnings`. Poll the
single-diagnosis `GET` for progress. `analysis_context` is stored for the job to read and is **not** part of
any response.

Confirming twice returns 409. The database connection is released before the Project Service and Repository
Integration Service calls.
Not done: an invalid stored draft (not expected, since the
compiler checks it) would surface as a server error.

### GET /api/v1/projects/{projectId}/diagnoses/{diagnosisId}

Retrieve a single diagnosis by ID.

**Request:**
```http
GET /api/v1/projects/proj-uuid/diagnoses/diag-uuid
X-User-Id: owner-uuid
```

**Response (200 OK):**
```json
{
  "id": "diag-uuid",
  "project_id": "proj-uuid",
  "owner_id": "owner-uuid",
  "status": "SPEC_DRAFT",
  "request_payload": {"prompt": "Make my API faster"},
  "draft_spec_payload": null,
  "completed_at": null,
  "created_at": "2026-10-29T12:34:56+00:00",
  "updated_at": "2026-10-29T12:34:56+00:00",
  "job": {
    "status": "QUEUED",
    "error_code": null,
    "error_message": null,
    "next_retry_at": null
  },
  "warnings": []
}
```

**`warnings`** is a list of plain sentences about repository files that could not be used, saved when the
spec was confirmed (for example a repository that needs reconnecting, a hit file or time limit, or "Only the
project setup files of "app" were read because none of its components has a source folder"). It is `[]`
before confirm-spec and when everything was read. It is returned by the single-diagnosis `GET` and by
`confirm-spec`, not by the list. Show it next to the diagnosis; the diagnosis itself still runs.

**`recommendations`** is the saved list of ranked fixes (rank 1 first, each in the
`contracts/recommendation-list.schema.json` shape: `title`, `bottleneck`, `rationale`, `proposedChange`,
`strategy`, `expectedGain`, `evidence`, ...). It is read only once the diagnosis is `COMPLETED`, and is `[]`
before that or when none were saved. Saved data that fails the schema is a **500**. Returned by the
single-diagnosis `GET`, not by the list.

**`job`** is the diagnosis's latest background job, or `null` if it has none. `job.status` is a job
state (`QUEUED`, `RUNNING`, `RETRYING`, `COMPLETED`, `FAILED`), separate from the diagnosis `status`.
Show the diagnosis `status` as the main state and `job` as secondary progress ("Queued", "Retrying
automatically..."). When a job fails, `error_code` is a short category (for example `llm_unavailable`,
`spec_failed`, `bad_context`) and `error_message` is our own plain sentence, never provider text.
`next_retry_at` is set only while `RETRYING`. The same `job` block is returned by `POST` (status
`QUEUED`). Attempt counts and retry limits are not exposed.

**Status values:**
- `SPEC_DRAFT`: User is reviewing the candidate spec
- `SPEC_LOCKED`: User confirmed the spec; diagnosis is queued or running
- `RUNNING`: Diagnosis execution is in progress
- `COMPLETED`: Diagnosis finished successfully; result is available
- `FAILED`: Diagnosis failed; check error details

**Error responses:**
- **401**: Missing or invalid `X-User-Id` header
- **404**: Diagnosis not found or user doesn't own the project
- **503**: Project Service unavailable

**Ownership verification:**
The endpoint calls Project Service to verify the user owns the project before returning the diagnosis. Both the project and diagnosis must be owned by the request user.

### GET /api/v1/projects/{projectId}/diagnoses/{diagnosisId}/result

Return the saved final result (the existing DiagnosisResult contract, including its
simulated/synthetic-workload labels) of a `COMPLETED` diagnosis.

- **200**: the stored result, re-checked against its contract on every read. When the numbers were measured in a
  sandbox (`source` is `sandbox`) it also has `repositorySnapshot` (`commitSha`, `ref`, `provider`): the commit of
  the user's repository that was downloaded and built, recorded by the sandbox run in `diagnosis_sources`. It is
  not part of the stored result or its hash. `commitSha` is missing if the repository service did not name it, and
  the whole object is missing for a result that was not measured in a sandbox.
- **404**: project or diagnosis not found, or not owned by the caller.
- **409**: the diagnosis exists but is not `COMPLETED`; `detail` names its current status.
- **500**: the diagnosis is `COMPLETED` but its stored result is missing or fails its checks. The message is generic; stored details are not returned.
- **401 / 503**: missing or invalid `X-User-Id` / Project Service unavailable.

The read validates against the schemas in `contracts/`, which the Docker image includes (`DIAGNOSIS_CONTRACTS_DIR`).
Until real sandboxes exist, every completed result is "not measured": `source` `none`, every variant `notMeasured`
with no runs, and decision `notMeasured` (see Diagnosis jobs below).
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

## Repository files (SCRUM-32)

`app/api/repository_file_gatherer.py` collects the source files a diagnosis can read. `confirm-spec` calls
it once, before the diagnosis is locked, and stores the result in `analysis_context`.

`gather_repository_files(context, source, project_id, owner_id, budget)` takes the Project Service
`/context` answer and a *file source* (an object with `list_repositories`, `list_files` and `read_files`;
`RepositoryServiceClient` implements it) and returns `files` (`[{path, content}]`) plus plain-language
`warnings`. It never raises.

- **The linked repositories:** Project Service's context no longer lists them (they moved to the
  Repository Integration Service in SCRUM-115), so the gatherer asks the source with `list_repositories`.
  A context that already has a `repositories` key, as some tests pass, is used as it is. If the listing
  fails, the diagnosis gets one warning and goes on with project details only; the listing counts
  against the same time budget as the file calls.

- **Which repositories:** the ones components point at first, then the rest. Only GitHub and
  Bitbucket are read; any other provider becomes a warning.
- **Which files:** only the files inside a component's `sourcePath`. Runtime handlers and service logic
  are read first (service/controller/repository/filter/job folders, Python routing/runner files and
  frontend effects/reducers/routes), then other implementation files,
  taking turns across component folders so one large component cannot fill the file cap before the others.
  Overlapping paths belong to the most specific folder and are read once. Tests, docs, package initializers,
  configuration, migrations, entry points, static assets and build wrappers remain eligible after
  implementation files; they are not excluded.
  File type/name is a heuristic, not proof that a file contains useful implementation. Within each priority
  and component, paths matching the diagnosis goal come first, then shallower paths. Matching uses
  deterministic words and topic aliases (for example database/query/repository), not another model call.
  It is a relevance hint, not semantic understanding. Provider response ordering cannot change this priority.
  The prompt shares its 60,000 source-content characters across represented component folders, then
  across their files, redistributing unused space. Each file still has an 8,000-character ceiling.
  Large files contribute a contiguous excerpt around matching goal words (or their beginning when
  no match exists), labeled with source line ranges and explicit omission notices. These are sections,
  not guaranteed whole functions. Line ranges refer to redacted input; removing multiline secrets can
  change positions relative to the original repository. Prompt instructions and metadata are additional
  to the content budget.
  Fetching a file does not guarantee full inclusion; the model is told which files are partial or omitted.
  Confirm and single-diagnosis GET responses expose `source_coverage` with fetched count, shown paths
  and line locations, partial paths and omitted paths. Only that metadata survives raw-code cleanup.
  When excerpts or omissions occur, the existing warnings UI also receives a short coverage summary.
  A repository whose components have no real source folder
  (empty, `.` or `/` count as none) gets only its root-level setup files instead (README, `package.json`,
  `pom.xml`, `pyproject.toml`, `requirements*.txt`, Dockerfile and a few more, at most 10) and a warning.
  Junk folders (`node_modules`, `.git`, ...), binary extensions, empty files, files over 100 KB and files
  that look like credentials (`.env`, `*.pem`, `*.key`, `id_rsa`, `*.tfstate`, ...) are never requested.
  Reads go in batches of at most 20 paths.
- **Budgets (`FetchBudget`):** at most 40 files, 60 seconds and 3 repositories per diagnosis, shared
  across all requests. A call that hangs is cut off when the time runs out.
- **The real source:** `RepositoryServiceClient` (`app/api/repository_service.py`) calls the Repository
  Integration Service at `REPOSITORY_SERVICE_URI`: `/internal/v1/projects/{p}/repositories` (the linked
  repositories), `.../repositories/{r}/files` and `.../files/content?path=...`, with the caller's
  `X-User-Id` and the shared `X-Internal-Secret`. That service checks with Project Service that the caller
  owns the project. Calls are not retried (the shared time budget already bounds them) and wait at most
  25 seconds. Their answers become these outcomes:

  | Repository Integration Service answers | Outcome |
  |---|---|
  | 200 | the files (a malformed body counts as *unavailable*) |
  | 401, or 503 titled "Internal access refused" | not configured (secret missing or wrong) |
  | 404 | repository not found |
  | 409 | no working credential: reconnect the repository |
  | 502 | the hosting provider failed |
  | other 4xx, including 400 | could not be read, said neutrally (a 400 can mean a rejected token) |
  | other 5xx, timeout, connection error | unavailable |

- **Secrets:** before analysis, likely secrets are replaced by `[redacted]` (private keys, common token
  formats, passwords inside URLs, and values assigned to names such as `password`, `secret`, `token` or
  `api_key`; references like `${TOKEN}` or `os.environ[...]` are left alone; a private key is removed
  whole however long, or to the end of the file if its end marker is missing) and one warning counts the
  files affected. This is best effort, not a guarantee.
- **Several repositories:** paths are prefixed with the repository id (not its name, which can repeat)
  so they cannot clash.
- **Raw code is not kept:** file contents are stored in `analysis_context.files` only so the job can
  build its prompt. `app/api/raw_code.py` empties them as soon as the run settles, even if it raises.
  A sweep does the same for every COMPLETED or FAILED diagnosis and for any run left unchanged for an
  hour (an interrupted run), once at startup after the resumed jobs have settled and then every 10
  minutes. The project context, the warnings and `filesRead` (which files were read) stay. Emptying
  a row also moves its `updated_at`, because a database trigger does that on any update.
- **Failures:** a repository with no working credential, a missing repository, a provider (GitHub or
  Bitbucket) failure, a refused request, an unavailable service, a missing server setting, a hit
  budget or skipped files each produce one warning, and the diagnosis carries on with what was read.
  Repository names in warnings are cleaned of quotes and angle brackets.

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

### Core settings

| Variable | Default | Allowed values |
|---|---|---|
| `DIAGNOSIS_ENVIRONMENT` | `dev-local` | `dev-local`, `prod`, or legacy `dev` (lowercase) |
| `DIAGNOSIS_APP_NAME` | `Garage Diagnosis Service` | Nonblank text; surrounding whitespace is removed |

In `dev-local` (or legacy `dev`), FastAPI exposes `/docs`, `/redoc`, and `/openapi.json`. In `prod`, those
three routes are disabled. This setting does not add authentication or change
diagnosis behavior. Invalid settings cause a validation error and prevent startup.
Unrecognized environment variable names do not override these settings.

### Project Service and Repository Integration Service settings

These are plain names, without the `DIAGNOSIS_` prefix, and are read when a request needs them.

| Variable | Default | Purpose |
|---|---|---|
| `PROJECT_SERVICE_URI` | `http://project-service:8080` | Where Project Service is reached inside the network (the project and its context) |
| `REPOSITORY_SERVICE_URI` | `http://repository-integration-service:8080` | Where the Repository Integration Service is reached inside the network (linked repositories, their files and archives). In Azure Container Apps use the app name without a port, as Terraform does. |
| `INTERNAL_API_SECRET` | unset | Shared secret sent as `X-Internal-Secret` on the Repository Integration Service's `/internal` calls. Set the **same** value on the Repository Integration Service and on Project Service (which it calls to check ownership). Generate one with `openssl rand -hex 32`; never commit it. Unset means repository files are not read and the diagnosis gets a warning. |

### LLM provider settings (required)

The service uses real LLM providers with fallback: Gemini (primary) → OpenAI (secondary). Both API keys are required; the service will not start without them.

| Variable | Default | Description |
|---|---|---|
| `DIAGNOSIS_GEMINI_API_KEY` | (required) | Google Gemini API key; service fails to start if missing or empty |
| `DIAGNOSIS_OPENAI_API_KEY` | (required) | OpenAI API key; service fails to start if missing or empty |
| `DIAGNOSIS_GEMINI_MODEL` | `gemini-3.8-flash` | Google Gemini model ID (primary provider) |
| `DIAGNOSIS_OPENAI_MODEL` | `gpt-6.1-sol` | OpenAI model ID (secondary/fallback provider) |
| `DIAGNOSIS_LLM_TIMEOUT_PER_PROVIDER` | `60` | Timeout in seconds per provider attempt, also used by the OpenAI request (min 1) |
| `DIAGNOSIS_LLM_TIMEOUT_OVERALL` | `120` | Overall timeout in seconds for fallback sequence (min 1) |

The provider coordinator and OpenAI HTTP request use the same per-provider budget, so an analysis
response taking over 30 seconds is not cut off by a separate hard-coded request limit. This budget is
independent of repository fetching and the gateway response timeout: generation runs in a background
job after the create/confirm response. Longer budgets increase the time before an outage is reported;
they do not restore provider quota. Cancelling the async wait does not stop an SDK call already running
in a worker thread, so these limits bound the awaited response rather than guarantee remote cancellation.

**Credential handling:**
- **Local development**: Create a `.env` file (gitignored) with `DIAGNOSIS_GEMINI_API_KEY` and `DIAGNOSIS_OPENAI_API_KEY`, then load before running.
- **Azure**: Key Vault secrets are exposed using the same `DIAGNOSIS_GEMINI_API_KEY` and `DIAGNOSIS_OPENAI_API_KEY` environment variable names.
- **Never log or commit credentials**; they are only read at startup and validated for presence/non-emptiness.

### Examples

From the service directory, with the virtual environment active:

```sh
# Local development (dev-local with real providers)
export DIAGNOSIS_GEMINI_API_KEY=your-gemini-key
export DIAGNOSIS_OPENAI_API_KEY=your-openai-key
DIAGNOSIS_ENVIRONMENT=dev-local python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Production (real providers via environment variables)
# In Azure Container Apps, credentials are provided by Key Vault
DIAGNOSIS_ENVIRONMENT=prod DIAGNOSIS_APP_NAME="Garage Diagnosis" python -m uvicorn app.main:app --host 0.0.0.0 --port 8080
```

Run one command at a time; stop the server before starting another on the same port.
Settings are fixed for each app instance; restart to apply environment changes.
The same startup command `app.main:app` works in both environments. Tests can also
call `create_app(settings)` with a supplied `Settings` object.

## LLM interface

The service uses real LLM providers with fallback:
- **Primary**: Google Gemini (`gemini-3.8-flash`)
- **Secondary**: OpenAI (`gpt-6.1-sol`) if Gemini fails on eligible errors (connection, timeout, 429, 500/502/503/504)
- **No mock runtime fallback**: If both providers are unavailable, the service returns a clear service-unavailable error. It never returns a mock diagnosis.
- **Credentials required**: Both `DIAGNOSIS_GEMINI_API_KEY` and `DIAGNOSIS_OPENAI_API_KEY` must be set and non-empty. The service fails to start if they are missing.

App creation loads settings and creates a `FallbackLlmClient` from `app/config.py`, stored on `application.state.llm_client`. Future diagnosis code should use this selected client.
Changing credentials requires restarting the app, not editing callers.

**MockLlmClient for automated tests:** Tests can inject a `MockLlmClient` to verify diagnosis logic without network calls. The mock is never used at runtime; it is supplied only in test code:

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

## Benchmark spec compiler (SCRUM-98)

`compile_spec` turns a user's plain-language goal into a locked benchmark spec. It asks
the model for a spec, checks the reply against `contracts/benchmark-spec.schema.json`
(plus the rules JSON Schema cannot express), sends any problems back to the model, and
retries up to `max_attempts` times (default 3). A valid spec is locked: it is returned with
a `specHash` (SHA-256 of its RFC 8785 form) and a UTC `lockedAt`. Metrics the goal asks for
that cannot be measured are listed under `unscored`, not guessed. The user's goal goes to
the model marked as data, limited to 2000 characters.

```python
from app.spec import compile_spec, verify_lock

result = await compile_spec(goal, application.state.llm_client)
result.locked.to_dict()   # {"spec": ..., "specHash": ..., "lockedAt": ...}, matches the locked-spec schema
result.is_default         # True: the goal was vague or empty; show the default spec for the user to confirm
verify_lock(result.locked)  # raises SpecHashMismatch if the spec was edited after locking
```

`clock` is a parameter (default: the current UTC time) so tests can fix `lockedAt`. When
`is_default` is true, lock the spec again with `lock_spec` once the user confirms; that
re-checks any edits and sets `lockedAt` to the confirmation time. Anything that scores a
benchmark should call `verify_lock` first.

**Errors, for whoever builds the endpoint.** Only a bad reply counts as a failed attempt.
Errors from the model client are not caught and not retried.

| Raised | Meaning | Suggested response |
|---|---|---|
| `GoalTooLong` | The goal is over 2000 characters (raised before any model call) | 422 |
| `SpecCompilationFailed` | No valid spec within the attempt limit; `.problems` lists the field paths and messages | 502, or 422 with the problems |
| `LlmServiceUnavailable` | Both providers are down | 503 |
| `ValueError` from the model client | Bad credentials, bad request, safety refusal or unknown model (not retried) | 500 |

**Status and limits**
- **Tested with fake clients, and tried once by hand on real models.** The automated tests use
  `MockLlmClient` and fake providers behind the real `FallbackLlmClient`, so they need no keys. In one
  manual run against the real Gemini and OpenAI providers, four goals (a clear one, one with an
  unmeasurable ask, a vague one and one that tried to override the instructions) each compiled on the
  first attempt: the unmeasurable ask was listed under `unscored`, the vague goals returned the default
  spec, and the override attempt was not followed. That is one run of four goals, so how often real
  models produce a valid spec, and how well the prompt resists a hostile goal in general, are still unknown.
- **The default spec values are placeholders.** Only the p95 latency primary metric, 3 runs and
  the `testsPass` plus max-error-rate gate were chosen. The error-rate limit, workload, weights
  and seed in `app/spec/defaults.py` still have to be confirmed by the team.
- **Contracts in the image.** The compiler reads the schemas from `contracts/` (or the folder in
  `DIAGNOSIS_CONTRACTS_DIR`). The Docker image now contains that folder and sets the variable. `check_contracts_dir`
  fails clearly when the folder is missing, but it is not called at startup.
- There is no endpoint for this yet.

## Ranked recommendations (SCRUM-99)

`app/recommendations` asks the model for five ranked fixes for a project and checks what it returns.
The check is `validate_recommendation_list(raw, project, measured_metrics=...)`. It returns every problem
(an empty list means valid) as `SpecProblem(path, message)`, the same type the spec compiler uses. It checks
the reply against `contracts/recommendation-list.schema.json`, then the rules that schema cannot express:
each rank from 1 to 5 is used once, every `componentId` is a component of the project, every
`expectedGain.metric` is one the locked spec measures, and a recommendation's `synergiesWith` and
`conflictsWith` neither include its own rank nor overlap. `measured_metrics` has no default, so a caller
cannot forget it.

`build_prompt(project, locked_spec["spec"], list_schema, item_schema)` builds the first prompt and
`build_retry_prompt(first_prompt_text, previous_reply, problems)` the later ones. The prompt tells the model
to rank by the spec's primary metric and weights, to use only the component ids it was given, and to use
only the spec's measured metrics for `expectedGain.metric`. The goal, summary, components and code go in
tagged blocks marked as data, with our own tags removed from their text; file paths and component names are
reduced to one plain line. Only the spec's numbers and fixed names are shown to the model, not its free
text (`name`, `unscored`). `build_prompt` returns a `BuiltPrompt` that also lists the files left out or cut
off for size; the prompt tells the model it has not seen them, and a caller can show the same list to the
user. Goals over 2000 characters raise `GoalTooLong`; a project with no components, or too many, raises
`BadComponents`, because the model must cite a component.

The project itself is shown too, each in its own data block: the project's name and architecture
(`project`), every component with its type, technology, source path and description (`components`), which
component talks to which (`relationships`, up to 100), and the database tables with their columns, indexes and
foreign keys (`database_tables`, up to 40 tables or 20,000 characters, in the order given; tables that do not
fit are named in `context_not_shown`). All of this text is reduced to plain single lines, so it cannot form a
tag. A table with no column, index or foreign-key details says `column details: not provided`, and the model is
told not to assume an index or key is missing; only `indexes: none` means there is none. A relationship or table
pointing at a component that is not in the list shows `unknown component` instead of its id, so the only ids in
the prompt are ones the model may cite.

**Evidence.** Before asking the model, `find_evidence(project)` (`app/recommendations/findings.py`) makes
deterministic findings from the fetched files and table metadata, and lists them in an `evidence` block,
one per line. A finding can summarize code outside the selected excerpt:

| Kind | Found when | Key the model cites |
|---|---|---|
| `unindexedForeignKey` | a foreign key's columns are not the start of any index or of the primary key | `public.orders(customer_id)` |
| `missingPrimaryKey` | a table with column details has no primary-key column | `public.audit` |
| `queryInLoop` | a Python file calls `execute`, `query`, `fetchone`, `filter` and similar inside a loop body or a comprehension (once per item); a call in the loop's header runs once and is not counted | `services/checkout/totals.py:4` |

Every recommendation has a required `evidence` list (at most five keys). The parser checks that each key is one
of these findings and, when the finding belongs to a component, that it is the recommendation's bottleneck
component; a file's component is the one whose source path is the longest whole-folder prefix of the file path.
An empty list is allowed and means the fix rests on the model's judgement alone, so the UI should say so. Tables
without column details give no findings (Project Service does not store them yet), only Python files are read,
files that do not parse are skipped, and at most 50 findings are shown. The checks are simple patterns: they can
miss real problems and flag harmless code, which is why a finding backs a recommendation rather than being one.

**The size limits are placeholders.** `app/recommendations/prompting.py` limits the summary, each file, all
files together, the number of components, relationships and tables, and the size of the tables block, counted
in characters, not tokens. The team has to confirm
the numbers. Files keep their display order, with source-content space shared across components and files.

**Secrets:** the repository retrieval path excludes likely credential files and applies best-effort
redaction before storing code for analysis (see *Repository files*). The standalone recommendation
generator does not scrub arbitrary caller-supplied `ProjectContext.files`; those callers must provide
already-scrubbed content. Prompt instructions against embedded commands are not secret protection.

`generate_recommendations` is the loop. It does for recommendations what `compile_spec` does for specs: ask,
read the reply, check it, send any problems back to the model, and give up after `max_attempts` (default 3).

```python
from app.recommendations import generate_recommendations

result = await generate_recommendations(locked_spec, project, application.state.llm_client)
result.recommendations   # five dicts matching recommendation-list.schema.json, sorted by rank
result.spec_hash         # the locked spec they were ranked against
result.attempts          # how many times the model was asked
result.omitted_paths, result.clipped_paths   # files the model was not shown in full; say so to the user
```

It takes a `LockedSpec` and calls `verify_lock` first, so nothing is ranked against a spec that was edited
after it was locked. The metrics it passes to the validator are always the locked spec's `metrics`. Replies
are read with `extract_json_object(reply, "recommendation list")`, so the retry messages talk about the list,
not a spec. Only a bad reply counts as a failed attempt; errors from the model client are not caught.

**Errors, for whoever builds the endpoint.**

| Raised | Meaning | Suggested response |
|---|---|---|
| `GoalTooLong` | The goal is over 2000 characters (before any model call) | 422 |
| `BadComponents` | The project has no components, or too many (before any model call) | 422 |
| `SpecHashMismatch` | The locked spec was edited after locking (before any model call) | 500 |
| `RecommendationsFailed` | No valid list within the attempt limit; `.problems` has the last reply's field paths and messages | 502, or 422 with the problems |
| `LlmServiceUnavailable` | Both providers are down | 503 |
| `ValueError` from the model client | Bad credentials, bad request, safety refusal or unknown model (not retried) | 500 |
| `ContractsNotFound` | The `contracts/` folder or a schema is missing | 500 |

`GoalTooLong` and `SpecHashMismatch` are exported from `app.spec`, `LlmServiceUnavailable` is in
`app.llm.fallback` and `ContractsNotFound` is in `app.spec.contracts`; the rest come from `app.recommendations`.

**Limits of what is checked**
- **Duplicate fixes are not caught.** Two recommendations can describe the same fix in different words, and
  nothing checks for it. The checks compare each recommendation with the contract, the project and the
  other ranks, never the wording of one against another. Do not treat the five as independent fixes.
- **The order is the model's opinion.** The prompt asks for ranking by the spec's primary metric and weights,
  but nothing checks that the ranks follow the estimated gains.
- **Gains are predictions.** `estimatedImprovementPercent` is the model's guess; nothing checks it against a
  measurement.
- **A reply cut off part way may get a misleading message.** When the cut falls after some inner objects have
  closed, the extractor counts each as a separate object and the model is told "the reply has N JSON
  objects" instead of that the reply was incomplete. It is still retried, and a stray inner object is never
  accepted as a list. The spec compiler shares this behaviour.
- **Tested with fake clients, and tried once by hand on real models.** The automated tests use
  `MockLlmClient`, a scripted client, and two fake providers behind the real `FallbackLlmClient`, so they
  need no keys. In one manual run against the real providers, a small sample project (a checkout function
  that queried the database once per item, and a connection opened on every call) returned a valid list on
  the first attempt, and the two planted problems were ranked first and second. Gemini's free tier
  (5 requests a minute) was hit during the run and the fallback handled it. That is a single run on one
  small project, so how often real models return a valid list, whether their ranking is generally good, and
  how well the prompt resists hostile code are still unknown.
- **Contracts in the image.** The Docker image now contains `contracts/` and sets `DIAGNOSIS_CONTRACTS_DIR`, so the
  loop no longer raises `ContractsNotFound` in the container because of a missing folder.
- There is no endpoint for this yet.

**The project context has no contract of its own.** `ProjectContext` (the goal, a repo summary, the files,
the components, the project, relationships and database tables) is plain Python in
`app/recommendations/context.py`. The job builds it from the stored `analysis_context`, whose `project` part is
Project Service's `/context` response unchanged, and `app/jobs/context.py` checks every field it reads.

## Sandbox variants (SCRUM-100)

`app/variants` splits the five ranked recommendations into the four variants in
`contracts/variant.schema.json`: `baseline` (no recommendations), `sandboxA` (two), `sandboxB` (two) and
`solo` (one). Every rank goes in exactly one variant, and two recommendations that conflict never share one.

**There is no model in this and no network, file or clock access in the planner.** `plan_variants(recommendations)`
is a plain function of the list you give it, so the same list always gives the same plan, in any order. The
output is exactly the four schema-shaped dicts (`id`, `recommendationRanks`) and nothing about where it runs,
so it is the same for the local Docker demo and for Azure.

```python
from app.variants import plan_variants, validate_variant_plan

plan = plan_variants(result.recommendations)          # result from generate_recommendations
plan.variants                                         # baseline, sandboxA, sandboxB, solo, in that order
validate_variant_plan(plan.variants, result.recommendations)   # [] when valid, else SpecProblem(path, message)
```

`validate_variant_plan` checks any plan, not only ours: each variant against the schema, all four ids present
once, every rank in exactly one variant, and no conflicting pair together. `plan_variants` raises
`VariantPlanFailed` (with `.problems`) when it is not given five ranks 1 to 5, or when no split keeps the
conflicting pairs apart; that message lists the conflicting pairs.

**The planning rules are our own choice, and the team has to confirm them.** The contract only says a variant
holds at most two ranks. Which rank goes solo and how the other four are paired is decided by this order:

1. Conflicting ranks never share a variant (a conflict listed by either side counts).
2. Rank 1 is solo. If the other four cannot then be split, the next-lowest rank that allows a split is solo.
3. The two sandboxes use different mixes of `strategy` values.
4. More pairs that list each other in `synergiesWith` (either side counts).
5. The lowest ranks, with the pair holding the lowest rank in `sandboxA`.

Rule 2 stops at the first solo that works, so it ranks above 3 and 4: rank 1 stays solo even when another solo
would give a better mix. "Different mixes" means the sets of strategies in A and B differ. The error wording
is also a choice. Other rules are possible, such as a different solo or the pairing with the highest combined
estimated gain, and nothing here tests which is best, only that the plan is valid and repeatable.

**Not done**
- No endpoint calls this yet, and nothing runs the sandboxes.
- It does not decide that a conflict is real: it trusts `conflictsWith` as the model wrote it, after
  `validate_recommendation_list`. Ranks that name a rank outside the list are ignored here.
- It needs exactly five recommendations.

## Scoring the variants (SCRUM-101)

`app/scoring` takes a locked spec and the `BenchmarkResult` runs of the four variants and returns a
`DiagnosisResult` (`contracts/diagnosis-result.schema.json`): a disposition per variant, medians and variance,
a weighted score, the Pareto set, and the decision (`winner`, `tie` or `noValidVariant`) with a plain-language
explanation. **There is no model, key, network or database in it**, and the same input always gives the same
result.

```python
from app.scoring import ScoringInputInvalid, check_runs, score_variants

result = score_variants(locked, runs)                          # locked: LockedSpec; runs: BenchmarkResult dicts
result = score_variants(locked, runs, failed_before_run={"solo": ["testsPass"]})
check_runs(locked.spec, runs)                                  # [] when valid, else SpecProblem(path, message)
```

`score_variants` raises `SpecHashMismatch` if the spec was changed after it was locked, and
`ScoringInputInvalid` (with `.problems`) listing everything wrong with the runs: a schema error, the same run
twice, a run number above the spec's `runs`, a missing or extra metric, correctness checks that do not match
the spec's gate, or a seed other than `spec seed + run number - 1` (the formula storage enforces). It never
returns a partial result. Runs read with `get_benchmark_runs` can be passed straight in, and the result is
shaped to pass `complete_diagnosis`; nothing here imports storage, and a test checks that.

### HTTP endpoint

`POST /scoring/score` (in `/docs` when `DIAGNOSIS_ENVIRONMENT` is `dev` or `dev-local`) is stateless: the
body is `{"lockedSpec": ..., "runs": [...], "failedBeforeRun": {...}}` (the last is optional) and the response
is the `DiagnosisResult`. `422` lists every input problem as `{"path", "message"}`, `409` means the spec was
changed after locking, and `503` means the service cannot find the `contracts/` folder (set
`DIAGNOSIS_CONTRACTS_DIR`; the Docker image sets it).

Sample inputs live in `tests/fixtures/scoring/`: a locked spec and three sets of **simulated** runs for a toy
checkout service (`runs-winner.json`, `runs-tie.json`, `runs-broken.json`). With the service running locally:

```sh
python -c "import json; d='tests/fixtures/scoring/'; print(json.dumps({'lockedSpec': json.load(open(d+'locked-spec.json')), 'runs': json.load(open(d+'runs-winner.json'))}))" \
  | curl -s -X POST http://localhost:8000/scoring/score -H 'Content-Type: application/json' -d @-
```

**The scoring rules are our own choice where the contract is silent, and the team has to confirm them.**

1. A variant fails the gate if any ok run failed any check.
2. Disposition order: `notBenchmarked`, `insufficientRuns` (fewer than 3 ok runs), `failedCorrectness`,
   `violatedConstraint`, `scored`.
3. Median, and sample variance (n - 1), across the ok runs only.
4. Lower is better for latency and `errorRate`; higher is better for `throughput`.
5. Score: each weighted metric's median is scaled across the scored variants (best 1, worst 0, all equal 1)
   and combined with the weights divided by their sum.
6. Pareto set: a scored variant is in it unless another is at least as good on every spec metric and strictly
   better on one.
7. **The decision uses the primary metric only.** A variant's noise is the standard deviation of that metric
   across its ok runs. Variants within the larger of the two noises of the best (difference <= noise) tie with
   it; otherwise the best wins. The weighted score never changes the decision.
8. The baseline is an ordinary variant; if it wins, the explanation says no change beat it.
9. Every ok run must carry every metric in the spec (storage accepts a subset; this is stricter).
10. All runs share one `source`; with no runs it is `simulated`.

**Not done**
- Real sandboxes do not exist yet (SCRUM-103). The diagnosis job passes no benchmark runner, so it never calls
  the scoring and ends "not measured"; only tests and this endpoint score simulated runs.
- Nothing records a pre-run gate failure; `failedBeforeRun` is passed in by the caller.
- The endpoint returns the result without storing it; the diagnosis job below stores it with `complete_diagnosis`.
- The endpoint has no authentication of its own; it relies on the gateway like the rest of the service.

## Real benchmarking contracts (SCRUM-103)

Real benchmarking builds the user's service once per variant, with that variant's recommendations applied as code,
and load-tests it. These contracts describe the pieces; the code that uses them follows in later SCRUM-103 commits.

- **`sandbox-target.schema.json`**: how to build, start and load-test the service, given by the user as
  `request_payload.sandbox` on create (the model never invents it). Repository and optional `ref`, build context and
  Dockerfile, port and health path, plain `env` settings (never secrets), optional `testCommand` and `seedCommand`
  (argument lists, run without a shell), up to 3 dependency containers with a pinned tag or digest, and 1 to 20
  weighted requests with the status each must return. Paths can never be absolute or go through `..`.
  `POST .../diagnoses` refuses a bad one with **422**, one `request_payload.sandbox.<path>: <problem>` per problem,
  before anything is saved. Without `sandbox` a diagnosis still ends "not measured".
- **`recommendation-patch.schema.json`**: one recommendation's code change as up to 10 exact edits, either replace
  (`search` text copied from a file, swapped for `replace`) or create (a new file's content). Exact text instead of
  a unified diff, because models get diff line numbers and context wrong far more often than they quote text.
- **`benchmark-result.schema.json`** and **`diagnosis-result.schema.json`**: `source` can now be `sandbox`
  (measured). A `notBenchmarked` variant gives exactly one reason: `failedChecks` (failed the gate before running,
  as before) or `notBenchmarkedReason`: `patchDidNotApply`, `buildFailed` or `sandboxFailed`.

### Turning recommendations into code (`app/patches`)

`generate_patches(project, recommendations, llm)` asks the model once per recommendation, in rank order, for a
RecommendationPatch, and returns a `PatchSet`: checked patches by rank, and for each rank without one, the problems
with its last reply. A reply that is unreadable, breaks the contract, has the wrong rank or whose edits do not apply
is sent back once with its problems (2 attempts). A rank that still fails only makes the variants holding it
unbenchmarkable (`patchDidNotApply`); the others go on. Model outages (`LlmServiceUnavailable`) are not caught, so
the job retries them like any other step. With no repository files the model is not asked and every rank fails.

- **Files are shown in full or not at all**, because a replace edit quotes the file: at most 20,000 characters per
  file and 60,000 in total, the bottleneck component's files first. A file that is too long, past the budget, has
  a path the contract refuses, or contains one of the prompt's block markers is listed as not shown and cannot be
  edited.
- **`apply_edits(files, edits)`** applies edits in order without touching disk. The search text must appear exactly
  once, replace edits only touch files shown, and create edits only make new files. Every problem is reported and
  no files are returned unless there are none, so a half-applied patch is never used. The workspace step
  (applying a patch to a copy of the repository) reuses it.
- Not done yet: the diagnosis job does not call this until the Docker sandboxes exist (later SCRUM-103 commits).

### Repository snapshot and workspaces (`app/sandbox`)

- **`safe_extract(data, dest)`** unpacks a repository `.tar.gz` (as GitHub and Bitbucket serve it) into a new or
  empty folder and removes a single top folder. Every entry is checked before anything is written: no absolute
  paths, nothing leading outside through `..`, no backslashes, no device or other special files, and links must
  point inside. Limits: 50 MB downloaded, 200 MB unpacked, 20,000 files; the scan stops as soon as one is passed.
  Hard links become plain copies; symbolic links are created last and checked again by their real target, so a
  chain of links cannot lead outside, and nothing is ever written through a link. Any refusal raises
  `UnsafeArchive` and leaves nothing behind.
- **`build_workspaces(snapshot, variants, patches, root)`** makes one copy per variant under a new folder and
  applies the variant's recommendations in ascending rank order, each patch to the result of the one before, with
  the same rules as `apply_edits`. Files are read and written as UTF-8 with their line endings kept; binary files,
  folders and anything reached through a symbolic link are never edited. A variant whose patches do not all apply
  (or that holds a rank with no code change) is `patchDidNotApply` with a detail naming the recommendation and the
  problem, and its copy is removed; the other variants are unaffected and the snapshot never changes.
- Not done yet: downloading the archive needs the Repository Integration Service's archive endpoint (SCRUM-147).

### Benchmark harness (`app/harness`, `harness/Dockerfile`)

The harness runs inside each variant's sandbox, next to the service, and load-tests it with k6:

1. Wait until `TARGET_URL` + `HEALTH_PATH` answers 2xx, polling every second for at most 120 s. If it never does,
   every run is `errored` with "service did not become healthy within 120 s" and nothing is load-tested.
2. One warmup run (10 s by default), not measured.
3. One k6 run per seed. The request order is computed in Python from the seed (`request_schedule`, weighted) and
   written to a file the k6 script walks, so run N of every variant sends exactly the same traffic.
4. Each k6 summary becomes a BenchmarkResult with `source: "sandbox"`: latencyP50/P95/P99 from
   `http_req_duration` p(50)/p(95)/p(99) in ms, throughput from `http_reqs` rate, errorRate from `http_req_failed`
   rate, and only the spec's metrics. Gate checks: `testsPass` passes only with `TESTS_EXIT_CODE` 0 (none given
   fails it), `maxErrorRate` compares the measured error rate, and `responseMatchesContract` passes only when
   every response had the status its request expects. A k6 failure or a run with no completed request is
   `errored` for that run only.
5. All runs are posted together to `RESULTS_URL` with `Authorization: Bearer RESULTS_TOKEN`. No answer or a 5xx is
   retried (3 tries, 1 s then 2 s apart); a 4xx is not. The token is never logged.

Settings come from the environment: `TARGET_URL`, `HEALTH_PATH`, `REQUESTS_JSON`, `DURATION_SECONDS`,
`VIRTUAL_USERS`, `SEEDS` (1 to 5, comma-separated), `VARIANT_ID`, `METRICS_JSON`, `GATE_JSON`, `RESULTS_URL`,
`RESULTS_TOKEN`, and optionally `TESTS_EXIT_CODE`, `WARMUP_SECONDS`, `HEALTH_TIMEOUT_SECONDS`. A bad or missing
setting stops the harness with exit code 2 and a message naming each one (never its value).

The harness uses the standard library only, so its image is k6 plus Python (`grafana/k6:0.54.0`, whose Alpine
Python is 3.12: keep `app/harness` compatible with 3.12). Build it from this folder:

```sh
docker build -f harness/Dockerfile -t garage/sandbox-harness:dev .
```

Verified on 2026-10-30 with Docker: the image builds, rejects missing settings with exit 2, and real k6 with the
bundled script against a small service (20 ms per request) gave about 21 ms p50, 223 requests/s, error rate 0 and
every response with its expected status. Nothing starts the harness yet; the Docker sandbox does that in a later
SCRUM-103 commit.

### Receiving sandbox results (`app/storage/sandbox.py`, `app/api/internal.py`)

Each variant's sandbox run is a row in `sandbox_executions` (migration `0007`): its diagnosis and variant, a status
(`PENDING`, then `REPORTED` with the runs, or `FAILED` / `TIMED_OUT` with a reason), a deadline, and the SHA-256 of
the token its harness reports with. `create_execution` returns the raw token once; it is never stored, logged or
echoed. The same migration lets `benchmark_runs` hold runs with `source` `sandbox`.

The harness posts all its runs to `POST /internal/v1/sandbox-executions/{executionId}/results` with
`Authorization: Bearer <token>` and body `{"results": [...]}`. The gateway never routes `/internal/...` (it only
forwards `/api/v1/...`), so only containers on the service's network can reach it.

- **204**: recorded. The token is checked first (in constant time), then the body. The runs must pass the same checks
  as scoring (contract, seed formula, the spec's metrics and gate checks, no duplicates) and also: every run from
  this execution's variant, `source` `sandbox`, and every run the spec asks for present.
- **401**: no bearer token, or not this execution's. **404**: unknown execution.
- **409**: already reported, failed or timed out. A report after the deadline marks the execution `TIMED_OUT`
  and is refused, so results are accepted exactly once.
- **422**: problem+json with `errors`, one `{path, message}` per problem (for example
  `results: run 3 is missing; the spec asks for 3 runs`). Nothing is changed.

`fail_execution` (the runner gives up on one, for example the image did not build) and `expire_overdue` (close the
diagnosis's executions past their deadline) settle the rest; neither touches an execution that already reported.

### Measuring the variants (`app/sandbox/runner.py`, `app/jobs/pipeline.py`)

When the job runner has a sandbox runner (`InProcessJobRunner(..., sandbox_runner=...)`) and the diagnosis was
created with `request_payload.sandbox`, runExperiment measures for real; otherwise nothing changes and the result
is "not measured".

1. After the recommendations and the variant plan, `generate_patches` asks for each recommendation's code change.
2. `SandboxBenchmarkRunner.measure` downloads the repository at the target's `ref` (through a `RepositorySource`),
   unpacks it with `safe_extract`, and makes one patched copy per variant with `build_workspaces`.
3. The variants are measured **one at a time, baseline first**: on one machine, variants running together would
   compete for CPU and bias the comparison. For each: build its image in the target's `contextPath` with its
   `dockerfile`, create a sandbox execution (deadline 300 s + runs x (duration + 15 s)), start the sandbox with
   the workload (seeds from the spec's seed, duration, virtual users, metrics, gate) and its results URL and
   token, then poll until the harness reports, the deadline passes (`TIMED_OUT`), or the sandbox stops without
   reporting (`FAILED`). The sandbox and the image are always removed afterwards.
4. A variant whose code changes did not apply, whose image did not build or whose sandbox failed is left unrun
   with that reason (`patchDidNotApply`, `buildFailed`, `sandboxFailed`) and the others go on; scoring reports it
   as `notBenchmarked` with the reason. If the baseline cannot be measured the job fails as `sandbox_failed`,
   since there is nothing to compare with. If the repository cannot be downloaded the job fails with the reason
   the Repository Integration Service gave: `repository_reconnect_needed` (the user's GitHub or Bitbucket
   connection must be renewed), `repository_ref_not_found` or `repository_too_large`. If the backend or the
   repository source cannot be reached, the job retries as `sandbox_unavailable`.
5. The measured runs (`source: "sandbox"`) and the scored result are saved like any other.

The backend (`SandboxBackend`: build, start, finished, stop, remove_image) and the repository source are
interfaces. Real benchmarking is off unless `DIAGNOSIS_SANDBOX_BACKEND` turns it on (`app/sandbox/setup.py`):

| Setting | Default | Meaning |
|---|---|---|
| `DIAGNOSIS_SANDBOX_BACKEND` | `none` | `none` (results are "not measured") or `docker` |
| `DIAGNOSIS_SANDBOX_HARNESS_IMAGE` | `garage/sandbox-harness:dev` | the harness image (`harness/Dockerfile`) |
| `DIAGNOSIS_SANDBOX_RESULTS_URL` | `http://diagnosis-service:8080` | this service as the sandboxes reach it |
| `DIAGNOSIS_SANDBOX_RESULTS_NETWORK` | unset | the Docker network this service is on; unset when it runs outside Docker |
| `DIAGNOSIS_SANDBOX_WORKDIR` | system temp folder | where repositories are unpacked |
| `DIAGNOSIS_SANDBOX_PIN_CPUS` | `auto` | `auto`: dedicated cores when the engine has 6 or more, or exactly 4 (the sandbox VM); `off`: CPU quotas |

**Docker backend (`app/sandbox/docker_backend.py`).** Each sandbox gets its own internal Docker network: the
service, its dependencies and its seed and test commands reach each other by name (`app`, `db`, ...) but not the
internet, the host or the other Compose services. Order: dependencies (pulled if missing, each waited for on its
port for up to 60 s), the seed command, the test command (its exit code becomes `TESTS_EXIT_CODE`), the service,
then the harness, which alone is also attached to `DIAGNOSIS_SANDBOX_RESULTS_NETWORK` (or to the default bridge
with a route to the host) so it can report. The user's code runs with every Linux capability dropped,
`no-new-privileges`, 1 CPU, 2 GB and 512 processes. With `DIAGNOSIS_SANDBOX_PIN_CPUS=auto` the measured
containers get dedicated cores instead of a CPU quota (service core 2, harness cores 3-4, dependencies core 5;
cores 0-1 stay with the engine), and only one variant is built and measured at a time on the machine, even
across diagnoses (see "Measurement accuracy" below). A start that fails removes what it made; `stop` removes
everything labelled `garage.sandbox=<ref>`. The results token is only in the harness's environment.

**Repository source (`app/sandbox/repository_source.py`).** Downloads
`GET {REPOSITORY_SERVICE_URI}/internal/v1/projects/{projectId}/repositories/{repositoryId}/archive?ref=` with
`X-User-Id` and `X-Internal-Secret` (`INTERNAL_API_SECRET`), streamed and stopped at 50 MB. The answer is the
`.tar.gz` of one exact commit, and `X-Garage-Commit-Sha`, `X-Garage-Resolved-Ref` and `X-Garage-Provider` say
which; `fetch_archive` returns them with the bytes (`ArchiveSnapshot`). An older Repository Integration Service
that names no commit still works: the commit is then left empty and a warning is logged. The status says why a
download was refused, and each reason is final except an unreachable service:

| Answer | Error | Job fails as |
| --- | --- | --- |
| 409 | `SourceCredentialsMissing` | `repository_reconnect_needed` |
| 404 | `SourceRefNotFound` | `repository_ref_not_found` |
| 413, or more than 50 MB arrives | `SourceTooLarge` | `repository_too_large` |
| any other 4xx | `SourceNotFound` | `sandbox_failed` |
| 5xx, no answer or a timeout | `SourceUnavailable` | retried as `sandbox_unavailable` |

The service stores the whole archive before it sends anything, so the first byte can take a cold start plus the
provider's download; the wait is 180 s (it stays under Azure's 240 s ingress limit).

**Running it locally** (development machines only: the service gets the Docker socket, which is root-equivalent
on the host):

```sh
docker build -f harness/Dockerfile -t garage/sandbox-harness:dev .   # from this folder
cd ../../infrastructure/docker
docker compose -f compose.yml -f compose.sandbox.yml up --build
```

`compose.sandbox.yml` turns the Docker backend on, mounts the socket and runs the service as root inside its
container (Docker Desktop's socket is root-owned). The base `compose.yml` is unchanged.

**Tests.** The backend is tested against a fake Docker client, and `tests/test_docker_backend_live.py` runs a
whole sandbox on a real engine (build, internal network, seed and test commands, real k6, a report with the
bearer token, cleanup). It is marked `docker` and runs only with `SANDBOX_TEST_DOCKER=1` and the harness image
built; verified on 2026-10-30 with Docker 29.7.2 (27 s).

### Measurement accuracy (verified 2026-10-30, Docker Desktop with 10 cores)

A CPU quota pauses a container whenever it has used its share of a 100 ms period. That adds tens of milliseconds
to the slowest requests, in the service and in the load generator. With quotas (service 1 CPU, harness 0.5),
five runs of the same no-index image measured p95 between 90 and 118 ms (about 30% apart), and in a whole
diagnosis two variants with the same code as the baseline measured about 40% faster than it. With dedicated
cores the same image measured 52.5 to 56.5 ms (within 7%), and the index fix showed its real size (p50 40 ms to
2.8 ms).

**End-to-end test** (`tests/test_real_benchmark_e2e.py`, docker and storage markers, about 3.5 minutes): a whole
diagnosis of `samples/slow-orders-api` through the real HTTP API, job runner, PostgreSQL, Docker sandboxes and
k6, with the harnesses reporting through the real internal endpoint. Only the model (scripted, including one real
fix: an index on `orders.customer_id`), Project Service (the sample's context) and the Repository Integration
Service (its files) are fakes. It checks
that every variant is scored with `source: "sandbox"`, that every correctness check passed, that the variant
holding the index fix wins with p95 under half the baseline's, and, as a fairness check, that variants running
the same code as the baseline measure within 25% of it. Latest run (p95 medians): baseline 113.5 ms, sandboxA
98.8 ms, sandboxB 87.5 ms (both the baseline's code), solo 19.5 ms (the index fix, the winner).

```sh
docker build -f harness/Dockerfile -t garage/sandbox-harness:dev .
SANDBOX_TEST_DOCKER=1 DIAGNOSIS_TEST_DATABASE_URL=... python -m pytest -m docker
```

**Known limit:** variants are measured one after another and the machine speeds up a little over a diagnosis
(113.5, 98.8, then 87.5 ms for the same code, in measuring order). A large change like the index (5.8x) is
measured correctly, but a change worth less than about 25% cannot be told apart from that drift yet.
Interleaving the runs of all variants (run 1 of each, then run 2 of each, ...) would cancel it.

## Diagnosis jobs (SCRUM-88)

`app/jobs` runs a diagnosis end to end on top of the storage helpers. The model calls, the spec, the
recommendations, the variant plan and the saved result are real. Without Service Bus configuration, the
existing in-process runner remains the default. When Service Bus is configured, the API publishes the persisted
job message and the worker invokes that same runner. **Nothing measures the variants yet**: pass `None` as the
benchmark runner and the diagnosis completes as "not measured" (see below), with no numbers.
`SimulatedBenchmarkRunner` still exists for tests, and its numbers are made up.

Service Bus is opt-in. `DIAGNOSIS_SERVICE_BUS_CONNECTION_STRING` is accepted only in `dev-local`; Azure uses
`DIAGNOSIS_SERVICE_BUS_NAMESPACE` with `DefaultAzureCredential` and the attached managed identity. The queue
name, receiver concurrency, and maximum lock-renewal duration are configured with the
`DIAGNOSIS_SERVICE_BUS_QUEUE_NAME`, `DIAGNOSIS_SERVICE_BUS_CONCURRENCY`, and
`DIAGNOSIS_SERVICE_BUS_LOCK_RENEWAL_SECONDS` settings. The default queue is `diagnosis-jobs`. API publication
failures leave the committed job eligible for periodic recovery. Delivery is at-least-once, not exactly-once;
the persisted job state prevents a completed job from starting another attempt.

**Two jobs, because the user confirms the spec in between:**

```text
create diagnosis (SPEC_DRAFT) --enqueue--> draftSpec job: goal -> draft spec in draft_spec_payload
user confirms --confirm_spec--> spec locked (SPEC_LOCKED) --> runExperiment job (diagnosis RUNNING):
    recommendations -> variant plan -> benchmark -> score -> saved with complete_diagnosis (COMPLETED)
a final job failure --> job FAILED, diagnosis FAILED
```

The job's kind follows the diagnosis: `draftSpec` while it is `SPEC_DRAFT` with no draft yet, `runExperiment` once
it is `SPEC_LOCKED`. The message a queue carries is `contracts/diagnosis-job.schema.json`
(`{jobId, diagnosisId, kind}`); the optional Service Bus worker (SCRUM-91) uses this same contract.

**How SCRUM-33's endpoints call it.** Inside the endpoint's transaction, then start the job after commit:

```python
from app.jobs import InProcessJobRunner, JobRefused, SimulatedBenchmarkRunner

runner = InProcessJobRunner(session_factory, llm_client, SimulatedBenchmarkRunner())

with session_factory.begin() as session:
    message = runner.enqueue(session, diagnosis_id)       # after creating the diagnosis
    # or: message = runner.confirm_spec(session, diagnosis_id)   when the user confirms the draft
background_tasks.add_task(runner.run_until_settled, message.job_id)
```

`JobRefused` (no diagnosis, an active job already, a finished diagnosis, or a confirm without a waiting draft)
should be returned as `409`. In in-process mode, start `asyncio.create_task(runner.resume_jobs())` on startup to
settle queued and retrying jobs; do not await it there, because it waits out retry delays. Service Bus mode instead
periodically republishes persisted `QUEUED`/`RETRYING` jobs not published by the current process.

**What the job reads**, written when the diagnosis is created: the goal is `request_payload["goal"]` (a non-empty
string), and `analysis_context` is `{"files": [{"path", "content"}], "project": <context>}`, where `<context>` is
Project Service's `GET /api/v1/projects/{id}/context` response stored unchanged. `files` may be empty; the project
must have at least one component (otherwise the job fails as `bad_context`); relationships, tables and a table's
columns, indexes and foreign keys may be missing or empty; unknown fields are ignored. The project description is
used as the repo summary. Project Service stores only a table's name, schema and description today, so column,
index and foreign-key lists arrive empty until it stores them.

**Job rules (our choice where the data model left it open; the team must confirm):**

1. `attempt_count` goes up each time an attempt starts; `started_at` is the first start only; `retry_limit`
   is the number of extra attempts (default 2, so 3 in total).
2. Only an LLM outage (`llm_unavailable`), a database connection error (`database_unavailable`) or an
   unreachable sandbox engine or repository source (`sandbox_unavailable`) is retried, after 30 s and then 120 s.
   Every other error fails the job at once with a short `error_code`: `spec_failed`, `recommendations_failed`,
   `no_variant_plan`, `sandbox_failed` (the baseline could not be built, started or measured, or the repository
   was refused for another reason), `repository_reconnect_needed`, `repository_ref_not_found`,
   `repository_too_large`, `scoring_input_invalid`, `storage_rejected`, `bad_context` or `internal`.
   `error_message` is our own sentence, never the error's text.
3. A failed job stays failed and fails the diagnosis, which is then final: to try again, create a new
   diagnosis. A job whose diagnosis can no longer run it fails as `internal` without changing the diagnosis.
4. A worker claims a job with `SELECT ... FOR UPDATE SKIP LOCKED`, from `QUEUED`, or from `RETRYING` once
   `next_retry_at` has passed; a due job held by another worker is left to it. Each database step is its own
   short transaction in a worker thread; the model calls happen between them. Starting an attempt is
   committed first, so it always counts. An error while claiming counts as a failed attempt (a database
   outage is retried like any other).
5. The whole result of `runExperiment` (recommendations, variants, every run and the final result) is saved in
   one transaction, so a failure saves none of it and a retry never saves twice.

**The benchmark step** goes through the `BenchmarkRunner` interface, and is skipped when the runner is `None`.
Then the job stops after the variant plan and saves `not_measured_result(locked)`: `source: "none"`, every
variant `notMeasured` with no runs, decision `notMeasured` with no variant, and an explanation that the
recommendations' expected gains are the model's estimates. The contract allows `notMeasured` only together with
`source: "none"`, and storage refuses such a result if any run was saved, so a measured result can never be
mistaken for an unmeasured one or the other way round. `SimulatedBenchmarkRunner` (tests only: each variant
starts from a fixed baseline, moves by the gains its recommendations claim, at most 60% in total, with small
seeded noise; every run says `source: "simulated"`) and a real sandbox runner (see the real-benchmarking plan)
plug into the same interface.

**Tests.** The status rules, the message, the simulated runner, the pipeline and the context reader run in the
normal suite. The runner tests (`tests/test_jobs_runner.py`) need PostgreSQL and skip without
`DIAGNOSIS_TEST_DATABASE_URL`, like the other storage tests, so CI does not run them yet.

**Not done**
- The endpoints (SCRUM-33) start the jobs, and confirm-spec writes `analysis_context`, including the repository
  files it could read (SCRUM-32), so `queryInLoop` findings come from the project's own Python files.
- A job left `RUNNING` by a stopped process is not recovered; it needs a timeout or a heartbeat.
- No real sandboxes (SCRUM-103+); without the optional Service Bus transport, jobs run inside the service process.

## Diagnosis storage design (SCRUM-31)

The [storage design](docs/data-model.md) maps diagnosis inputs, findings, results,
and background job records to database tables. Diagnosis/job tables are in the
first migration; confirmed spec storage is in `0002_locked_specs`, and ranked
findings are in `0003_recommendations`. Experiment plans and their recommendation
links are in `0004_variants`. Run evidence and measurements are in
`0005_benchmark_runs`. Final results and internal retrieval are in
`0006_diagnosis_results`. HTTP endpoints and worker wiring remain separate work.

The agreed status for a successfully finished diagnosis is `COMPLETED`, replacing
the earlier `COMPLETE` spelling. Proposed diagnosis statuses are `SPEC_DRAFT`,
`SPEC_LOCKED`, `RUNNING`, `COMPLETED`, and `FAILED`. Job statuses are separately
`QUEUED`, `RUNNING`, `RETRYING`, `COMPLETED`, and `FAILED`; a job tracks execution
and retries, while a diagnosis retains the investigation and its results.
Downstream lifecycle code must use the agreed completion spelling.

### Database setup and migrations

Use a PostgreSQL database dedicated to Diagnosis Service. Do not point migrations
at the Project or User Service database. Provisioning the shared/cloud database
is separate work. From this service directory and with the virtual environment
active, install the declared dependencies and set a connection URL:

```sh
python -m pip install -e '.[test]'
export DIAGNOSIS_DATABASE_URL='postgresql+psycopg://USER:PASSWORD@HOST:5432/DIAGNOSIS_DATABASE'
python -m alembic upgrade head
python -m alembic current
```

Replace placeholders locally; keep real credentials out of Git and logs. URL-encode
special characters in credentials. No `.env` file is loaded automatically and no
database credentials have defaults. SQLAlchemy uses Psycopg 3 to talk to PostgreSQL;
Alembic tracks applied migrations. Migration files are run from this source checkout.
Running `upgrade head` again leaves an up-to-date database unchanged. Migrations do
not require LLM keys and are not run automatically at app startup. The current
health endpoint remains liveness only and does not access the database.

The two models are `Diagnosis` and `DiagnosisJob` in `app/storage/models.py`.
The job's diagnosis/project pair must match its parent record. A diagnosis may
have several jobs, but only one `QUEUED`, `RUNNING`, or `RETRYING` job at a time.
Retries reuse the job ID; `retry_limit=2` allows up to three total attempts.
The worker supplies the limit and updates counters; no retry scheduler is added.
Job `completed_at` records either terminal outcome, whereas diagnosis
`completed_at` records successful completion. UTC-aware timestamps are stored;
a database trigger updates diagnosis `updated_at`, including direct SQL updates.
The database rejects deletion of diagnoses still referenced by job records.

Use `create_database_engine()` and `create_session_factory(engine)` from
`app.storage.database`. `with factory.begin() as session:` groups writes into
one commit or rolls them back together on error. Dispose the engine when its
owner shuts down. This API is synchronous: future async handlers must use a
worker thread or an async database adapter. No database calls are wired into
FastAPI yet. JSON fields preserve input/context but do not yet validate their
full domain shape. Callers must remove credentials and sanitize saved errors.
In-place changes to nested JSON are not tracked: assign a new complete object
to save an update. Completed-record immutability and worker claiming are not
implemented in this increment.

### Locked spec storage

Migration `0002_locked_specs` adds at most one locked spec per diagnosis. Run
`python -m alembic upgrade head` to apply it after the diagnosis/job migration.
`LockedSpecRecord` stores the confirmed settings, their `spec_hash`, and UTC
confirmation time. A diagnosis must exist first. Identical settings may have
the same hash across different diagnoses; the hash is not a unique diagnosis ID.

`save_locked_spec(session, diagnosis_id, locked)` and
`get_locked_spec(session, diagnosis_id)` live in `app/storage/specs.py`. They reuse
the shared spec schema, existing cross-field validation, and `verify_lock`.
The save helper validates and inserts without committing; the caller owns the
transaction and any diagnosis-status changes. The read helper returns the
existing engine `LockedSpec` format, or `None` when there is no saved spec. It
checks the saved data and hash again, and performs no LLM call.

A PostgreSQL trigger rejects all updates to saved locked-spec rows, including
direct SQL updates. No edit or delete helper is exposed. Privileged direct SQL
deletion is not prohibited; database maintenance and access permissions remain
the database owner's responsibility. Raw SQL inserts are checked for a parent,
object-shaped payload, and hash format, but full spec/hash agreement requires
the storage helper. Callers must check diagnosis ownership before using these
internal helpers. These functions do not generate or confirm specs for users.

### Recommendation storage

`0003_recommendations` stores each finding by `(diagnosis_id, rank)`; ranks are
1 through 5, following the existing contract. Each row keeps the complete
recommendation JSON and extracted `bottleneck_type`/`component_id` for history
lookups. Database checks require those fields and the rank to match the payload.
Component UUID letter case is preserved in the payload; the extracted UUID is
normalized. The bottleneck pair is deliberately not unique: several fixes can
address the same problem in one component. Later history must also restrict
comparisons to the same project and equal locked-spec hashes.

`app/storage/recommendations.py` provides:

- `save_recommendations(session, diagnosis_id, raw, project, spec_hash=...)`:
  requires a saved locked spec and its matching source hash. Pass
  `{"recommendations": result.recommendations}` and `result.spec_hash` from the
  generator's `RecommendationResult`, plus the project's `ProjectContext`.
  It reuses SCRUM-99 validation for all five ranks, known project components,
  measured metrics, and synergy/conflict rules, and copies caller-owned input.
- `get_recommendations(session, diagnosis_id)`: returns the complete contract
  wrapper in rank order, or `None` if nothing is saved. Returned data is copied.
  The read checks its schema and refuses a partial malformed list; full
  project/metric validation happens on save using the supplied context.

The save helper rejects a second list rather than replacing existing records.
It locks the parent spec row while saving so cooperating writers serialize, and
uses a savepoint (a smaller rollback boundary inside the caller's transaction)
to undo the entire list if insertion fails. It does not commit; the caller must
finish or roll back its outer transaction, releasing the lock. SQLAlchemy
flushes earlier pending work before starting a savepoint. No LLM calls or
diagnosis-status changes occur.

Callers must check diagnosis ownership and supply context for that diagnosis's
actual project; `ProjectContext` does not currently contain a project ID. Raw SQL
is constrained by parent/spec references, rank uniqueness and lookup-field
agreement, but complete-list counts and project/metric validation are enforced
by the save helper. No replacement/edit/delete helper is exposed; direct
administrative updates/deletes are not prohibited by this increment.

### Variant plan storage

Migration `0004_variants` creates `variants` and `variant_recommendations`.
The first identifies each diagnosis's `baseline`, `sandboxA`, `sandboxB`, and
`solo`. The second links recommendation ranks to their variant within the same
diagnosis. Recommendation content is not duplicated. Each diagnosis/rank pair
can occur in at most one link; baseline cannot have links. Both link references
include the diagnosis ID, preventing cross-diagnosis references.

`save_variants(session, diagnosis_id, raw)` in `app/storage/variants.py` takes a
list of four existing-contract Variant objects. It requires a verified saved
spec and five saved recommendations, validates each shape, checks the 0/2/2/1
group sizes and exactly-once assignment of ranks 1-5, and rejects conflicts in
either direction using the saved recommendations' `conflictsWith` fields. It
does not choose groups, enforce strategy diversity, plan synergy grouping,
execute experiments, or define a fallback for an impossible grouping; those
planning decisions remain SCRUM-100. A second saved plan is rejected.

The helper takes the same parent spec row lock as recommendation saving and
inserts all four variants and five links under one savepoint. It flushes but
does not commit or change diagnosis status; the caller owns the outer transaction
and must check authorization. `get_variants(session, diagnosis_id)` returns
contract-shaped objects in baseline/A/B/solo order with sorted ranks, or `None`
when no plan exists. It reconstructs them from the two tables and refuses partial
or conflicting plans, rather than keeping a duplicate JSON plan in storage.

Database rules enforce names, parent references, rank bounds/uniqueness, and no
baseline links. Complete-plan counts and conflict rules are helper-level checks;
administrative SQL can create partial data, and direct edits/deletes are not
blocked. No edit/delete helper is exposed. Benchmark run storage follows later.

### Benchmark run and measurement storage

Migration `0005_benchmark_runs` adds `benchmark_runs` (one attempt per diagnosis,
variant and run number) and `benchmark_metrics` (named measurements for that run).
Both tables preserve the diagnosis/variant connection. The internal
`run_outcome='ok'` metric field is a database reference guard: it prevents
measurement rows from belonging to an errored run. Correctness outcomes are
stored on the run as JSON; calculated scores, averages, variance, and winners
are not stored here.

`app/storage/benchmarks.py` provides `save_benchmark_run(session, diagnosis_id, raw)`,
`get_benchmark_run(session, diagnosis_id, variant_id, run_number)`, and
`get_benchmark_runs(session, diagnosis_id)`. Reads reconstruct the existing
BenchmarkResult contract. A missing individual run returns `None`; listing an
investigation with no runs returns `[]`. Timestamps are normalized to UTC using
PostgreSQL's microsecond timestamp precision; measurements keep contract units
(milliseconds, requests per second, or error-rate fraction). Numeric database
values are returned as ordinary JSON-compatible numbers.

Saving requires a verified locked spec and a complete saved variant plan.
It validates the shared contract, requested run count, nonnegative finite
measurements, error rate in 0-1, end time not before start time, metric names
from the spec, and exactly the correctness-check types/counts requested by its
gate. It preserves reported pass/fail outcomes rather than computing the gate
or a score. The contract permits a nonempty subset of the spec's metric names;
this helper does not add an all-metrics requirement.

The agreed seed rule is `run_seed = spec_seed + (run_number - 1)`; corresponding
runs of every variant use identical seeds. For a spec seed of 42, runs 1, 2, 3
must store 42, 43, 44. The actual producer still needs to use this agreed rule;
storage tests do not establish generator compatibility or real reproducibility.
Seed boundary verification covers integer spec seeds through `2**53 - 1`, the
existing spec fingerprint code's safe integer boundary. Very large integral
float seeds can change numeric representation during the locked-spec JSONB
round-trip and fail fingerprint verification. Broader seed/serialization support
is separate follow-up work; benchmark storage does not change the shared spec
schema or repair that limitation.
Sources are `simulated` this sprint. `ok` means measured, including runs whose
correctness check failed; `errored` stores an error message without measurements
or correctness results. Callers must sanitize error text before passing it in.

The helper rejects duplicate runs instead of replacing evidence, locks the
parent spec row while saving, and groups each run and its measurements under
one savepoint. It flushes without committing or changing diagnosis/job status.
Caller controls the outer transaction and authorization. No runner, scheduling,
status-transition enforcement, or scoring engine is added.

Database rules enforce identities, parent references, finite/nonnegative values,
source/outcome fields, timestamp order, and no measurements for errored runs.
Spec-dependent counts, seed formula, metric membership and correctness coverage
are helper-level checks. An administrative raw-SQL ok run may have no metric rows;
reads validate and reject such incomplete evidence. Direct edits/deletes are not
blocked, and no edit/delete helper is exposed.

### Final result storage and successful completion

Migration `0006_diagnosis_results` adds one `diagnosis_results` row per diagnosis:
its locked-spec hash, complete DiagnosisResult JSONB document, and creation time.
It preserves all four summaries, simulated/synthetic labels, and winner, tie, or
no-valid-variant decisions. A database trigger rejects result updates; there is
no replacement/edit helper.

```python
from app.storage.results import complete_diagnosis, get_diagnosis_result

with session_factory.begin() as session:
    complete_diagnosis(session, diagnosis_id, running_job_id, scored_result)

with session_factory() as session:
    saved_result = get_diagnosis_result(session, diagnosis_id)
```

`complete_diagnosis` requires the diagnosis and supplied job to be `RUNNING`,
with that job belonging to the diagnosis and having a start time and attempt.
It validates the existing result schema, finite numbers, saved spec hash,
requested run count, complete variant plan, actual ok-run counts, metric/gate
membership, and selection of scored variants. A notBenchmarked variant cannot
have any stored runs; noValidVariant and notMeasured require no scored variants, and a result with source
none (notMeasured) cannot have any stored runs. The scoring
engine (SCRUM-101) remains responsible for medians, variances, correctness and
constraint decisions, Pareto membership, scores, and winner/tie calculations.
Storage does not independently prove those computed values are correct.

The helper locks the diagnosis, spec, and job rows. Benchmark saves use the same
spec lock, making the run set stable until the caller ends the transaction.
Inside one savepoint it inserts the result, marks diagnosis and job `COMPLETED`
with the same database UTC timestamp, and clears job error/retry fields while
retaining the attempt count. Failure rolls back this entire completion batch;
earlier caller work is flushed before the savepoint and remains caller-owned.
The helper flushes but does not commit; caller rollback can still undo completion.
Repeated completion is rejected. Missing result reads return None; present reads
return an independent, validated copy without LLM calls.

Caller must authorize reads/writes, claim jobs, and stop evidence writes after
completion. This increment does not prevent later benchmark inserts or direct
administrative edits/deletes. Database rules cover result identity, existing
parents, hash syntax/payload agreement, and update rejection. Locked-spec hash
agreement, complete contract validation and completed-state consistency are
helper checks, not universal raw-SQL protections. Reads detect these mismatches.
No HTTP endpoints, worker execution, failure/retry transitions, or live scoring
integration are added here.

### Isolated PostgreSQL storage tests

The regular suite skips storage integration tests unless
`DIAGNOSIS_TEST_DATABASE_URL` is supplied. To include them, start a disposable
database with test-only credentials and no persistent volume:

```sh
docker run --detach --rm --name garage-diagnosis-storage-test --publish 127.0.0.1::5432 --env POSTGRES_DB=garage_diagnosis_test --env POSTGRES_USER=diagnosis_test --env POSTGRES_PASSWORD=local-test-only postgres:17-alpine
docker exec garage-diagnosis-storage-test pg_isready -U diagnosis_test -d garage_diagnosis_test
docker port garage-diagnosis-storage-test 5432
# Use the printed host port in place of PORT below; wait for pg_isready to report ready.
DIAGNOSIS_TEST_DATABASE_URL='postgresql+psycopg://diagnosis_test:local-test-only@127.0.0.1:PORT/garage_diagnosis_test' python -m pytest
docker stop garage-diagnosis-storage-test
```

**Use only a disposable test database.** These tests apply and reverse migrations,
including dropping storage tables. They require a localhost connection and the
database name `garage_diagnosis_test`; this guard is not a substitute for isolation.
Existing unit-test provider substitutes remain in place. Psycopg's native driver
connects to the explicitly selected test database; no real LLM calls are made.
The current CI does not provision this database, so integration tests need an
explicit database setup before they can run there.

Diagnosis/job verification (2026-10-26): PostgreSQL 17 empty-database migration, repeated
upgrade, downgrade/reapply, model/schema comparison, persistence, retry constraints,
and transaction rollback checks passed. Full suite including storage: **217 passed**,
one existing Google SDK deprecation warning. Cloud database and container-image
migration packaging were not verified.

Locked-spec verification (2026-10-26): full combined suite **380 passed**, with
the existing Google SDK warning. Checks include spec round-trip through a new
session, invalid hash/spec/time rejection, update rejection through SQL and ORM,
transaction rollback, and upgrade from the first migration preserving diagnosis
and job records. Shared recommendation code is included in this full-suite run.

Recommendation-storage verification (2026-10-26): full suite **402 passed**, with
the existing Google SDK warning. Tests cover complete-list retrieval, invalid
inputs and source hash, duplicate save rejection, lookup-field consistency,
partial-insert rollback, outer rollback, and migration upgrade preserving old
diagnosis/spec records. No real LLM calls or production database checks were run.

Variant-storage verification (2026-10-26): full suite **428 passed**, with the
existing Google SDK warning. Includes fresh migrations, upgrade from0003 preserving
recommendations, four-variant/five-link retrieval, missing/duplicate rank and group
rejection, one-sided conflict rejection, invalid link rejection, second-save
rejection, failed-insert rollback, and outer transaction rollback. No benchmark
execution or production database checks were run.

Benchmark-storage verification (2026-10-26): full suite **471 passed** against
fresh PostgreSQL 17, with the existing Google SDK warning. Includes run/metric
retrieval, seed boundaries, invalid evidence rejection, database constraints,
atomic rollback, and migration upgrade preserving variant plans. No benchmark
execution, live LLM calls, or production database checks were run.

Final-result storage verification (2026-10-27): full suite **512 passed** against
isolated PostgreSQL 17, with the existing Google SDK warning. The 41 new tests
cover committed winner/tie/no-valid-variant retrieval, nonwinning evidence,
invalid result/state rejection, duplicate and mutation protection, database
update rejection, completion rollback on result/job failures, outer rollback,
and upgrade from0005 preserving runs. Fresh migrations and model/schema
agreement passed. No live scoring/worker/HTTP integration, concurrent-worker
stress test, live LLM request, or production database check was performed.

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
verify server startup and shutdown. Tests run sequentially.

The full suite requires no real API keys or `.env` file. Test fixtures supply dummy
settings and replace provider constructors before importing the application;
socket connections are blocked during unit tests. Startup checks in fresh Python
processes verify that missing keys still reject normal application startup.
Run the full `python -m pytest` command above, not only the fallback test file,
before merging a change. These tests do not establish live provider availability.

CI test repair validation (2026-10-25): full suite **51 passed** locally without
real credentials; bytecode compilation and wheel packaging passed. The existing
Google SDK deprecation warning remains. A new Bitbucket pipeline run is required
after publishing the repair.

### End-to-end diagnosis test

`tests/test_diagnosis_end_to_end.py` drives one diagnosis through the HTTP API with the real job runner and
PostgreSQL: create, the draft spec, confirm-spec, recommendations, then the "not measured" result and the history
list. Only the model (scripted replies), Project Service (a fixed context answer with one table whose foreign
key has no index) and the Repository Integration Service (one repository file that queries inside a loop) are
fakes. It checks that the project
context and the file reach the model's prompt, that recommendations citing those two findings are saved with their
evidence, that the stored code is removed after the run, and that citing something the checks did not find fails
the diagnosis with `recommendations_failed` after the retries. It is storage-marked, so it needs
`DIAGNOSIS_TEST_DATABASE_URL` like the other storage tests (see above).

### Provider fallback tests (SCRUM-51)

Coordinator tests using simulated providers cover:

- **Primary success**: Gemini responds successfully; OpenAI not called
- **Fallback scenarios**: Primary times out, connection fails, rate limited, or returns 500/502/503/504 → secondary (OpenAI) succeeds
- **No-fallback errors**: Bad request, invalid credentials, unsupported model, or safety refusal → error propagates immediately, secondary not tried
- **All providers fail**: Both Gemini and OpenAI fail or timeout → clear LlmServiceUnavailable error
- **Timeout and deadlines**: Simulated timeouts and exhaustion of the overall budget
- **Provider attribution**: Service tracks which provider answered each request

Tests use mock providers that simulate all scenarios without network calls or credentials.

**Verification status (SCRUM-51):**
- ✅ Verified: Provider initialization, API key validation, error detection (timeout, rate limit), fallback triggering, service unavailable error when all providers fail
- ⚠️ Unverified: Successful responses from real providers (Gemini and OpenAI both failed in live test due to timeout and insufficient quota), actual fallback recovery (secondary provider returning a successful response after primary fails). These require valid, funded API keys and should be verified once account credentials are properly set up.

## Current scope

The service provides environment-based configuration, async `GET /health`, real LLM provider
integration with fallback (Gemini primary, OpenAI secondary), and comprehensive tests.
API keys are required at startup (DIAGNOSIS_GEMINI_API_KEY, DIAGNOSIS_OPENAI_API_KEY);
service fails with clear error if missing. Fallback flow handles eligible errors (timeout,
connection, rate limit, 50x) and propagates non-eligible errors (bad request, invalid
credentials, model not found, safety refusal).

A diagnosis runs end to end through the endpoints under `/api/v1/projects/{projectId}/diagnoses`: create (drafts
the spec), confirm-spec (reads the project context and runs the experiment), the single and history reads, and the
result. Recommendations are grounded in the project's components, relationships and tables and cite the findings
our own checks produced. With `DIAGNOSIS_SANDBOX_BACKEND=docker` and a `sandbox` target on the diagnosis, each
recommendation becomes a code change and the variants are built and load-tested in Docker sandboxes (SCRUM-103);
otherwise the result is "not measured". Downloading a project's repository needs the Repository Integration
Service's archive endpoint (SCRUM-147), which does not exist yet. The stateless `POST /scoring/score` (SCRUM-101) remains for scoring supplied
runs; requesting `/` returns 404. The service runs in Docker Compose behind the gateway; it is not deployed to
Azure yet, and Azure sandboxes are not built.

### Benchmark component identity (SCRUM-148)

Sandbox targets accept optional UUID `componentId`. Before saving a diagnosis,
the API checks the ownership-scoped Project Service context: the component must
belong to the project and reference the target's repository. Mismatches return
422, unavailable component information 503, and a missing project 404. Nothing
is created or queued on those failures. Legacy targets without the ID are unchanged.
The full target is stored in the existing request JSON and returned by diagnosis
detail; no migration is needed. The runner still uses repository/build settings.
The ID supports future history/report labels, not proof of successful measurement.

### Fixed benchmark workload (SCRUM-148)

New diagnosis drafts with `request_payload.sandbox` use 30 seconds per measured
run, 4 virtual users and 3 runs per variant. These values replace the model's
workload and run count before the draft is saved, including compiler fallback
drafts. Other spec fields remain unchanged. The existing draft review shows the
workload and run count; confirmation hashes and locks those saved values.
Diagnoses without a sandbox target retain their existing draft behavior.
Previously confirmed specs are not rewritten when their experiment runs.

The Docker backend explicitly supplies `WARMUP_SECONDS=10` to the harness, also
when used by the remote sandbox worker. Warmup happens once per variant before
the three measured runs; it is not counted as a measured run. A target still
requires a configured sandbox runner, buildable service and passing correctness
checks to produce measurements.
