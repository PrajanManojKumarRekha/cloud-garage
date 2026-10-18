provider "azurerm" {
  features {
    key_vault {
      purge_soft_delete_on_destroy    = true
      recover_soft_deleted_key_vaults = true
    }

    resource_group {
      prevent_deletion_if_contains_resources = false
    }
  }

  # Set subscription_id in environments/*.tfvars or export ARM_SUBSCRIPTION_ID.
  subscription_id = var.subscription_id
}
