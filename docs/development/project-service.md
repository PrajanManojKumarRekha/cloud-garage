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

## Internal project ownership

Other Garage services (for example Repository Integration Service) call
`GET /internal/v1/projects/{projectId}/can-access?userId={userId}` with `X-Internal-Secret`
(`INTERNAL_API_SECRET`, generated with `openssl rand -hex 32`). The response is
`{ "canAccess": true | false }`. The user id is a query parameter, not `X-User-Id`, so callers pass
the identity they have already verified.

Git repository OAuth, metadata CRUD, and file reads are implemented in Repository Integration
Service (SCRUM-116), not Project Service.

## Health behavior

- Startup and liveness use `/actuator/health/liveness`, which does not depend on PostgreSQL.
- Readiness uses `/actuator/health/readiness`, which includes PostgreSQL and removes an unhealthy
instance from service traffic without creating a database-outage restart loop.

