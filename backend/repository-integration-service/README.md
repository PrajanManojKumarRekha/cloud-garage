# Garage Repository Integration Service

Spring Boot service that will own Garage's connections to GitHub and Bitbucket: OAuth connect
flows, token storage and refresh, repository linking, and internal file reads for Diagnosis
Service. It is being split out of Project Service under SCRUM-113.

The skeleton (SCRUM-116) has database connectivity and container packaging (SCRUM-121) and the
data model (SCRUM-120). SCRUM-138 moved in the GitHub and Bitbucket provider clients and token
storage. SCRUM-140 added the [internal endpoints](#internal-endpoints-for-the-diagnosis-service)
the Diagnosis Service reads repositories and files through. SCRUM-139 added the
[OAuth connect and linking endpoints](#public-endpoints-through-the-api-gateway), and SCRUM-141
routes them through the API Gateway.

## Requirements

- Java 21 (Maven is provided by the wrapper)
- Docker for local PostgreSQL, Testcontainers, and Compose-based runs

## Architecture

Same rules as Project Service:

```text
HTTP request -> controller -> feature service -> feature repository/integration
```

- Controllers contain HTTP concerns only and never call repositories or integrations.
- External systems live under `integrations`, grouped by job: `config`, `providers`,
  `credentials`, `files` (listing and reading repository files), `projects` (ownership checks
  against Project Service) and `models`.
- Data access shared by several features (linked repositories, project integrations) lives in
  `persistence.repository`; a feature's own queries stay in its feature package.
- JPA entities live in `domain.model` and depend on no controller, service, repository or
  integration.

ArchUnit enforces these boundaries in the test suite.

## Data model

Flyway migrations in `src/main/resources/db/migration` own the `repository_integration` schema:

| Table | Purpose |
| --- | --- |
| `oauth_states` | One-time `state` values that tie an OAuth callback to its project, user and provider |
| `project_integrations` | One row per project and provider; its id keys the stored OAuth credential |
| `code_repositories` | The repository linked for each project and provider; Project Service components refer to it by `repository_id` |

- `project_id` and `owner_user_id` point at Project Service and User Service data, so they have
  no foreign keys.
- Providers (`GITHUB`, `BITBUCKET`) and statuses (`ACTIVE`, `INACTIVE`) are stored as enum names;
  URLs and JSON use the lower-case form (`github`).
- Each project has at most one integration and one linked repository per provider (unique
  constraints). Rows are meant to be updated, not replaced: disconnecting marks the integration
  `INACTIVE` and relinking updates the repository row, so their ids stay stable (SCRUM-139).
- Tokens are not stored in this database. See [Token storage](#token-storage).

## Public endpoints (through the API Gateway)

The browser reaches these only through the gateway, which sends
`/api/v1/projects/*/integrations/**` here ahead of its general Project Service route. The gateway
validates the JWT and replaces any client-sent `X-User-Id` with the resolved Garage user id; it
retries GETs only, so an OAuth callback is never sent twice. Every call checks with Project
Service that the user owns the project, and answers `404` when they don't.

`{provider}` is `github` or `bitbucket`. Paths are under `/api/v1/projects/{projectId}/integrations`.

| Call | Returns |
| --- | --- |
| `GET /` | `[{id, integrationType, provider, externalResourceId, status}]`; `status` is `active` or `inactive` |
| `POST /{provider}/authorize` | `{authorizationUrl}` to send the browser to |
| `POST /{provider}/callback` with `{code, state}` | The connected integration, same shape as the list |
| `PUT /{provider}/repository` with `{fullName: "owner/repository"}` | `{id, name, url, provider, defaultBranch}` |
| `DELETE /{provider}` | `204`; the integration is marked `inactive`, not deleted |
| `GET /repositories` | `{repositories: [{id, name, repositoryUrl, provider, defaultBranch}]}`, the same shape as the internal list below |

The gateway reaches this service as `REPOSITORY_INTEGRATION_SERVICE_URI`; Diagnosis Service uses
`REPOSITORY_SERVICE_URI`. Both point at the same service.

## Internal endpoints for the Diagnosis Service

Paths under `/internal` have no API gateway route, so only other Garage services inside the
network can reach them. Every call needs:

- `X-Internal-Secret`: the shared `INTERNAL_API_SECRET`. With none configured, `/internal` answers
  `503` titled "Internal access refused"; a missing or wrong secret answers `401`.
- `X-User-Id`: the user the call is made for. Before anything else, the service asks Project
  Service (`GET /internal/v1/projects/{projectId}/can-access?userId=...`) whether that user owns
  the project.

| Call | Returns |
| --- | --- |
| `GET /internal/v1/projects/{projectId}/repositories` | `{"repositories": [{id, name, repositoryUrl, provider, defaultBranch}]}`, oldest link first; `provider` is lower-case |
| `GET /internal/v1/projects/{projectId}/repositories/{repositoryId}/files` | `{ref, truncated, files: [{path, size}]}` for the default branch: paths and sizes only |
| `GET /internal/v1/projects/{projectId}/repositories/{repositoryId}/files/content?path=a&path=b` | `{files: [{path, content}], skipped: [{path, reason}]}` |

- Reads take 1 to 20 distinct paths, each a repeated `path` parameter (so a comma stays part of a
  path). Paths that are absolute, contain `..`, backslashes or control characters are refused.
- Limits: 2,000 listed files, 100 KB per file, 400 KB per response and 20 seconds per call. A file
  left out is listed under `skipped` with a reason: `not_found`, `too_large`, `binary`,
  `time_limit`, `response_limit` or `provider_error`. After a provider failure the remaining paths
  are skipped rather than tried.
- Bitbucket tokens about to expire are renewed first (see [Token storage](#token-storage)).

Errors are RFC 9457 problem responses. The Diagnosis Service turns each status into a warning:

| Status | Title | Cause |
| --- | --- | --- |
| 400 | Invalid request | Unsafe or too many paths, a missing header, or an id that is not a UUID |
| 401 | Internal access refused | Missing or wrong `X-Internal-Secret` |
| 404 | Project not found | The project is missing, deleted or someone else's (not told apart) |
| 404 | Repository not found | No repository with that id is linked to the project |
| 409 | Repository credential unavailable | No active integration or stored token, or the provider rejected or would not renew it: reconnect the repository |
| 502 | Provider unavailable | GitHub or Bitbucket failed or was too slow |
| 503 | Internal access refused | No `INTERNAL_API_SECRET` configured here |
| 503 | Project Service unavailable | The ownership check could not be made |
| 503 | Credential store unavailable | Key Vault could not be reached |

### Repository archive (sandbox benchmarking)

`GET /internal/v1/projects/{projectId}/repositories/{repositoryId}/archive?ref=<branch|tag|commit>`
hands the Diagnosis Service the user's real code as a `.tar.gz`, with the same `X-Internal-Secret`
and `X-User-Id` rules as above (the owner check comes first, and nothing is asked of GitHub or
Bitbucket for a project the user does not own). `ref` is optional and defaults to the
repository's default branch.

- The ref is resolved to a commit first, and the archive is of exactly that commit, so the
  commit named in the response is the code that was downloaded, even if someone pushes meanwhile.
- A `200` answers `application/gzip` with a `Content-Length` and these headers:
  `X-Garage-Commit-Sha` (40 hex characters), `X-Garage-Resolved-Ref` (the ref used, the default
  branch if none was given) and `X-Garage-Provider` (`github` or `bitbucket`).
- The archive is stored in a temporary file on the container's own disk before anything is sent,
  so every failure below is a clean status and never a body cut short. The file is deleted once
  the response is written, or at once on a failure.
- Redirects are followed once and only to the providers' own download hosts, and the access token
  is never sent to a different host than the one it was meant for.

Errors use the problem responses above, plus two for archives:

| Status | Title | Cause |
| --- | --- | --- |
| 404 | Ref not found | The branch, tag or commit does not exist (or the repository is gone at the provider) |
| 413 | Archive too large | The archive is bigger than `ARCHIVE_MAX_BYTES`, by its declared size or as it arrived |

## Configuration

Select a profile externally:

```powershell
$env:SPRING_PROFILES_ACTIVE = 'dev-local'
.\mvnw.cmd spring-boot:run
```

`dev` is still accepted as an alias for `dev-local`.

### Profiles

**`dev-local`** connects to the shared `project-postgres` instance used by Project Service and
User Service. Override these defaults when running outside Compose:

- `PROJECT_DB_URL=jdbc:postgresql://localhost:5432/garage_project`
- `PROJECT_DB_USERNAME=garage`
- `PROJECT_DB_PASSWORD=garage`

Tables and Flyway history for this service live in the isolated `repository_integration` schema
on that database (`create-schemas: true`).

**`dev-cloud`** and **`prod`** require `PROJECT_DB_URL`, `PROJECT_DB_USERNAME`, and
`PROJECT_DB_PASSWORD` with no credential defaults. `dev-cloud` reuses the same
`repository_integration` schema settings and keeps the Hikari pool small for hosted PostgreSQL
(`maximum-pool-size: 5`, `minimum-idle: 1`).

### Internal access and Project Service

| Variable | Default | Purpose |
| --- | --- | --- |
| `INTERNAL_API_SECRET` | empty | Shared secret for `/internal`, both ways: the Diagnosis Service sends it here and this service sends it to Project Service. Use the same value on all three (`openssl rand -hex 32`; never commit it). Empty switches `/internal` off. |
| `PROJECT_SERVICE_URI` | `http://project-service:8080` | Where Project Service's ownership check is. In Azure Container Apps use the app name without a port, as Terraform does. |
| `ARCHIVE_MAX_BYTES` | `52428800` (50 MiB) | Largest repository archive passed on to the Diagnosis Service. Keep it the same as the Diagnosis Service's own limit. |
| `ARCHIVE_TIMEOUT` | `60s` | Time allowed for downloading one archive from GitHub or Bitbucket. |

The ownership check waits at most 2 seconds to connect and 3 seconds for an answer, and is not
retried: it runs before a file read's 20-second budget, and the Diagnosis Service waits 25 seconds
for the whole call.

### GitHub and Bitbucket OAuth

| Variable | Default outside `dev-cloud` and `prod` |
| --- | --- |
| `GITHUB_OAUTH_CLIENT_ID` | empty |
| `GITHUB_OAUTH_CLIENT_SECRET` | empty |
| `GITHUB_OAUTH_REDIRECT_URI` | `http://localhost:4200/integrations/callback/github` |
| `BITBUCKET_OAUTH_CLIENT_ID` | empty |
| `BITBUCKET_OAUTH_CLIENT_SECRET` | empty |

- Locally the service starts without them. Put real values in the repository-root `.env` to try
  a connect flow.
- `dev-cloud` and `prod` have no defaults for these five and refuse to start if one is missing.
- Bitbucket ignores the redirect URI and uses the callback URL set on the OAuth consumer.
- Scopes are fixed in `application.yml`: `repo` for GitHub, `repository` for Bitbucket.

### Token storage

`garage.credentials.store` chooses where OAuth tokens are kept. It has no default, so the service
will not start without it.

| Value | Used by | Behaviour |
| --- | --- | --- |
| `in-memory` | `dev-local`, tests | Lost on restart; reconnect the repository afterwards |
| `key-vault` | `dev-cloud`, `prod` | One secret per integration, named `repo-cred-<integration id>` |

- `key-vault` reads the vault address from `REPO_CREDENTIALS_VAULT_URI` and signs in with
  `DefaultAzureCredential`: the managed identity in Azure (`AZURE_CLIENT_ID` names it, and it
  needs the Key Vault Secrets Officer role), or `az login` locally.
- Tests set `in-memory` once in `src/test/resources/config/application.yml`.
- Bitbucket access tokens are refreshed automatically when they are within 60 seconds of
  expiring. GitHub OAuth app tokens do not expire.

`KeyVaultCredentialStoreLiveIT` checks the Key Vault store against a real vault. It is skipped
unless the vault URI is set and is not part of `./mvnw verify`:

```bash
az login
REPO_CREDENTIALS_VAULT_URI=https://<vault-name>.vault.azure.net/ ./mvnw test -Dtest=KeyVaultCredentialStoreLiveIT
```

## Running with Docker Compose

From the repository root:

```powershell
docker compose -f infrastructure/docker/compose.yml config --quiet
docker compose -f infrastructure/docker/compose.yml up --build -d repository-integration-service
docker compose -f infrastructure/docker/compose.yml ps repository-integration-service
```

The service image builds from `backend/repository-integration-service/Dockerfile`, publishes host
port **8083** → container **8080**, and waits for `project-postgres` to become healthy before
starting. It uses the same `garage_project` database as Project Service; only the
`repository_integration` schema is owned by this service.

Compose passes the GitHub and Bitbucket client IDs and secrets and `INTERNAL_API_SECRET` through
from the repository-root `.env`, and sets `PROJECT_SERVICE_URI` to `http://project-service:8080`.
The GitHub redirect URI keeps its localhost default.

To try an internal call from the host (the secret must match `.env`):

```bash
curl -H "X-Internal-Secret: $INTERNAL_API_SECRET" -H "X-User-Id: <user id>" \
  http://localhost:8083/internal/v1/projects/<project id>/repositories
```

Health and readiness (host):

```powershell
curl http://localhost:8083/actuator/health/readiness
```

Readiness includes PostgreSQL connectivity; liveness does not depend on external systems.

## Running locally (without Compose)

```bash
SPRING_PROFILES_ACTIVE=dev-local SERVER_PORT=8083 ./mvnw spring-boot:run
curl localhost:8083/actuator/health/readiness
```

`SERVER_PORT` is optional; the default 8080 collides with the API Gateway when both run outside
Docker. Ensure `project-postgres` is running and reachable at the JDBC URL above.

## Build and quality checks

```bash
./mvnw spotless:apply   # format
./mvnw verify           # tests, Spotless and Checkstyle
```
