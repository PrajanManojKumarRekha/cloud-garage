# Azure development environment

The shared Azure platform is documented in
[../cloud-environments/azure-terraform.md](../cloud-environments/azure-terraform.md).

Dev uses an Azure Container Apps Consumption environment (`garage-dev-cae`) in `northcentralus`,
plus ACR Basic and Key Vault Standard. The platform Terraform root does not deploy Garage
applications. The cloud-dev apps are deployed from `infrastructure/terraform-cloud-dev/`. See
[environments.md](environments.md).
