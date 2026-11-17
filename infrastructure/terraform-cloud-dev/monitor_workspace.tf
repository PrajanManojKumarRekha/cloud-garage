# Azure Monitor workspace (Managed Prometheus metric store). Separate from Log Analytics (logs).
resource "azurerm_monitor_workspace" "cloud_dev" {
  name = var.monitor_workspace_name
  # AMW is not offered in northcentralus; subscription policy sys.regionrestriction allows only
  # westus, norwayeast, germanywestcentral, northcentralus, and spaincentral (not centralus/eastus).
  location                      = var.monitor_workspace_location
  resource_group_name           = data.azurerm_resource_group.main.name
  public_network_access_enabled = true
  tags                          = local.common_tags
}

locals {
  amw_dcr_name                = basename(azurerm_monitor_workspace.cloud_dev.default_data_collection_rule_id)
  amw_dcr_resource_group      = element(split("/", azurerm_monitor_workspace.cloud_dev.default_data_collection_rule_id), 4)
  amw_dce_name                = basename(azurerm_monitor_workspace.cloud_dev.default_data_collection_endpoint_id)
  amw_dce_resource_group      = element(split("/", azurerm_monitor_workspace.cloud_dev.default_data_collection_endpoint_id), 4)
  prometheus_remote_write_url = "${data.azurerm_monitor_data_collection_endpoint.cloud_dev_amw.metrics_ingestion_endpoint}/dataCollectionRules/${data.azurerm_monitor_data_collection_rule.cloud_dev_amw.immutable_id}/streams/Microsoft-PrometheusMetrics/api/v1/write?api-version=2023-04-24"
  prometheus_scraper_config = templatefile("${path.module}/prometheus-scraper.yml.tpl", {
    remote_write_url  = local.prometheus_remote_write_url
    scraper_client_id = azurerm_user_assigned_identity.metrics_scraper.client_id
  })
}

data "azurerm_monitor_data_collection_rule" "cloud_dev_amw" {
  name                = local.amw_dcr_name
  resource_group_name = local.amw_dcr_resource_group

  depends_on = [azurerm_monitor_workspace.cloud_dev]
}

data "azurerm_monitor_data_collection_endpoint" "cloud_dev_amw" {
  name                = local.amw_dce_name
  resource_group_name = local.amw_dce_resource_group

  depends_on = [azurerm_monitor_workspace.cloud_dev]
}