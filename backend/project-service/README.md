# Garage Project Service

Spring Boot service for Garage project data. This scaffold contains infrastructure only; Project
features, entities, API contracts, and database migrations are intentionally deferred.

## Requirements

- Java 21
- Docker for local PostgreSQL and container verification

Maven is provided by the wrapper.

## Architecture

Code is organized by use case. A feature such as `createproject` owns its `service`, `repository`,
`model`, `dto`, and `mapper` packages.

```text
HTTP request -> controller -> feature service -> feature repository/integration
```

- Controllers contain HTTP concerns only and never call repositories.
- Feature services own workflow and transaction boundaries.
- Feature repositories own only that use case's database access.
- External systems belong under `integrations`, grouped by job: `config` (provider properties and
  HTTP client setup), `providers` (GitHub and Bitbucket adapters), `credentials` (storage, refresh
  and token parsing), `files` (listing and reading repository files) and `models` (provider-neutral
  data shapes). The providers still make their own HTTP calls. Extracting `GitHubClient` and
  `BitbucketClient` out of them is a possible later improvement.
- `shared` is reserved for code already reused across features.
- Java package names are lowercase without hyphens, for example `createproject`.

ArchUnit enforces the key package boundaries during `verify`.

## Configuration

Select a profile externally:

```powershell
$env:SPRING_PROFILES_ACTIVE = 'dev-local'
.\mvnw.cmd spring-boot:run
```

`dev` is still accepted as an alias for `dev-local`.

The `dev-local` profile uses these overridable defaults:

- `PROJECT_DB_URL=jdbc:postgresql://localhost:5432/garage_project`
- `PROJECT_DB_USERNAME=garage`
- `PROJECT_DB_PASSWORD=garage`

The `dev-cloud` and `prod` profiles require all three variables and have no credential defaults.
`dev-cloud` also stores tables and Flyway history in the `project_service` schema.

## Build and quality checks

From this directory:

```powershell
.\mvnw.cmd spotless:apply
.\mvnw.cmd clean verify
```

`verify` enforces Java/Maven versions, formatting, Checkstyle, and architecture tests. Future
feature tests should use the existing Spring Boot test, Web MVC test, Data JPA test, and
Testcontainers dependencies.

## Internal repository file access (Diagnosis Service)

Two read-only endpoints let the Diagnosis Service read the source code of a project's linked
GitHub or Bitbucket repository, using the project's stored credential. They live under
`/internal/v1/...`, which the API gateway has no route for, so they are reachable from inside the
cluster but not by users. They still require `X-User-Id` and check that the caller owns the project.

Every `/internal/**` request must also send the shared secret in the `X-Internal-Secret` header.
Set the same value as `INTERNAL_API_SECRET` on Project Service and on the services that call it
(generate one with `openssl rand -hex 32`; never commit it). The secret is compared in constant
time and never logged. With no secret configured, `/internal` answers `503` to everyone; a missing
or wrong secret answers `401`.

| Call | Returns |
|---|---|
| `GET /internal/v1/projects/{projectId}/repositories/{repositoryId}/files` | `{ref, truncated, files: [{path, size}]}` for the default branch (paths only, at most 2,000) |
| `GET .../files/content?path=a.py&path=b.py` | `{files: [{path, content}], skipped: [{path, reason}]}` |

- Reading takes at most 20 distinct paths, 300 characters each, and returns at most 400 KB of text
  within a 20 second budget. A file is skipped, not an error, when it is missing (`not_found`),
  over 100 KB (`too_large`), not text (`binary`), or when a limit was reached (`response_limit`,
  `time_limit`, `provider_error`).
- Errors: `404` project or repository not found for this caller, `409` no connected credential or
  the hosting provider rejected it (401/403) or the stored connection could not be renewed (reconnect
  the repository), `400` bad or too many paths or a repository the provider cannot show (404),
  `502` the provider failed or is throttling (429).
- The credential never leaves Project Service and file contents are not logged.
- Azure Repos is not supported.

## Health

Actuator exposes only:

- `/actuator/health`
- `/actuator/health/liveness`
- `/actuator/health/readiness`

Readiness includes PostgreSQL connectivity; liveness does not depend on external systems.
