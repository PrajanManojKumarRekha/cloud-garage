# Development environments

Angular always runs on your machine. The environment you choose decides where its `/api/**`
requests go.

| Component | `dev-local` | `dev-cloud` | Minikube |
|---|---|---|---|
| Angular | Local, proxy to `http://127.0.0.1:8080` | Local, proxy to the Azure gateway over HTTPS | Local, proxy to `127.0.0.1:8080` via `port-forward` |
| API Gateway | Docker Compose | Azure Container Apps (public HTTPS) | Kubernetes Deployment |
| Project Service | Docker Compose | Azure Container Apps (internal only) | Kubernetes Deployment |
| Redis (rate limiting) | Docker Compose | Azure Container App `redis` (internal TCP) | Kubernetes Deployment |
| Database | One local PostgreSQL server with separate service databases (`public` schemas) | Supabase PostgreSQL (`project_service` schema) | PostgreSQL in the cluster |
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

## `dev-cloud`

Using an already-deployed cloud-dev only requires **Angular: dev-cloud**. The steps below are
for deploying a new backend version.

### Prerequisites

- `az login` to the Garage subscription, plus Docker and Terraform 1.14+.
- Permission to push to `garagedevacrjawa` (AcrPush, Contributor, or Owner).
- For the first apply: permission to create role assignments on the Key Vault (Owner or User
  Access Administrator).
- The Key Vault secret `db-password` in `garage-dev-kv-jawa` holds the Supabase password. To
  rotate it:

  ```powershell
  az keyvault secret set --vault-name garage-dev-kv-jawa --name db-password --value '<password>'
  ```

  Never put the password in a file, `.tfvars`, or a commit. Container Apps reads the versionless
  secret, so restart the project-service revision after rotating it.

### 1. Build and push images

Images are tagged with the git short SHA of the commit you build. Commit first, so the tag
matches the code.

```powershell
$sha = git rev-parse --short HEAD
$acr = 'garagedevacrjawa.azurecr.io'
az acr login --name garagedevacrjawa
docker build -t "$acr/api-gateway:$sha" backend/api-gateway
docker build -t "$acr/project-service:$sha" backend/project-service
docker push "$acr/api-gateway:$sha"
docker push "$acr/project-service:$sha"
```

### 2. Apply Terraform

The cloud-dev root has its own state (`garage/cloud-dev-apps.tfstate`). It only *reads* the shared
platform (resource group, registry, Key Vault, identity) through data sources. It creates its own
standard Container Apps environment, `garage-cloud-dev-cae`, because the platform's
`garage-dev-cae` was automatically migrated to Express mode, which can't run this design. New
environments in this subscription are also created as Express, so the root pins the mode to
`WorkloadProfiles` through the `azapi` provider. On a fresh environment, that conversion
archives and restores it, which takes about 5 minutes. See
[the decision record](../decisions/0001-cloud-dev-public-gateway.md).

If an app create fails with `ExpressEnvironmentFeatureNotSupported`, check the mode:

```powershell
az resource show -g garage-dev-rg -n garage-cloud-dev-cae --resource-type Microsoft.App/managedEnvironments --api-version 2026-07-01 --query properties.environmentMode
```
Quote arguments that contain `=` or `.` in PowerShell.

```powershell
Set-Location infrastructure/terraform-cloud-dev
terraform init '-backend-config=environments/dev.backend.hcl'
terraform plan '-var-file=environments/dev.tfvars' "-var=api_gateway_image_tag=$sha" "-var=project_service_image_tag=$sha" '-out=cloud-dev.tfplan'
terraform apply 'cloud-dev.tfplan'
terraform output api_gateway_url
```

The first plan should show only creates: the `garage-cloud-dev-cae` environment, `api-gateway`,
`project-service`, `redis`, one `Key Vault Secrets User` role assignment scoped to
`db-password`, and a propagation wait.
Later deploys change only the image tags.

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

### Cold starts

`api-gateway` and `project-service` scale to zero when idle (`redis` always keeps one replica).
After idle time, the first request starts the containers. Project-service's JVM, Flyway, and
first Supabase connection can take longer than the gateway's 10s response timeout, so that
first `/api/**` call may return `503`. Refresh after a few seconds. There is no automatic retry
or warm-up.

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
User Service and Diagnosis Service are added once their tickets provide Dockerfiles.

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
