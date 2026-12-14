# The platform's garage-dev-cae was automatically migrated to Express mode, which does not
# support TCP ingress, Key Vault secret references, insecure internal HTTP, or built-in
# service discovery. Cloud-dev therefore uses its own environment, pinned to the standard
# WorkloadProfiles mode below. New environments in this subscription are created as Express
# despite the documented default, and azurerm cannot set the mode.
#
# Consumption only, Azure-managed networking: no VNet, NAT Gateway, public IP, or Log
# Analytics workspace, and no charge while no app replicas are running.
resource "azurerm_container_app_environment" "cloud_dev" {
  location                   = data.azurerm_resource_group.main.location
  name                       = var.container_app_environment_name
  resource_group_name        = data.azurerm_resource_group.main.name
  tags                       = local.common_tags
  log_analytics_workspace_id = azurerm_log_analytics_workspace.cloud_dev.id

  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }

  # Temporarily suppress recurring logging drift; review logging configuration separately.
  lifecycle {
    ignore_changes = [
      log_analytics_workspace_id
    ]
  }
}

# Converting from Express archives and restores the empty environment (about 5 minutes).
resource "azapi_update_resource" "cloud_dev_environment_mode" {
  resource_id = azurerm_container_app_environment.cloud_dev.id
  type        = "Microsoft.App/managedEnvironments@2026-07-01"

  body = {
    properties = {
      environmentMode = "WorkloadProfiles"
    }
  }

  timeouts {
    create = "30m"
    update = "30m"
  }
}
