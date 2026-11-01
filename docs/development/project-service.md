# Project Service development and deployment

This guide covers the infrastructure scaffold only. It does not provision a production database,
registry, cluster, or secrets.

## Local Java development

Run PostgreSQL and then start the service with the `dev-local` profile (`dev` is still accepted
as an alias):

```powershell
docker compose -f infrastructure/docker/compose.yml up -d project-postgres

$env:SPRING_PROFILES_ACTIVE = 'dev-local'
backend\project-service\mvnw.cmd spring-boot:run
```

The shared local PostgreSQL container hosts separate `garage_project` and `garage_user` databases.
Each service connects to its own database and maintains its own Flyway migration history.

Use `PROJECT_DB_URL`, `PROJECT_DB_USERNAME`, and `PROJECT_DB_PASSWORD` to override the development
defaults.

## Docker Compose

From the repository root:

```powershell
docker compose -f infrastructure/docker/compose.yml up --build -d
Invoke-RestMethod http://localhost:8081/actuator/health/readiness
docker compose -f infrastructure/docker/compose.yml down
```

PostgreSQL is exposed on local port `5432` by default. If that port is occupied:

```powershell
$env:PROJECT_DB_PORT = '55432'
docker compose -f infrastructure/docker/compose.yml up --build -d
```

The named volume preserves database data. Use `down -v` only when deleting that data is
intentional.

## Minikube development

Requirements: Docker, Minikube, and kubectl.

```powershell
docker build -t garage/project-service:dev backend/project-service
minikube start
minikube image load garage/project-service:dev
kubectl apply -f infrastructure/kubernetes/dev/
kubectl rollout status deployment/project-postgres
kubectl rollout status deployment/project-service
kubectl port-forward service/project-service 8081:8080
```

In another terminal:

```powershell
Invoke-RestMethod http://localhost:8081/actuator/health/liveness
Invoke-RestMethod http://localhost:8081/actuator/health/readiness
```

Useful diagnostics:

```powershell
kubectl get pods,services,persistentvolumeclaims
kubectl describe deployment/project-service
kubectl logs deployment/project-service
```

The development PostgreSQL credentials committed in `postgres.yaml` are local-only and must never
be reused outside the Minikube environment.

## Azure shared development cluster

The shared Container Apps environment, registry, and Key Vault are defined in
`infrastructure/terraform/` and documented in
[azure-terraform.md](../cloud-environments/azure-terraform.md). Dev uses the Consumption
environment `garage-dev-cae` in `northcentralus`. The project-service Container App is deployed
into the standard environment `garage-cloud-dev-cae`, created by
`infrastructure/terraform-cloud-dev/`, with the `dev-cloud` profile and internal-only ingress. It uses Supabase through the session pooler (`sslmode=require`), stores its tables in
the `project_service` schema, and reads its password from the Key Vault secret `db-password`.
See [environments.md](environments.md). Kubernetes manifests under `infrastructure/kubernetes/`
target local Minikube, not Azure.

## Production preparation

Production uses an external managed PostgreSQL database. No production PostgreSQL workload or
credential values are committed.

1. Build, scan, and push the Project Service image to the approved registry.
2. Replace `garage.azurecr.io/project-service:0.1.0` with the immutable release tag or digest.
3. Provision a `project-service-secrets` Secret in the deployment namespace through the approved
  secret manager. It must expose `database-url`, `database-username`, and `database-password`.
4. Validate before applying:

```powershell
kubectl apply --dry-run=client -f infrastructure/kubernetes/prod/
kubectl diff -f infrastructure/kubernetes/prod/
kubectl apply -f infrastructure/kubernetes/prod/
kubectl rollout status deployment/project-service
```

For a disposable non-production namespace, a compatible Secret can be created without writing a
manifest to disk:

```powershell
kubectl create secret generic project-service-secrets `
  --from-literal=database-url='<managed-postgresql-jdbc-url>' `
  --from-literal=database-username='<username>' `
  --from-literal=database-password='<password>'
```

Do not place real values in shell history in production; use the platform's secret manager.

## Repository OAuth integrations

A project can connect to GitHub and Bitbucket through OAuth and link one repository per provider.
Access tokens are never stored in PostgreSQL: they live in the configured `CredentialStore`
(in-memory locally, Azure Key Vault with the `dev-cloud` profile).

### Endpoints

All endpoints require the `X-User-Id` header (set by the gateway from the JWT). `{provider}` is
`github` or `bitbucket`. Paths are under `/api/v1/projects/{projectId}/integrations`.

| Method | Path | Body | Response |
|---|---|---|---|
| `GET` | (base path) | none | `200`: every integration with its `status` |
| `POST` | `/{provider}/authorize` | none | `200`: `{ "authorizationUrl": "..." }` |
| `POST` | `/{provider}/callback` | `{ "code": "...", "state": "..." }` | `200`: the integration, `status: active` |
| `PUT` | `/{provider}/repository` | `{ "fullName": "owner/repo" }` | `200`: the linked repository |
| `DELETE` | `/{provider}` | none | `204`: token deleted, `status: inactive` |

### Flow

1. The frontend calls `authorize` and sends the browser to `authorizationUrl`.
2. The provider redirects the browser to the frontend at
   `/integrations/callback/{provider}?code=...&state=...`. The redirect goes to the frontend, not
   the backend, because a browser redirect cannot carry the JWT that the gateway requires.
3. The frontend posts `code` and `state` to `callback`. The `state` is single-use, expires after
   10 minutes, and must match the project, user, and provider that requested it.
4. The frontend calls `PUT .../repository`. The service fetches the repository from the provider
   with the stored token, which proves the user can access it.

The token belongs to whoever approves the consent screen, so a user can only link repositories
their own GitHub or Bitbucket account can access.

Errors use the standard problem responses: `400` for invalid input or a repository the token
cannot see, `404` for an unknown project or a missing or disconnected integration, and `502` when
the provider cannot be reached.

### Local setup

Each developer registers their own OAuth apps for local development. Never share a client secret
in chat, tickets, or pull requests.

1. Create a GitHub OAuth App (Settings > Developer settings > OAuth Apps) with the callback URL
   `http://localhost:4200/integrations/callback/github`.
