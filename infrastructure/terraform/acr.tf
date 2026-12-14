resource "azurerm_container_registry" "main" {
  location            = azurerm_resource_group.main.location
  name                = local.acr_name
  resource_group_name = azurerm_resource_group.main.name
  sku                 = var.acr_sku

  admin_enabled = false
  tags          = local.common_tags
}

resource "azurerm_role_assignment" "apps_acr_pull" {
  principal_id                     = azurerm_user_assigned_identity.apps.principal_id
  role_definition_name             = "AcrPull"
  scope                            = azurerm_container_registry.main.id
  skip_service_principal_aad_check = true
}
