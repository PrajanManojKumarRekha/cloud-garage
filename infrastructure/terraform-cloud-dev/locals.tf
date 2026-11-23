locals {
  common_tags = merge(var.tags, {
    environment = "cloud-dev"
    managed_by  = "terraform"
    project     = "garage"
  })

  # Versionless IDs always resolve the latest secret version. Built from names so the
  # secret value is never read into Terraform state (no azurerm_key_vault_secret data source).
  db_password_secret_id    = "${data.azurerm_key_vault.main.vault_uri}secrets/${var.db_password_secret_name}"
  db_password_secret_scope = "${data.azurerm_key_vault.main.id}/secrets/${var.db_password_secret_name}"

  diagnosis_key_vault_secret_names = toset([
    "diagnosis-database-url",
    "diagnosis-gemini-api-key",
    "diagnosis-openai-api-key",
    "internal-api-secret",
  ])
  diagnosis_key_vault_secret_scopes = {
    for name in local.diagnosis_key_vault_secret_names :
    name => "${data.azurerm_key_vault.main.id}/secrets/${name}"
  }
  internal_api_secret_id = "${data.azurerm_key_vault.main.vault_uri}secrets/internal-api-secret"

  project_db_url = "jdbc:postgresql://${var.project_db_host}:${var.project_db_port}/${var.project_db_name}?sslmode=require"

  api_gateway_image                    = "${data.azurerm_container_registry.main.login_server}/api-gateway:${var.api_gateway_image_tag}"
  diagnosis_service_image              = "${data.azurerm_container_registry.main.login_server}/diagnosis-service:${var.diagnosis_service_image_tag}"
  project_service_image                = "${data.azurerm_container_registry.main.login_server}/project-service:${var.project_service_image_tag}"
  user_service_image                   = "${data.azurerm_container_registry.main.login_server}/user-service:${var.user_service_image_tag}"
  repository_integration_service_image = "${data.azurerm_container_registry.main.login_server}/repository-integration-service:${var.repository_integration_service_image_tag}"

  # The app's own name is also its internal address (http://diagnosis-service), which it passes to the sandbox so
  # reports find their way back; a resource cannot refer to its own name, so the name lives here.
  diagnosis_service_name = "diagnosis-service"
}
