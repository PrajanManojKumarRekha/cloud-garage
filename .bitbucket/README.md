# Bitbucket Pipelines — Garage

Bitbucket Pipelines provides **continuous integration only** for this monorepo. Deployments to the shared **cloud-dev** Azure environment are performed manually from a developer workstation.

## CI workflow


| Event                                    | What runs                                                                                                                                                                |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Any pull request (`pull-requests: "**"`) | Parallel test, lint, and build steps per service. Each step runs only when `changesets.includePaths` match that service (plus `config/checkstyle/**` for Java services). |


There are **no** deployment triggers, custom deploy pipelines, OIDC steps, or Azure credentials in Bitbucket.

### Services


| Service                        | Directory                                | Image                          | Notes                                                       |
| ------------------------------ | ---------------------------------------- | ------------------------------ | ----------------------------------------------------------- |
| API Gateway                    | `backend/api-gateway`                    | `maven:3.9-eclipse-temurin-21` | `SPRING_PROFILES_ACTIVE=dev-local`; Redis service container |
| Project Service                | `backend/project-service`                | `maven:3.9-eclipse-temurin-21` | Testcontainers (Docker service)                             |
| User Service                   | `backend/user-service`                   | `maven:3.9-eclipse-temurin-21` | CI only                                                     |
| Repository Integration Service | `backend/repository-integration-service` | `maven:3.9-eclipse-temurin-21` | Pending SCRUM-116; steps skip until the service exists      |
| Diagnosis Service              | `backend/diagnosis-service`              | `python:3.13-bookworm`         | `pytest`; lint via `compileall`                             |
| Frontend                       | `frontend/garage-web`                    | `node:24-bookworm`             | Vitest; Prettier; development build                         |

Scripts live under `.bitbucket/scripts/`. Java services use `maven-service.sh`; see script headers for goals.

### Local validation

```bash
bash .bitbucket/scripts/maven-service.sh api-gateway lint
bash .bitbucket/scripts/frontend-ci.sh lint
```



## Manual deployment (cloud-dev)

Container Apps run the `dev-cloud` Spring profile. Terraform in `infrastructure/terraform-cloud-dev/` defines the apps; routine image updates do not require `terraform apply` if you only change the image reference on the existing app.

Deploy **only** `api-gateway` and `project-service` when needed. Other services are not deployed to this environment via these steps.

**Prerequisites:** Azure CLI, permission to push to ACR (`garagedevacrjawa`) and update Container Apps in `garage-dev-rg`. See [docs/development/environments.md](../docs/development/environments.md) for full context.

### 1. Authenticate

```powershell
az login
az account set --subscription "<your-garage-subscription-id>"
```



### 2. Build and push images (`az acr build`)

Tag images with the **full git commit SHA** of the code you are deploying (commit first so the tag matches the tree).

```powershell
$sha = git rev-parse HEAD
$acr = 'garagedevacrjawa'

az acr build --registry $acr --image "api-gateway:$sha" --file backend/api-gateway/Dockerfile backend/api-gateway
az acr build --registry $acr --image "project-service:$sha" --file backend/project-service/Dockerfile backend/project-service
```

Rebuild only the services that changed.

### 3. Update Container Apps

```powershell
$imageHost = 'garagedevacrjawa.azurecr.io'

az containerapp update -g garage-dev-rg -n api-gateway --image "$imageHost/api-gateway:$sha"
az containerapp update -g garage-dev-rg -n project-service --image "$imageHost/project-service:$sha"
```

Existing environment variables (including `SPRING_PROFILES_ACTIVE=dev-cloud`, Redis host, database secrets) remain on the app; this command changes only the container image.

### 4. Verify the new revision

```powershell
az containerapp revision list -g garage-dev-rg -n api-gateway -o table
az containerapp revision list -g garage-dev-rg -n project-service -o table

# Gateway readiness (use your gateway URL from terraform output or proxy.dev-cloud.json):
Invoke-RestMethod 'https://<api-gateway-host>/actuator/health/readiness'
```

For Terraform-based image tag updates and first-time environment setup, see the **Build and push images** and **Apply Terraform** sections in [docs/development/environments.md](../docs/development/environments.md).

## References

- [Pull request pipelines](https://support.atlassian.com/bitbucket-cloud/docs/run-pull-request-pipelines/)
- [Step conditions — changesets](https://support.atlassian.com/bitbucket-cloud/docs/step-options/#Condition)

