# The platform's garage-dev-cae was automatically migrated to Express mode, which does not
# support TCP ingress, Key Vault secret references, insecure internal HTTP, or built-in
# service discovery. Cloud-dev therefore uses its own standard (workload profiles)
# environment. New environments are standard unless Express is requested explicitly, and an
# environment running TCP apps or Key Vault references is not eligible for auto-migration.
#
# Consumption only, Azure-managed networking: no VNet, NAT Gateway, public IP, or Log
# Analytics workspace, and no charge while no app replicas are running.
resource "azurerm_container_app_environment" "cloud_dev" {
  location            = data.azurerm_resource_group.main.location
  name                = var.container_app_environment_name
  resource_group_name = data.azurerm_resource_group.main.name
  tags                = local.common_tags

  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }
}
