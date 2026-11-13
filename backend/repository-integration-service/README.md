# Garage Repository Integration Service

Spring Boot service that will own Garage's connections to GitHub and Bitbucket: OAuth connect
flows, token storage and refresh, repository linking, and internal file reads for Diagnosis
Service. It is being split out of Project Service under SCRUM-113.

This is the skeleton (SCRUM-116) with database connectivity and container packaging (SCRUM-121).
Data models and the moved integration code arrive in SCRUM-120 and SCRUM-138–141.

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

ArchUnit enforces these boundaries in the test suite.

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
