# Garage Project Service

Spring Boot service for Garage project data. This scaffold contains infrastructure only; Project
features, entities, API contracts, and database migrations are intentionally deferred.

## Requirements

- Java 21
- Docker for local PostgreSQL, Redis (`project-redis`), and container verification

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
- Git repository integration (OAuth, provider APIs, credentials, file reads) lives in the separate
  Repository Integration Service; Project Service keeps project ownership checks for internal callers.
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
- Redis at `localhost:6380` (`project-redis` from Docker Compose; separate from Gateway Redis)

The `dev-cloud` and `prod` profiles require all three database variables and have no credential defaults.
`dev-cloud` also stores tables and Flyway history in the `project_service` schema and connects to
Container App `project-redis` for the Get Project Context cache.

### Project context cache

`GET /api/v1/projects/{projectId}/context` caches the assembled response in Redis under
`project-context::{projectId}` (default TTL 10 minutes). Ownership is checked on every request,
including cache hits. Redis is optional: when it is down, requests fall through to PostgreSQL.
Writes that change context schedule an after-commit eviction; a failed eviction disables caching
for that project until eviction succeeds.

| Property / variable | Default | Purpose |
|---|---|---|
| `spring.cache.type` | `redis` | Set `SPRING_CACHE_TYPE=none` to force the PostgreSQL path |
| `spring.cache.redis.time-to-live` | `10m` | Redis entry TTL (`SPRING_CACHE_REDIS_TIME_TO_LIVE`) |
| `spring.cache.cache-names` | `project-context` | Single cache for Get Project Context |
| `SPRING_DATA_REDIS_HOST` / `PORT` | profile-specific | Dedicated Project Redis (not Gateway Redis) |

## Build and quality checks

From this directory:

```powershell
.\mvnw.cmd spotless:apply
.\mvnw.cmd clean verify
```

`verify` enforces Java/Maven versions, formatting, Checkstyle, and architecture tests. Future
feature tests should use the existing Spring Boot test, Web MVC test, Data JPA test, and
Testcontainers dependencies.

## Internal project ownership check

Other Garage services can verify that a user owns a project before acting on their behalf. The
endpoint is under `/internal/v1/...` (not exposed through the API gateway).

Every `/internal/**` request must send the shared secret in the `X-Internal-Secret` header. Set the
same value as `INTERNAL_API_SECRET` on Project Service and on callers
(`openssl rand -hex 32`; never commit it). With no secret configured, `/internal` answers `503`; a
missing or wrong secret answers `401`.

| Call | Returns |
|---|---|
| `GET /internal/v1/projects/{projectId}/can-access?userId={userId}` | `{ "canAccess": true \| false }` |

The user id is passed as the `userId` query parameter (not `X-User-Id`) so internal callers supply
the identity they have already verified.

## Health

Actuator exposes only:

- `/actuator/health`
- `/actuator/health/liveness`
- `/actuator/health/readiness`

With profile `dev-local`, `garage.management.expose-metrics=true` also exposes `/actuator/metrics` and
`/actuator/prometheus` for local Get Project Context investigation. In cloud profiles those endpoints
return 403; health probes stay public.

Custom timers (no project or user tags):

| Metric | Scope |
| --- | --- |
| `garage.project.http` | Complete HTTP request for `GET .../projects/{id}/context` (filters, security, MVC, JSON) |
| `garage.project.context.get` | Get Project Context service-layer work only |
| `garage.project.context.repo.project` | Project ownership lookup |
| `garage.project.context.repo.components` | Component list query |
| `garage.project.context.repo.relationships` | Relationship list query |
| `garage.project.context.repo.environments` | Environment list query |
| `garage.project.context.repo.database_tables` | Database table metadata query |

Example (service on `:8082` with `dev-local`):

```bash
curl -s http://localhost:8082/actuator/metrics/garage.project.context.get
curl -s http://localhost:8082/actuator/prometheus | grep garage_project_context
```

Readiness includes PostgreSQL connectivity; liveness does not depend on external systems.
