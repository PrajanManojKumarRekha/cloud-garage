# Shared platform resources owned by infrastructure/terraform/. Referenced only; never created, modified, or
# destroyed from this root. (The role assignment on the registry in roles.tf is the one thing added to it.)

data "azurerm_resource_group" "main" {
  name = var.resource_group_name
}

data "azurerm_container_registry" "main" {
  name                = var.acr_name
  resource_group_name = data.azurerm_resource_group.main.name
}
