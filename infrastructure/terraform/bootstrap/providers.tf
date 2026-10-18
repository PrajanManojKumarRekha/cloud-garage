provider "azurerm" {
  features {
    resource_group {
      prevent_deletion_if_contains_resources = false
    }
  }

  # Required when shared_access_key_enabled is false. Without this, AzureRM
  # uses storage account keys for data-plane calls and Storage returns
  # 403 KeyBasedAuthenticationNotPermitted.
  storage_use_azuread = true
  subscription_id     = var.subscription_id
}
