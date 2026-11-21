# Development environments

Angular always runs on your machine. The environment you choose decides where its `/api/**`
requests go.

| Component | `dev-local` | `dev-cloud` | Minikube |
|---|---|---|---|
| Angular | Local, proxy to `http://127.0.0.1:8080` | Local, proxy to the Azure gateway over HTTPS | Local, proxy to `127.0.0.1:8080` via `port-forward` |
| API Gateway | Docker Compose | Azure Container Apps (public HTTPS) | Kubernetes Deployment |
| Project Service | Docker Compose | Azure Container Apps (internal only) | Kubernetes Deployment |
| User Service | Docker Compose | Azure Container Apps (internal only) | Not yet deployed |
| Diagnosis Service | Docker Compose | Azure Container Apps (internal only) | Not included |
| Redis (Gateway rate limiting) | Docker Compose `gateway-redis` | Azure Container App `redis` (internal TCP) | Kubernetes Deployment |
| Redis (Project context cache) | Docker Compose `project-redis` (host port 6380) | Azure Container App `project-redis` (internal TCP) | Not yet deployed |
| Database | One local PostgreSQL server with separate service databases (`public` schemas) | Supabase PostgreSQL (`project_service` and `user_service` schemas); Diagnosis database/schema is an external prerequisite, not managed here | PostgreSQL in the cluster |
| Secrets | `infrastructure/docker/.env` (gitignored) | Azure Key Vault | Kubernetes Secret (local-only values) |
| Infrastructure | `infrastructure/docker/compose.yml` | `infrastructure/terraform-cloud-dev/` | `infrastructure/kubernetes/dev/` |
| Spring profile | `dev-local` | `dev-cloud` | `dev-local` |

`dev` is still accepted as an alias for `dev-local`.

The cloud gateway is public and protected by Auth0 only. See
[the decision record](../decisions/0001-cloud-dev-public-gateway.md).

## Switching environments

In Cursor, open the repository root and pick one of these from the **Run and Debug** dropdown:

- **Angular: dev-local** runs `npm run start:dev-local` (the same as `npm start`).
- **Angular: dev-cloud** runs `npm run start:dev-cloud`.

From a terminal in `frontend/garage-web`, run `npm start` or `npm run start:dev-cloud`.
Only one dev server can use port 4200 at a time, so stop one before starting the other.

Both use the development build. Auth0 settings, login, and relative API URLs such as
`/api/v1/projects` are identical in both. Only the proxy target changes.

## `dev-local`

1. Create `infrastructure/docker/.env` (gitignored) with the Auth0 issuer and audience:

   ```text
   JWT_ISSUER_URI="https://dev-o6bi0egy5euafjnh.us.auth0.com/"
   JWT_AUDIENCE="https://garage-project-service"
   ```

2. Start the backend from the repository root:

   ```powershell
   docker compose -f infrastructure/docker/compose.yml up --build -d
   Invoke-RestMethod http://localhost:8080/actuator/health/readiness
   ```

3. Run **Angular: dev-local** and sign in.

### Optional Diagnosis Service Bus emulator

The base Compose stack leaves `DIAGNOSIS_SERVICE_BUS_CONNECTION_STRING` unset, so Diagnosis uses
the existing in-process runner by default. To opt in to Service Bus, add these values to
`infrastructure/docker/.env` (gitignored):

- `DIAGNOSIS_SERVICE_BUS_ACCEPT_EULA=Y` only after accepting the Service Bus emulator and SQL
  Server Linux EULAs.
- `DIAGNOSIS_SERVICE_BUS_SQL_PASSWORD` set to a strong local-only password.
- `DIAGNOSIS_SERVICE_BUS_CONNECTION_STRING` set to the emulator's documented development
  connection string, with `diagnosis-service-bus` as the endpoint host. Do not use an Azure
  namespace connection string here. The emulator's published development key is not an Azure
  credential; keep the connection string in the ignored `.env` file.
- Optionally, `DIAGNOSIS_SERVICE_BUS_CONCURRENCY` and
  `DIAGNOSIS_SERVICE_BUS_LOCK_RENEWAL_SECONDS` (default `1` and `3600`).