2. Create a Bitbucket OAuth client (workspace Settings > OAuth clients) with the callback URL
   `http://localhost:4200/integrations/callback/bitbucket`, the Authorization code and Refresh
   token grants, and the Repositories: Read permission. A client in the team workspace
   `cs3398-jawa-f26` can be managed by any workspace admin.
3. Copy `.env.example` to `.env` at the repository root and fill in:
   - `GITHUB_OAUTH_CLIENT_ID`, `GITHUB_OAUTH_CLIENT_SECRET`, `BITBUCKET_OAUTH_CLIENT_ID`, and
     `BITBUCKET_OAUTH_CLIENT_SECRET`.
   - `INTERNAL_API_SECRET`, generated with `openssl rand -hex 32`. The Diagnosis Service uses it
     to read the linked repository's files through the Project Service. If it is empty, a
     diagnosis runs without the code and shows a warning.
   - `DIAGNOSIS_GEMINI_API_KEY`, `DIAGNOSIS_OPENAI_API_KEY`, or both. Gemini is tried first and
     OpenAI is the fallback. With only the placeholder values, every diagnosis fails.

   `.env` is gitignored; confirm with `git check-ignore .env`.
4. Start the whole stack from the repository root. Pass the file explicitly, because the Compose
   file lives in another directory:

```powershell
docker compose --env-file .env -f infrastructure/docker/compose.yml up --build -d
```

5. In a second terminal, start the frontend against the local stack, then open
   `http://localhost:4200` and sign in:

```powershell
cd frontend/garage-web
npm install
npm run start:dev-local
```

Override the callback URLs with `GITHUB_OAUTH_REDIRECT_URI` and `BITBUCKET_OAUTH_REDIRECT_URI`.
They must match the URLs registered with each provider.

If `user-service` keeps restarting with `database "garage_user" does not exist`, the PostgreSQL
volume was created before the init script existed. Create the database once:

```powershell
Get-Content infrastructure/docker/postgres/init/01-create-user-database.sql |
  docker compose -f infrastructure/docker/compose.yml exec -T project-postgres psql -U garage -d postgres
```

If sign-in then reports "Unknown or invalid refresh token", clear the site data for
`localhost:4200` and sign in again.

### Using it from the web app

1. Open a project, then **Settings > Integrations**, and select **Connect GitHub** or
   **Connect Bitbucket**. Approve the consent screen; you return to the Integrations page.
2. Enter the repository as `owner/repo` (for Bitbucket, `workspace/repo-slug`) and select
   **Link repository**.
3. On the project **Overview**, select **Add component**. Choose the linked repository and set the
   **Source path** to the folder or file that the diagnosis should read, such as `src` or
   `README.md`.
4. Open **Predeployment** in the project sidebar and select **Run diagnosis**. Enter a goal,
   review the generated specification, and select **Confirm and run**.
5. The recommendations appear when the run completes. The latest completed run also fills the
   Predeployment dashboard and the Overview's *Latest findings*. Every run is listed under
   **History**.

Once any component on a repository has a source path, a diagnosis reads only the files under the
source paths of that repository's components. Root-level setup files such as `README.md` and
`package.json` are read only when none of its components has one. The benchmark fields show *Not
measured yet*: diagnoses do not run sandbox benchmarks yet.

### Provider notes

- The in-memory credential store is cleared when the service restarts. After a restart,
  integrations still show `active`, but linking a repository or reading its files for a
  diagnosis fails until the user selects **Reconnect** on the Integrations page.
- GitHub tokens do not expire.
- Bitbucket access tokens last two hours and are refreshed automatically shortly before expiry.
  Bitbucket rotates refresh tokens: each refresh returns a new one, which is saved. A refresh
  token unused for three months expires, and the user must reconnect.
- Bitbucket authorization codes are signed JWTs of about 1,100 characters. The callback accepts
  codes up to 4,096 characters.

### Deployment

GitHub OAuth Apps and Bitbucket OAuth clients each allow one callback URL, so every environment
needs its own app. For deployed environments, register team-owned apps (a team GitHub
organization and the `cs3398-jawa-f26` Bitbucket workspace) with the deployed frontend's callback
URLs. The Azure `dev-cloud` deployment does not provision the OAuth client ID and secret yet; they
must be stored in Key Vault and passed to the Container App before the integration is used in
the cloud.

## Health behavior

- Startup and liveness use `/actuator/health/liveness`, which does not depend on PostgreSQL.
- Readiness uses `/actuator/health/readiness`, which includes PostgreSQL and removes an unhealthy
instance from service traffic without creating a database-outage restart loop.

