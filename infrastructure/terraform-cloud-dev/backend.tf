# Cloud-dev application state is separate from the shared platform state
# (garage/dev.tfstate), so applying or destroying these apps can never touch the
# shared resource group, registry, Key Vault, or identity. This root owns its own
# Container Apps environment (see container_app_environment.tf).
#
#   terraform -chdir=infrastructure/terraform-cloud-dev init -backend-config=environments/dev.backend.hcl
#   terraform -chdir=infrastructure/terraform-cloud-dev plan -var-file=environments/dev.tfvars `
#     -var="api_gateway_image_tag=<sha>" -var="project_service_image_tag=<sha>" `
#     -var="user_service_image_tag=<sha>" `
#     -var="diagnosis_service_image_tag=<sha>" `
#     -var="diagnosis_database_url_secret_id=<secret-uri>" `
#     -var="diagnosis_gemini_api_key_secret_id=<secret-uri>" `
#     -var="diagnosis_openai_api_key_secret_id=<secret-uri>"

terraform {
  backend "azurerm" {}
}
