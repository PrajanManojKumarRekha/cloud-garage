# Azure Terraform development environment

Garage's shared Azure development environment is provisioned with Terraform under
`infrastructure/terraform/`. Terraform creates the shared platform only. It does not create
Garage Container Apps, container images, environment variables, or scaling rules.

## Architecture

The development environment runs on **Azure Container Apps** instead of Azure Kubernetes Service.
The Azure for Students subscription does not have enough VM quota for AKS node pools.

```text
garage-tfstate-rg          remote Terraform state (separate lifecycle)
garage-dev-rg
  ├── Azure Container Registry (Basic)
  ├── Azure Key Vault (Standard, Azure RBAC)
  ├── User-assigned managed identity (future apps)
  └── Container Apps environment (Consumption)
```

Future application deployments attach that identity to each Container App, pull images from ACR,
and read secrets from Key Vault. Those app resources belong in a later Terraform or deployment
change, not in this shared stack.

## Consumption pricing

The environment uses the **Consumption** workload profile. There is no dedicated node pool and no
cluster VM charge.

- The environment itself has no hourly compute charge while no apps are running.
- When apps are added later, billing is per vCPU-second and GiB-second of active use, plus a small
  idle charge for apps that stay scaled above zero.
- Requests are included up to the free monthly grant; extra requests are billed per million.
- ACR Basic is about $5 per month (10 GiB included).
- Key Vault Standard is billed per operation. An empty vault is a few cents.
- No Log Analytics workspace, NAT Gateway, load balancer, or public IP is created for this environment.

Prices are list estimates, not a quote. Stop unused apps later so Consumption does not bill idle replicas.

## Resources

| Resource | Name | Purpose |
| --- | --- | --- |
| Resource group | `garage-dev-rg` | Holds the development platform in `northcentralus` |
| Container Apps environment | `garage-dev-cae` | Shared Consumption environment for future apps |
| Container Registry | `garagedevacrjawa` | Private registry (Basic, admin user disabled) |
| Key Vault | `garage-dev-kv-jawa` | Secret store with Azure RBAC. No secrets are stored yet |
| Managed identity | `garage-dev-apps` | Identity future apps use to pull images and, later, read secrets |
| State storage | `garage-tfstate-rg` | Blob backend. Not destroyed with the dev stack |

## Networking

The Container Apps environment uses **Azure-managed networking**. Terraform does not create a VNet,
subnet, NAT Gateway, or public IP.

A custom VNet is unnecessary for this development environment. VNet injection would require a
dedicated subnet of at least `/23` and would add cost and complexity. Outbound traffic to Supabase
and other public APIs uses the environment's built-in egress.

If a previous apply created `garage-dev-vnet` for AKS, the next plan **destroys that VNet and its
subnet**. Those resources are not used by Container Apps.

## Identity, registry, and Key Vault

- Terraform authenticates with `az login`. No credentials are stored in `.tfvars`.
- `garage-dev-apps` is a user-assigned managed identity.
- That identity has **AcrPull** on the development registry only.
- Key Vault uses `rbac_authorization_enabled = true` and has **no access policies and no secrets**.
- When an app needs a secret, grant this identity **Key Vault Secrets User** on the vault, then
  reference the secret from the Container App with the same identity. Do not put database passwords
  in Terraform variables, outputs, or state.
- Destroying the stack purges the soft-deleted Key Vault so the name can be reused. Secrets cannot
  be recovered after purge. Purge protection stays off so `terraform destroy` can finish.

## Development configuration

`environments/dev.tfvars` sets:

- `environment = "dev"`
- `location = "northcentralus"`
- `resource_group_name = "garage-dev-rg"`
- `acr_sku = "Basic"`
- `key_vault_sku = "standard"`

Another environment changes these values in its own `.tfvars`. It does not copy the `.tf` files.

## Commands

Remote state already lives in `garage-tfstate-rg`. Do not recreate the bootstrap storage account
unless that resource group is gone.

```powershell
terraform -chdir=infrastructure/terraform init -backend-config=environments/dev.backend.hcl
terraform -chdir=infrastructure/terraform fmt -recursive
terraform -chdir=infrastructure/terraform validate
terraform -chdir=infrastructure/terraform plan -var-file=environments/dev.tfvars
terraform -chdir=infrastructure/terraform apply -var-file=environments/dev.tfvars
```

Destroy **dev** only:

```powershell
terraform -chdir=infrastructure/terraform destroy -var-file=environments/dev.tfvars
```

Keep `garage-tfstate-rg`.

## Staging and production

Add `environments/<env>.tfvars` and `environments/<env>.backend.hcl` with a distinct state key:

- `garage/dev.tfstate`
- `garage/staging.tfstate`
- `garage/prod.tfstate`

Staging and production can use a larger ACR SKU or a dedicated workload profile later without
changing the dev environment.

## What this stack does not deploy

Kubernetes manifests under `infrastructure/kubernetes/` are local Minikube files. They are not
applied to Azure. Dockerfiles, Compose, and application configuration stay outside this
Terraform root.

The cloud-dev Container Apps (`api-gateway`, `project-service`, `redis`) live in a separate root,
`infrastructure/terraform-cloud-dev/`, with its own state key (`garage/cloud-dev-apps.tfstate`).
That root reads this stack's resources through data sources and never modifies them. Azure
automatically migrated `garage-dev-cae` to Container Apps **Express** mode, which doesn't
support TCP ingress, Key Vault secret references, or built-in service discovery. For that reason,
the cloud-dev root runs its apps in its own standard environment, `garage-cloud-dev-cae`. That
root pins the mode to `WorkloadProfiles` with the `azapi` provider, because new environments in
this subscription are also created as Express. It also
grants `garage-dev-apps` **Key Vault Secrets User** on the `db-password` secret only. See
[../development/environments.md](../development/environments.md).

The cloud-dev root also owns the Diagnosis Service Bus Standard namespace and the `diagnosis-jobs`
queue. It disables SAS/local authentication and grants the existing `garage-dev-apps` identity
only queue-scoped Data Sender and Data Receiver roles. This uses the shared identity but does not
modify the shared platform resources. Standard Service Bus is billed separately; check current
regional pricing and subscription availability before applying. The Diagnosis Service must keep
one minimum replica because no queue-triggered Container Apps scaler is configured.
