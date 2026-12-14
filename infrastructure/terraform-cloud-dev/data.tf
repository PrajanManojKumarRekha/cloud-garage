# Shared platform resources owned by infrastructure/terraform/. Referenced only;
# never created, modified, or destroyed from this root.

data "azurerm_resource_group" "main" {
  name = var.resource_group_name
}

data "azurerm_container_registry" "main" {
  name                = var.acr_name
  resource_group_name = data.azurerm_resource_group.main.name
}

data "azurerm_key_vault" "main" {
  name                = var.key_vault_name
  resource_group_name = data.azurerm_resource_group.main.name
}

data "azurerm_user_assigned_identity" "apps" {
  name                = var.container_apps_identity_name
  resource_group_name = data.azurerm_resource_group.main.name
}

data "azurerm_key_vault" "repo_credentials" {
  name                = var.repo_credentials_key_vault_name
  resource_group_name = data.azurerm_resource_group.main.name
}

