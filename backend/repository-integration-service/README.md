# Garage Repository Integration Service

Spring Boot service that will own Garage's connections to GitHub and Bitbucket: OAuth connect
flows, token storage and refresh, repository linking, and internal file reads for Diagnosis
Service. It is being split out of Project Service under SCRUM-113.

The skeleton (SCRUM-116) has database connectivity and container packaging (SCRUM-121) and the
data model (SCRUM-120). SCRUM-138 moved in the GitHub and Bitbucket provider clients and token
storage. The endpoints and file reads arrive in SCRUM-139–141.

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
  `credentials` and `models` (`files` arrives in SCRUM-140).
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

Compose passes the GitHub and Bitbucket client IDs and secrets through from the repository-root
`.env`. The GitHub redirect URI keeps its localhost default.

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
