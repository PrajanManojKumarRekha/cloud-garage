provider "azurerm" {
  features {}

  # Set subscription_id in environments/*.tfvars or export ARM_SUBSCRIPTION_ID.
  subscription_id = var.subscription_id
}

# Used only to set the Container Apps environment mode, which azurerm does not expose.
provider "azapi" {
  subscription_id = var.subscription_id
}
