# API Gateway development and deployment

This guide covers the infrastructure scaffold only. It does not provision production auth, a
registry, cluster, or secrets.

## Local Java development

The gateway has no database of its own. Start it after `project-service` is already running:

```powershell
$env:SPRING_PROFILES_ACTIVE = 'dev-local'
$env:PROJECT_SERVICE_URI = 'http://localhost:8081'
backend\api-gateway\mvnw.cmd spring-boot:run
```

`PROJECT_SERVICE_URI` overrides the in-cluster default so the gateway can reach a project-service
instance running directly on the host instead of in a container.

## Docker Compose

From the repository root:

```powershell
docker compose -f infrastructure/docker/compose.yml up --build -d
Invoke-RestMethod http://localhost:8080/actuator/health/readiness
docker compose -f infrastructure/docker/compose.yml down
```

The gateway is exposed on local port `8080`. `project-service` remains reachable directly on
`8081` for debugging, but the frontend should call through the gateway.

## Minikube development

Requirements: Docker, Minikube, and kubectl.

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

`api-gateway-config.yaml` supplies the `dev-local` profile, the Auth0 issuer and audience, and
the in-cluster Service DNS names (`project-service`, `gateway-redis`). Services reach each other
only through Kubernetes Service DNS; nothing is exposed outside the cluster except through
`port-forward`.

In another terminal:

```powershell
Invoke-RestMethod http://localhost:8080/actuator/health/liveness
Invoke-RestMethod http://localhost:8080/actuator/health/readiness
```

## Azure shared development cluster

The shared Container Apps environment and Azure Container Registry are defined in
`infrastructure/terraform/` and documented in
[azure-terraform.md](../cloud-environments/azure-terraform.md). Dev uses the Consumption
environment `garage-dev-cae` in `northcentralus`. That environment was automatically migrated
to Container Apps Express, so the gateway Container App is deployed into a separate standard
environment, `garage-cloud-dev-cae`, created by `infrastructure/terraform-cloud-dev/`, with the
`dev-cloud` profile, public HTTPS ingress, and
`PROJECT_SERVICE_URI=http://project-service` (Container Apps internal service discovery). See
[environments.md](environments.md). Kubernetes manifests are for local Minikube, not Azure.

## Adding a routed service

Each backend service owns one file under `backend/api-gateway/src/main/resources/routes/`, and
each file must also be listed under `spring.config.import` in `application.yml` — Spring Boot's
directory config import only looks for `application.yml`, so per-service file names do not load
on their own. See that directory's own `README.md` for the format.


## Health behavior

- Startup and liveness use `/actuator/health/liveness`, which does not depend on any backend
  service being reachable.
- Readiness uses `/actuator/health/readiness`.
- `/actuator/gateway` lists the currently loaded routes — useful for confirming a new route file
  was picked up, but must not be exposed outside trusted networks in production.
