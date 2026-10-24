locals {
  acr_name = "garage${var.environment}acr${var.name_suffix}"
  common_tags = merge(var.tags, {
    environment = var.environment
    managed_by  = "terraform"
    project     = "garage"
  })
  container_apps_identity_name    = "garage-${var.environment}-apps"
  key_vault_name                  = "garage-${var.environment}-kv-${var.name_suffix}"
  repo_credentials_key_vault_name = "garage-${var.environment}-rc-${var.name_suffix}"
}
