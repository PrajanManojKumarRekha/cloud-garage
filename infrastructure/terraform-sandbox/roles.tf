# Role assignments need an Owner (or User Access Administrator) to apply.

# The worker (the VM's identity): pull its images, take commands, renew its claim on them and send replies, read
# build folders and write reports. Renewing a claim updates the message (messages/write), which the Message
# Processor and Message Sender roles do not grant, so a command that ran past its 60 s claim (a Maven build) was
# handed out again; Queue Data Contributor is the built-in role that includes it.
resource "azurerm_role_assignment" "worker_acr_pull" {
  principal_id         = azurerm_user_assigned_identity.worker.principal_id
  principal_type       = "ServicePrincipal"
  role_definition_name = "AcrPull"
  scope                = data.azurerm_container_registry.main.id
}

resource "azurerm_role_assignment" "worker_queue" {
  principal_id         = azurerm_user_assigned_identity.worker.principal_id
  principal_type       = "ServicePrincipal"
  role_definition_name = "Storage Queue Data Contributor"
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
