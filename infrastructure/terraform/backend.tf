# Remote state lives in garage-tfstate-rg, not garage-dev-rg, so development
# infrastructure can be destroyed without losing state.
#
# Bootstrap (once, local state):
#   terraform -chdir=infrastructure/terraform/bootstrap init
#   terraform -chdir=infrastructure/terraform/bootstrap apply
# Copy storage_account_name into environments/dev.backend.hcl, then:
#   terraform -chdir=infrastructure/terraform init -backend-config=environments/dev.backend.hcl
#   terraform -chdir=infrastructure/terraform plan -var-file=environments/dev.tfvars
#
# use_azuread_auth = true is set in the backend config file so Terraform uses
# Microsoft Entra ID instead of storage account access keys.

terraform {
  backend "azurerm" {}
}
