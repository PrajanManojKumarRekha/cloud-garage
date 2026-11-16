provider "azurerm" {
  features {}

  # Set subscription_id in environments/*.tfvars or export ARM_SUBSCRIPTION_ID.
  subscription_id = var.subscription_id

  # The storage account has shared keys turned off, so the provider talks to it as the signed-in user.
  storage_use_azuread = true
}
