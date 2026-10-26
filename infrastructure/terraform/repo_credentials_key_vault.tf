# Holds repository OAuth tokens that project-service writes at runtime. Kept apart from the
# platform vault so the app's write access can never reach db-password.
#
# Terraform creates the vault only. Token values are never put in Terraform variables,
# outputs, or state. Purge protection stays off so the app can purge a disconnected
# project's token immediately, and so terraform destroy can finish.

resource "azurerm_key_vault" "repo_credentials" {
  location            = azurerm_resource_group.main.location
  name                = local.repo_credentials_key_vault_name
  resource_group_name = azurerm_resource_group.main.name
  sku_name            = var.key_vault_sku
  tenant_id           = data.azurerm_client_config.current.tenant_id

  purge_protection_enabled      = false
  rbac_authorization_enabled    = true
  soft_delete_retention_days    = 7
  public_network_access_enabled = true
  tags                          = local.common_tags
}
