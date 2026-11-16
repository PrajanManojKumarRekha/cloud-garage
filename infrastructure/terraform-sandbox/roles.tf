# Role assignments need an Owner (or User Access Administrator) to apply.

# The worker (the VM's identity): pull its images, take commands and send replies, read build folders and write
# reports. It cannot create or delete queues: the diagnosis side owns the per-command reply queues.
resource "azurerm_role_assignment" "worker_acr_pull" {
  principal_id         = azurerm_user_assigned_identity.worker.principal_id
  principal_type       = "ServicePrincipal"
  role_definition_name = "AcrPull"
  scope                = data.azurerm_container_registry.main.id
}

resource "azurerm_role_assignment" "worker_queue_processor" {
  principal_id         = azurerm_user_assigned_identity.worker.principal_id
  principal_type       = "ServicePrincipal"
  role_definition_name = "Storage Queue Data Message Processor"
  scope                = azurerm_storage_account.sandbox.id
}

resource "azurerm_role_assignment" "worker_queue_sender" {
  principal_id         = azurerm_user_assigned_identity.worker.principal_id
  principal_type       = "ServicePrincipal"
  role_definition_name = "Storage Queue Data Message Sender"
  scope                = azurerm_storage_account.sandbox.id
}

resource "azurerm_role_assignment" "worker_blob" {
  principal_id         = azurerm_user_assigned_identity.worker.principal_id
  principal_type       = "ServicePrincipal"
  role_definition_name = "Storage Blob Data Contributor"
  scope                = azurerm_storage_account.sandbox.id
}

# The callers (the diagnosis app's identity, or your own sign-in to verify): send commands, create and delete the
# per-command reply queues, upload build folders, read and delete reports.
resource "azurerm_role_assignment" "diagnosis_queue" {
  for_each = toset(var.diagnosis_principal_ids)

  principal_id         = each.value
  role_definition_name = "Storage Queue Data Contributor"
  scope                = azurerm_storage_account.sandbox.id
}

resource "azurerm_role_assignment" "diagnosis_blob" {
  for_each = toset(var.diagnosis_principal_ids)

  principal_id         = each.value
  role_definition_name = "Storage Blob Data Contributor"
  scope                = azurerm_storage_account.sandbox.id
}
