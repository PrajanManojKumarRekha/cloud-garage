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

## Health

Actuator exposes only:

- `/actuator/health`
- `/actuator/health/liveness`
- `/actuator/health/readiness`

Readiness includes PostgreSQL connectivity; liveness does not depend on external systems.
