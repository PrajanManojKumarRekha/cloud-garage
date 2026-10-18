resource "azurerm_user_assigned_identity" "apps" {
  location            = azurerm_resource_group.main.location
  name                = local.container_apps_identity_name
  resource_group_name = azurerm_resource_group.main.name
  tags                = local.common_tags
}
