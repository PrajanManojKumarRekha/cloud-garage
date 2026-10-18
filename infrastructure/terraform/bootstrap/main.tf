data "azurerm_client_config" "current" {}

resource "azurerm_resource_group" "tfstate" {
  location = var.location
  name     = var.resource_group_name
  tags     = var.tags
}

resource "azurerm_storage_account" "tfstate" {
  name = "garagetfstate${var.name_suffix}"

  account_kind                    = "StorageV2"
  account_replication_type        = "LRS"
  account_tier                    = "Standard"
  allow_nested_items_to_be_public = false
  https_traffic_only_enabled      = true
  location                        = azurerm_resource_group.tfstate.location
  min_tls_version                 = "TLS1_2"
  resource_group_name             = azurerm_resource_group.tfstate.name
  shared_access_key_enabled       = false
  tags                            = var.tags

  blob_properties {
    versioning_enabled = true

    container_delete_retention_policy {
      days = 7
    }

    delete_retention_policy {
      days = 7
    }
  }
}

resource "azurerm_role_assignment" "tfstate_blob_contributor" {
  principal_id         = data.azurerm_client_config.current.object_id
  role_definition_name = "Storage Blob Data Contributor"
  scope                = azurerm_storage_account.tfstate.id
}

resource "time_sleep" "tfstate_rbac" {
  create_duration = "60s"

  depends_on = [azurerm_role_assignment.tfstate_blob_contributor]
}

resource "azurerm_storage_container" "tfstate" {
  name = "tfstate"

  container_access_type = "private"
  storage_account_id    = azurerm_storage_account.tfstate.id

  depends_on = [time_sleep.tfstate_rbac]
}
