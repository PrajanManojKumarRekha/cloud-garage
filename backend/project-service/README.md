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

The `dev-cloud` and `prod` profiles require all three variables and have no credential defaults.
`dev-cloud` also stores tables and Flyway history in the `project_service` schema.

### Encrypted Credentials (SCRUM-114)

OAuth credentials (GitHub/Bitbucket tokens) are encrypted before storage in `repository_credentials`
table. A 256-bit encryption key is required at startup.

**Local dev setup:**

Generate a local key once:

```bash
openssl rand -hex 32
```

Add to `.env`:

```
GARAGE_CREDENTIALS_ENCRYPTION_KEY=<paste-output-here>
```

Then restart the app. Spring will validate the key format on startup.

**Configuration:**

- Property: `garage.credentials.encryption.key`
- Source: `GARAGE_CREDENTIALS_ENCRYPTION_KEY` environment variable
- Required: Yes (app fails to start without it)
- Key format: 64 hex characters (32 bytes for AES-256)

**Encryption details:**

- Algorithm: AES-256-GCM (authenticated encryption)
- Each token encrypted with random nonce (prevents pattern attacks)
- Encrypted format: base64(nonce || ciphertext || authTag)
- Decryption validates authentication tag (detects tampering)

**Known limitation (final sprint):**

Changing the encryption key invalidates all stored credentials. Workaround: users
re-connect their GitHub/Bitbucket. Key rotation will not be implemented.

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

Readiness includes PostgreSQL connectivity; liveness does not depend on external systems.
