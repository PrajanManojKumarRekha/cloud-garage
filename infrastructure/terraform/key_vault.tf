# Destroy permanently purges this vault because the provider sets
# purge_soft_delete_on_destroy = true. The name can be reused, but secrets
# cannot be recovered. Purge protection stays off so terraform destroy can
# finish. recover_soft_deleted_key_vaults on the provider recovers a leftover
# soft-deleted vault on create.
#
# Future Container Apps use azurerm_user_assigned_identity.apps. Grant that
# identity Key Vault Secrets User on this vault when an app needs a secret.
# No secrets or data-plane role assignments are created here.

resource "azurerm_key_vault" "main" {
  location            = azurerm_resource_group.main.location
  name                = local.key_vault_name
  resource_group_name = azurerm_resource_group.main.name
  sku_name            = var.key_vault_sku
  tenant_id           = data.azurerm_client_config.current.tenant_id

  purge_protection_enabled      = false
  rbac_authorization_enabled    = true
  soft_delete_retention_days    = 7
  public_network_access_enabled = true
  tags                          = local.common_tags
}
