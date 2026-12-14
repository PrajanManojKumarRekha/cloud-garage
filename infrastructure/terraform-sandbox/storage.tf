# The queue and blobs the diagnosis service and the worker talk through. No shared keys exist: every caller signs
# in with an Azure identity (roles.tf). The account is reachable from the internet because the diagnosis service
# runs in a Container Apps environment without a VNet; Azure AD is what keeps it closed.
resource "azurerm_storage_account" "sandbox" {
  account_replication_type        = "LRS"
  account_tier                    = "Standard"
  allow_nested_items_to_be_public = false
  default_to_oauth_authentication = true
  https_traffic_only_enabled      = true
  location                        = data.azurerm_resource_group.main.location
  min_tls_version                 = "TLS1_2"
  name                            = local.storage_account_name
  resource_group_name             = data.azurerm_resource_group.main.name
  shared_access_key_enabled       = false
  tags                            = local.common_tags
}

# Commands, one message each. The per-command reply queues (sandbox-reply-<id>) are created and deleted by the
# diagnosis side at run time, so they are not here.
resource "azurerm_storage_queue" "commands" {
  name               = "sandbox-commands"
  storage_account_id = azurerm_storage_account.sandbox.id
}

# Build folders, uploaded by the diagnosis service and deleted by the worker after the build.
resource "azurerm_storage_container" "contexts" {
  container_access_type = "private"
  name                  = "sandbox-contexts"
  storage_account_id    = azurerm_storage_account.sandbox.id
}

# Harness reports, written by the worker's receiver and deleted once relayed.
resource "azurerm_storage_container" "results" {
  container_access_type = "private"
  name                  = "sandbox-results"
  storage_account_id    = azurerm_storage_account.sandbox.id
}

# Backstop for blobs a crash left behind. This rule cannot reach queues, so a reply queue orphaned by a diagnosis
# service that died mid-wait stays (empty, a few bytes of metadata) until someone deletes it.
resource "azurerm_storage_management_policy" "cleanup" {
  storage_account_id = azurerm_storage_account.sandbox.id

  rule {
    enabled = true
    name    = "delete-after-one-day"

    filters {
      blob_types   = ["blockBlob"]
      prefix_match = ["sandbox-contexts/", "sandbox-results/"]
    }

    actions {
      base_blob {
        delete_after_days_since_creation_greater_than = 1
      }
    }
  }
}
