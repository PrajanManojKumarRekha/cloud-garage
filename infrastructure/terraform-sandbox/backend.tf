# Sandbox state is separate from the shared platform state (garage/dev.tfstate) and the cloud-dev apps state
# (garage/cloud-dev-apps.tfstate), so applying or destroying the sandbox can never touch either.
#
#   terraform -chdir=infrastructure/terraform-sandbox init -backend-config=environments/dev.backend.hcl
#   terraform -chdir=infrastructure/terraform-sandbox plan -var-file=environments/dev.tfvars `
#     -var="worker_image_tag=<sha>" -var="harness_image_tag=<sha>" `
#     -var='diagnosis_principal_ids=["<object id>"]' -var="admin_ssh_public_key=<public key>"

terraform {
  backend "azurerm" {}
}
