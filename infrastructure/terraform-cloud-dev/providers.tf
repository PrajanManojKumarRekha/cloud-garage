provider "azurerm" {
  features {}

  # Set subscription_id in environments/*.tfvars or export ARM_SUBSCRIPTION_ID.
  subscription_id = var.subscription_id
}
