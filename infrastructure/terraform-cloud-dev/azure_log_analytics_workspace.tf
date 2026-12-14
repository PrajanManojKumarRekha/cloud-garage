resource "azurerm_log_analytics_workspace" "cloud_dev" {
  name                = "garage-cloud-dev-logs"
  location            = data.azurerm_resource_group.main.location
  resource_group_name = data.azurerm_resource_group.main.name
  sku                 = "PerGB2018"
  retention_in_days   = 30

  tags = local.common_tags
}