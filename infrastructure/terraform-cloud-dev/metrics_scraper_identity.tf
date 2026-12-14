resource "azurerm_user_assigned_identity" "metrics_scraper" {
  location            = data.azurerm_resource_group.main.location
  name                = var.metrics_scraper_identity_name
  resource_group_name = data.azurerm_resource_group.main.name
  tags                = local.common_tags
}

# Remote write authenticates to the workspace default DCR with this identity.
resource "azurerm_role_assignment" "metrics_scraper_publisher" {
  principal_id         = azurerm_user_assigned_identity.metrics_scraper.principal_id
  principal_type       = "ServicePrincipal"
  role_definition_name = "Monitoring Metrics Publisher"
  scope                = azurerm_monitor_workspace.cloud_dev.default_data_collection_rule_id
}

resource "time_sleep" "metrics_scraper_rbac" {
  create_duration = "60s"

  depends_on = [azurerm_role_assignment.metrics_scraper_publisher]
}