The opt-in Compose file is
[`compose.diagnosis-service-bus.yml`](../../infrastructure/docker/compose.diagnosis-service-bus.yml).
Its `Config.json` declares the fixed emulator namespace `sbemulatorns` and the `diagnosis-jobs`
queue. The queue uses a five-minute lock, one-hour TTL, dead-lettering on expiration, and a
maximum delivery count of ten. The emulator container listens on AMQP port 5672 internally and
host port 5673 externally, avoiding the existing RabbitMQ port 5672; its health endpoint is
available at host port 5301.

Start Diagnosis and its dependencies from the repository root:

```powershell
docker compose --env-file infrastructure\docker\.env -f infrastructure\docker\compose.yml -f infrastructure\docker\compose.diagnosis-service-bus.yml up --build -d diagnosis-service
Invoke-RestMethod http://localhost:5301/health
docker compose --env-file infrastructure\docker\.env -f infrastructure\docker\compose.yml -f infrastructure\docker\compose.diagnosis-service-bus.yml logs -f diagnosis-service diagnosis-service-bus
```

In the local application, create a diagnosis, confirm its draft, and verify that it reaches its
results state; the service logs should show worker activity. Stop only the Diagnosis Service and
emulator containers with:

```powershell
docker compose --env-file infrastructure\docker\.env -f infrastructure\docker\compose.yml -f infrastructure\docker\compose.diagnosis-service-bus.yml stop diagnosis-service diagnosis-service-bus diagnosis-service-bus-sql
```

