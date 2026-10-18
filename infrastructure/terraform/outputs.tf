output "acr_id" {
  description = "Resource ID of the Azure Container Registry."
  value       = azurerm_container_registry.main.id
}

output "acr_login_server" {
  description = "Login server used to pull Garage container images."
  value       = azurerm_container_registry.main.login_server
}

output "acr_name" {
  description = "Name of the Azure Container Registry."
  value       = azurerm_container_registry.main.name
}

output "container_app_environment_default_domain" {
  description = "Default domain of the Container Apps environment."
  value       = azurerm_container_app_environment.main.default_domain
}

output "container_app_environment_id" {
  description = "Resource ID of the Container Apps environment."
  value       = azurerm_container_app_environment.main.id
}

output "container_app_environment_name" {
  description = "Name of the Container Apps environment."
  value       = azurerm_container_app_environment.main.name
}

output "container_apps_identity_client_id" {
  description = "Client ID of the user-assigned identity future Container Apps use for ACR and Key Vault."
  value       = azurerm_user_assigned_identity.apps.client_id
}

output "container_apps_identity_id" {
  description = "Resource ID of the user-assigned identity for future Container Apps."
  value       = azurerm_user_assigned_identity.apps.id
}

output "container_apps_identity_principal_id" {
  description = "Principal ID of the user-assigned identity for future Container Apps."
  value       = azurerm_user_assigned_identity.apps.principal_id
}

output "key_vault_id" {
  description = "Resource ID of the Azure Key Vault."
  value       = azurerm_key_vault.main.id
}

output "key_vault_name" {
  description = "Name of the Azure Key Vault."
  value       = azurerm_key_vault.main.name
}

output "key_vault_uri" {
  description = "URI of the Azure Key Vault."
  value       = azurerm_key_vault.main.vault_uri
}

output "resource_group_id" {
  description = "Resource ID of the Garage development resource group."
  value       = azurerm_resource_group.main.id
}

output "resource_group_name" {
  description = "Name of the Garage development resource group."
  value       = azurerm_resource_group.main.name
}
