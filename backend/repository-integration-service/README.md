# Garage Repository Integration Service

Spring Boot service that will own Garage's connections to GitHub and Bitbucket: OAuth connect
flows, token storage and refresh, repository linking, and internal file reads for Diagnosis
Service. It is being split out of Project Service under SCRUM-113.

The skeleton (SCRUM-116) has database connectivity and container packaging (SCRUM-121) and the
data model (SCRUM-120). The moved integration code arrives in SCRUM-138–141.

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
  `credentials`, `files` and `models`.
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
- Tokens are not stored in this database. SCRUM-138 keeps them in memory under `dev-local` and in
  Azure Key Vault under `dev-cloud`.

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