The emulator requires Docker Desktop/WSL on Windows and both EULAs accepted. It is for sequential
development testing only (allow at least 2 GB RAM and 5 GB disk): it does not support Microsoft
Entra ID and its queue/entity data does not persist across emulator restarts. The emulator allows
at most ten concurrent namespace connections, so keep local worker concurrency low. Delivery is
at-least-once, not exactly-once: a send with an ambiguous acknowledgement can be published again,
while the persisted job state prevents a completed job from starting another attempt. A Diagnosis
Service restart re-publishes persisted
`QUEUED`/`RETRYING` jobs, but a broker-only restart does not trigger that recovery until the
Diagnosis Service restarts. Messages expire to the DLQ after one hour. A dead-lettered or expired
message does not itself update a nonterminal database job; inspect the DLQ and restart the service
to invoke pending-job recovery for `QUEUED`/`RETRYING` jobs. `RUNNING` jobs left by a process crash
are not recovered automatically.
See Microsoft's [emulator setup and limitations](https://learn.microsoft.com/azure/service-bus-messaging/test-locally-with-service-bus-emulator)
and [emulator overview](https://learn.microsoft.com/azure/service-bus-messaging/overview-emulator).

## `dev-cloud`

Using an already-deployed cloud-dev only requires **Angular: dev-cloud**. The steps below are
for deploying a new backend version.

### Prerequisites

- `az login` to the Garage subscription, Docker, and Terraform 1.14+. Set
  `ARM_SUBSCRIPTION_ID` from the selected Azure CLI account rather than storing a subscription
  ID in `.tfvars`:

  ```powershell
  $env:ARM_SUBSCRIPTION_ID = (az account show --query id -o tsv)
  ```

- Permission to push to `garagedevacrjawa` (AcrPush, Contributor, or Owner).
- A first-time cloud-dev setup needs permission to create role assignments on the Key Vault
  (Owner or User Access Administrator). SCRUM-122 reuses the existing assignments and must not
  add or change them.
- The cloud-dev Terraform root provisions the Diagnosis Service Bus Standard namespace and
  `diagnosis-jobs` queue, with `Azure Service Bus Data Sender` and `Azure Service Bus Data
  Receiver` roles scoped to that queue for the existing `garage-dev-apps` identity. The
  Container App selects that user-assigned identity with `AZURE_CLIENT_ID`; it uses no Service
  Bus key. The deployment operator needs permission to create these queue-scoped role assignments
  (`Owner`, `User Access Administrator`, or `Role Based Access Control Administrator` at the
  relevant scope). Role assignments can take up to five minutes to propagate.
- The worker must stay at one minimum replica because this Container App has no Service Bus
  queue-triggered scaler. Standard Service Bus is billed; check current regional pricing and
  Azure for Students eligibility rather than assuming this resource is free.
- The Key Vault secret `db-password` in `garage-dev-kv-jawa` holds the Supabase password. To
  rotate it:

  ```powershell
  az keyvault secret set --vault-name garage-dev-kv-jawa --name db-password --value '<password>'
  ```

  Never put the password in a file, `.tfvars`, or a commit. Container Apps reads the versionless
  secret, so restart the relevant service revisions after rotating it.
- Before deploying User Service, verify with the database owner that the configured database
  username and password can connect through the session pooler, create/use the `user_service`
  schema, and run its Flyway migrations (including `pgcrypto` availability). The app reuses the
  existing configured database and `db-password` secret; no new database or credentials are
  provisioned by this deployment.
- Diagnosis Service's database, intended schema, migration role and Alembic migrations are
  separate prerequisites and are not configured by this Terraform deployment. Its three Key Vault
  secrets and the apps identity's per-secret access grants must also be verified; this deployment
  does not create secret values or role assignments.
- The operator needs permission to push images to ACR. The Container Apps identity's `AcrPull`
  permission is for runtime image pulls, not operator image pushes.

### 1. Build and push images

Build and push a new image only when intentionally releasing that service. Each example below
uses the commit's short SHA with an `-amd64` suffix, and both images must target `linux/amd64`.
Building a new image is separate from deploying an already available image. For a Diagnosis-only
deployment, do not run the User Service build; reuse its existing `4798318-amd64` tag. The current
User Service and Diagnosis Service tags are both `4798318-amd64`; the existing API Gateway and
Project Service tags are both `0f6fe39`.

```powershell
$sha = git rev-parse --short HEAD
$newUserTag = "${sha}-amd64"
$acr = 'garagedevacrjawa.azurecr.io'
az acr login --name garagedevacrjawa
docker buildx build --platform linux/amd64 --push -t "$acr/user-service:$newUserTag" backend/user-service
docker buildx imagetools inspect "$acr/user-service:$newUserTag"
```

Only when intentionally building a new Diagnosis Service image:

```powershell
$sha = git rev-parse --short HEAD
$newDiagnosisTag = "${sha}-amd64"
$acr = 'garagedevacrjawa.azurecr.io'
az acr login --name garagedevacrjawa
# Run from the repository root. Diagnosis needs contracts/ from the build context.
docker buildx build --platform linux/amd64 -f backend/diagnosis-service/Dockerfile -t "$acr/diagnosis-service:$newDiagnosisTag" .
docker push "$acr/diagnosis-service:$newDiagnosisTag"
docker buildx imagetools inspect "$acr/diagnosis-service:$newDiagnosisTag"
```

Azure Container Apps requires the Linux AMD64 image platform for this deployment; an ARM64
image built on an ARM64 machine will not run there. Confirm the pushed image's platform in the
`imagetools inspect` output before deploying.

### 2. Apply Terraform

Before deployment, make sure the SCRUM-122 User Service and SCRUM-123 Diagnosis Service
Terraform changes are synchronized in the same branch. They share `variables.tf`, `locals.tf`,
`api_gateway.tf`, `outputs.tf`, and this document, and use the same cloud-dev Terraform state.
Do not plan or apply this branch against that state while SCRUM-122 resources are absent from its
configuration; Terraform could otherwise remove an already-managed User Service or its Gateway
configuration. Review the saved plan for both service deployments and include both
`user_service_image_tag` and `diagnosis_service_image_tag` in the plan inputs.

The cloud-dev root has its own state (`garage/cloud-dev-apps.tfstate`). It only *reads* the shared
platform (resource group, registry, Key Vault, identity) through data sources. It manages the
separate standard Container Apps environment `garage-cloud-dev-cae`; SCRUM-122 reuses the
existing environment and must not recreate or replace it. The environment is separate because
the platform's `garage-dev-cae` was automatically migrated to Express mode, which can't run this
design. New environments in this subscription are also created as Express, so the root pins the
mode to `WorkloadProfiles` through the `azapi` provider. On a fresh environment, that conversion
archives and restores it, which takes about 5 minutes. See
[the decision record](../decisions/0001-cloud-dev-public-gateway.md).

If an app create fails with `ExpressEnvironmentFeatureNotSupported`, check the mode:

```powershell
az resource show -g garage-dev-rg -n garage-cloud-dev-cae --resource-type Microsoft.App/managedEnvironments --api-version 2026-07-01 --query properties.environmentMode
```
Quote arguments that contain `=` or `.` in PowerShell.

```powershell
Set-Location infrastructure/terraform-cloud-dev
$env:ARM_SUBSCRIPTION_ID = (az account show --query id -o tsv)
terraform init '-backend-config=environments/dev.backend.hcl'
# Reuse the verified current ACR tags. A Diagnosis-only deployment does not rebuild User Service.
$gatewayTag = '0f6fe39'
$projectTag = '0f6fe39'
$userTag = '4798318-amd64'
$diagnosisTag = '4798318-amd64'
# Supply versionless Key Vault secret URIs, not secret contents or a database URL.
$diagnosisDatabaseUrlSecretId = '<versionless Key Vault secret URI>'
$diagnosisGeminiApiKeySecretId = '<versionless Key Vault secret URI>'
$diagnosisOpenAiApiKeySecretId = '<versionless Key Vault secret URI>'
terraform plan '-var-file=environments/dev.tfvars' `
  "-var=api_gateway_image_tag=$gatewayTag" `
  "-var=project_service_image_tag=$projectTag" `
  "-var=user_service_image_tag=$userTag" `
  "-var=diagnosis_service_image_tag=$diagnosisTag" `
  "-var=diagnosis_database_url_secret_id=$diagnosisDatabaseUrlSecretId" `
  "-var=diagnosis_gemini_api_key_secret_id=$diagnosisGeminiApiKeySecretId" `
  "-var=diagnosis_openai_api_key_secret_id=$diagnosisOpenAiApiKeySecretId" `
  '-var=diagnosis_service_min_replicas=1' `
  '-out=cloud-dev.tfplan'
terraform apply 'cloud-dev.tfplan'
terraform output api_gateway_url
terraform output user_service_internal_fqdn
terraform output diagnosis_service_internal_fqdn
terraform output diagnosis_service_bus_namespace_fqdn
terraform output diagnosis_service_bus_queue_name
```

`environments/dev.tfvars` supplies the existing non-secret infrastructure, database, and JWT
settings. `ARM_SUBSCRIPTION_ID` is read from the selected Azure CLI account and is not stored in
that file. The plan above reuses the verified deployed tags; if deploying a newly built image,
change only that service's Terraform image-tag input to its new ACR tag. Do not change the
User Service tag for a Diagnosis-only deployment.

Review the saved plan before applying. The Diagnosis Service Container App, its Service Bus
namespace and queue, its queue-scoped sender/receiver role assignments, its gateway variable,
and its internal endpoint and namespace outputs are expected. Before applying, verify the planned
namespace is not already owned by another resource. If it exists, determine its owner and import it
into the correct state if appropriate; do not create a second unmanaged copy. Preserve the existing User Service
resource and its gateway variable; do not allow an unexpected deletion or replacement. There
should be no new Key Vault role assignments and no changes to the shared platform, existing
Container Apps environment, ACR, managed identity, or Key Vault. Check for unexpected changes to
the Container Apps environment or its Log Analytics association, and investigate any unexpected
replacement or deletion, especially of the Gateway, Project Service, or User Service. Later
deploys should change only image tags.

Before creating the app, ensure the PostgreSQL database and intended schema exist, the configured
database role can create the migration objects, and the Alembic migrations have been applied.
`DIAGNOSIS_DATABASE_URL` must use the `postgresql+psycopg` driver and name the database; the
migrations do not configure a custom schema, so verify the role's default schema and privileges.
The image contains the migrations, but the web container does not run them on startup. Run
`python -m alembic upgrade head` once through an approved one-off migration runner configured
with the same Key Vault-backed `DIAGNOSIS_DATABASE_URL`; do not put the database URL in a command
line or run migrations on every app restart.

Required new Terraform inputs are `diagnosis_service_image_tag`,
`diagnosis_database_url_secret_id`, `diagnosis_gemini_api_key_secret_id`, and
`diagnosis_openai_api_key_secret_id`. The optional worker settings
`diagnosis_service_bus_concurrency` and `diagnosis_service_bus_lock_renewal_seconds` default to
`1` and `3600`; the queue name is `diagnosis-jobs`. `diagnosis_service_min_replicas` must remain
`1` because the worker has no queue-triggered scaler. The three secret-ID inputs identify existing
Key Vault secrets; they are not secret values. The cloud-dev apps identity must have
`Key Vault Secrets User` access scoped to each referenced secret. Confirm the secret names, URI
versions, role grants, ACR image availability, database/schema, migration privileges, and
Service Bus subscription/SKU availability and cost with the team before applying.

If `api_gateway_url` ever differs from the target in `frontend/garage-web/proxy.dev-cloud.json`
(for example, after the environment is recreated), update that file.

### 3. Verify

```powershell
$gw = terraform output -raw api_gateway_url

# Gateway is up (and reached Redis):
Invoke-RestMethod "$gw/actuator/health/readiness"

# Unauthenticated and invalid-token requests are rejected (expect 401):
curl.exe -s -o NUL -w "%{http_code}`n" "$gw/api/v1/projects"
curl.exe -s -o NUL -w "%{http_code}`n" -H "Authorization: Bearer invalid" "$gw/api/v1/projects"

# Route inspection is not public (expect 401 or 403):
curl.exe -s -o NUL -w "%{http_code}`n" "$gw/actuator/gateway/routes"

# project-service is internal-only (expect a DNS or connection failure):
curl.exe -s -m 10 "https://$(terraform output -raw project_service_internal_fqdn)/actuator/health"

# No secret value in state (expect only the secret name and versionless ID):
terraform state pull | Select-String 'db-password'
```

Authenticated check: run **Angular: dev-cloud**, sign in, and open the project list. In the
browser's network tab, `/api/v1/projects` should return `200`. To call the gateway directly,
copy the `Authorization: Bearer ...` value from that request:

```powershell
curl.exe -s -H "Authorization: Bearer <token>" "$gw/api/v1/projects"
```

In the Supabase SQL editor, tables and `flyway_schema_history` appear under the
`project_service` schema.

### User Service and identity resolution

The internal User Service uses the existing Supabase session-pooler settings and password secret.
Its `dev-cloud` profile directs Flyway and Hibernate to `user_service`; verify in Supabase that
the migrations and `flyway_schema_history` are under that schema. Readiness includes database
health. Do not treat a healthy process alone as proof that the DB login has the required schema
and migration privileges.

The service's internal endpoint is not reachable from a developer machine. Confirm the Container
App revision's startup, liveness, and readiness probes are passing in the Azure portal, and review
its container logs if startup fails:

```powershell
az containerapp logs show -n user-service -g garage-dev-rg --follow
```

With the cloud gateway and User Service running, use the normal Angular `dev-cloud` sign-in flow
with a valid JWT. `PUT /api/v1/users/me` should return the Garage user for the authenticated
issuer/subject; repeating it should resolve the same user. Then call a Project Service API through
the gateway and verify it succeeds for that identity. The gateway's existing
`ResolveUserIdentity` filter calls User Service with the bearer token and forwards the returned
Garage UUID to the downstream service. The `dev-cloud` profile retains its existing fixed
`X-User-Id` override, but identity-resolved routes replace that header with the User Service
result; verify the downstream request uses that real resolved Garage UUID. Also confirm
unauthenticated requests are rejected. Avoid printing or storing bearer tokens in command output.

Account-deletion outbox publishing remains disabled in cloud. Account-deletion requests may write
database jobs and outbox events, but no message publisher is deployed to process them; do not
consider that workflow operational as part of this deployment.

### Repository Integration Service

The Repository Integration Service keeps internal-only ingress (`external_enabled = false`). Browsers
reach its `/api/v1/projects/{projectId}/integrations/**` endpoints only through the API Gateway
(SCRUM-141), which calls it at `REPOSITORY_INTEGRATION_SERVICE_URI=http://repository-integration-service`.
The gateway never routes its `/internal` endpoints. It uses the same Postgres database as Project
Service and User Service, with its own `repository_integration` schema, which Flyway creates on
startup.

Since SCRUM-140 the Diagnosis Service reads linked repositories and their files from it
(`REPOSITORY_SERVICE_URI=http://repository-integration-service`), and it checks project ownership
with Project Service (`PROJECT_SERVICE_URI=http://project-service`). Terraform gives it the same
`internal-api-secret` Key Vault secret as the other two services, through the shared `apps` identity.

When deploying a new Repository Integration Service version, include its `repository_integration_service_image_tag`
in the Terraform plan command:

```powershell
$sha = git rev-parse --short HEAD
$repositoryIntegrationTag = "${sha}-amd64"
terraform plan '-var-file=environments/dev.tfvars' "-var=repository_integration_service_image_tag=$repositoryIntegrationTag" '-out=cloud-dev.tfplan'
```

Verify the deployment plan includes only the `repository-integration-service` Container App changes,
the expected image tag, and the shared `db-password` secret reference. Then apply:

```powershell
terraform apply 'cloud-dev.tfplan'
terraform output repository_integration_service_internal_fqdn
```

Verify health and readiness (internal-only, not directly reachable from your machine):

```powershell
az containerapp logs show -n repository-integration-service -g garage-dev-rg --follow
```

Confirm the Container App revision's startup, liveness, and readiness probes are passing in the
Azure portal. In the logs, verify Flyway created the `repository_integration` schema and applied
its migrations successfully.

**Verified locally (SCRUM-141, 2026-11-21):** with the full Compose stack, GitHub and Bitbucket
connected through the API Gateway, a repository was linked for each, a component with a source
path was added, and a diagnosis read that component's files with no "Some repository code wasn't
used" warning. Every `/integrations` call reached Repository Integration Service, none reached
Project Service, and `/internal` through the gateway answered `401`.

**Still deferred for cloud-dev:** the GitHub and Bitbucket OAuth secrets
(`github-oauth-client-id`, `github-oauth-client-secret`, `bitbucket-oauth-client-id`,
`bitbucket-oauth-client-secret`) do not exist in `garage-dev-rc-jawa` yet, and
`repository_integration_service.tf` does not pass them. `dev-cloud` refuses to start without them.
Re-add the secret definitions and environment variables using the removed block in commit 5cd61c5
as the reference, then deploy new Repository Integration Service, Diagnosis Service and API
Gateway images (the running ones predate SCRUM-140) and repeat the check above against cloud-dev.

### Diagnosis Service

For Diagnosis Service, the gateway's existing health route rewrites to `/health`:

```powershell
Invoke-RestMethod -Uri "$gw/api/v1/diagnoses/health" -Headers @{ Authorization = "Bearer $accessToken" }
```

Diagnosis's `/health` endpoint is liveness only: successful probes and the Gateway health route
do not verify PostgreSQL connectivity, applied migrations, or AI provider credentials. Once the
database and migrations are ready, verify an authenticated project diagnosis route using a
project owned by the signed-in user. LLM-backed drafting additionally requires usable Gemini and
OpenAI credentials.

Repository-file retrieval also requires the same `INTERNAL_API_SECRET` on the Diagnosis Service,
the Repository Integration Service and Project Service. The latter two refuse every `/internal`
call when it is absent, and the Diagnosis Service then reads no repository files (each diagnosis
gets a warning instead). Sandbox execution is disabled by default and needs the separate
SCRUM-146 work; its archive endpoint (SCRUM-147) is not implemented.

In cloud-dev, diagnosis jobs use the `diagnosis-jobs` Service Bus queue. The Container App uses
the existing `garage-dev-apps` user-assigned identity, selected by `AZURE_CLIENT_ID`, with only
the queue-scoped `Azure Service Bus Data Sender` and `Azure Service Bus Data Receiver` roles.
Local authentication is disabled on the namespace. Keep the Diagnosis Service at one minimum
replica: this Container App has no queue-triggered scaler. The queue's one-hour TTL dead-letters
expired messages, and the broker dead-letters messages after ten deliveries. The existing
persisted application retry policy runs up to three attempts with its scheduled delays inside a
delivery; unexpected execution/settlement failures are abandoned for broker redelivery. Delivery
is at-least-once, not exactly-once; persisted job state prevents a completed job from starting a
second attempt. Invalid
messages are dead-lettered immediately. The application restarts re-publish persisted
`QUEUED`/`RETRYING` jobs, but `RUNNING` jobs left by a process crash are not recovered
automatically. Monitor the queue DLQ and the service logs; a dead-lettered/expired queue message
does not itself update the persisted job status.

Diagnosis Service is not included in the current Minikube manifests, and SCRUM-91 does not add a
Minikube deployment or Azure Service Bus credentials there. The Minikube environment therefore
remains unchanged; any future Diagnosis deployment without Service Bus settings will use the
existing in-process runner.

### Cold starts

`api-gateway` and `project-service` scale to zero when idle (`redis` and `project-redis` always keep one replica).
After idle time, the first request starts the containers. Project-service's JVM, Flyway, and
first Supabase connection can take longer than the gateway's 10s response timeout, so that
first `/api/**` call may return `503`. The identity-resolution filter itself times out after two
seconds; a cold User Service start or database migration/connection can therefore make identity
resolution fail before the service is ready. Refresh after a few seconds. There is no automatic
retry or warm-up.

Before a demo, sign in and load the project list once, then wait for it to succeed. To keep
project-service warm for a while:

```powershell
az containerapp update -n project-service -g garage-dev-rg --min-replicas 1
# afterwards (the next terraform apply also resets it):
az containerapp update -n project-service -g garage-dev-rg --min-replicas 0
```

### Logs

No Log Analytics workspace is attached, but console logs can be streamed:

```powershell
az containerapp logs show -n api-gateway -g garage-dev-rg --follow
az containerapp logs show -n project-service -g garage-dev-rg --follow
az containerapp logs show -n project-service -g garage-dev-rg --type system
```

## Minikube

Minikube is a separate local workflow. It doesn't replace Docker Compose, and it uses none of
the Azure resources. It currently runs the API Gateway, Project Service, PostgreSQL, and Redis.
User Service has a Dockerfile, but neither User Service nor Diagnosis Service is included in this
Minikube deployment.

```powershell
minikube start
docker build -t garage/api-gateway:dev backend/api-gateway
docker build -t garage/project-service:dev backend/project-service
minikube image load garage/api-gateway:dev
minikube image load garage/project-service:dev
kubectl apply -f infrastructure/kubernetes/dev/
kubectl rollout status deployment/project-postgres
kubectl rollout status deployment/gateway-redis
kubectl rollout status deployment/project-service
kubectl rollout status deployment/api-gateway
kubectl port-forward service/api-gateway 8080:8080
```

Services find each other through Kubernetes Service DNS (`project-service`, `gateway-redis`,
`project-postgres`). `api-gateway-config.yaml` holds the gateway's profile, Auth0 issuer and
audience, and upstream names. With the port-forward running, **Angular: dev-local** works
against Minikube, because both use `127.0.0.1:8080`. Stop Compose first if it's using port 8080.

```powershell
Invoke-RestMethod http://localhost:8080/actuator/health/readiness
curl.exe -s -o NUL -w "%{http_code}`n" http://localhost:8080/api/v1/projects   # 401
kubectl exec deploy/api-gateway -- curl -s http://project-service:8080/actuator/health
```

Clean up with `kubectl delete -f infrastructure/kubernetes/dev/` or `minikube delete`.
