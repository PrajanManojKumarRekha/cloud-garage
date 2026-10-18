# Consumption is the default plan when no dedicated workload profile is added.
# Omitting infrastructure_subnet_id keeps the environment on Azure-managed
# networking, which does not require a VNet, NAT Gateway, or public IP.

resource "azurerm_container_app_environment" "main" {
  location            = azurerm_resource_group.main.location
  name                = var.container_app_environment_name
  resource_group_name = azurerm_resource_group.main.name
  tags                = local.common_tags

  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }
}
