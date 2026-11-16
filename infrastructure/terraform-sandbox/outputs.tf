output "storage_account_url" {
  description = "Blob URL of the sandbox storage account: DIAGNOSIS_SANDBOX_STORAGE_ACCOUNT_URL on the diagnosis side."
  value       = local.storage_account_url
}

output "vm_name" {
  description = "Name of the sandbox VM, for az vm start and az vm run-command."
  value       = azurerm_linux_virtual_machine.worker.name
}

output "resource_group_name" {
  description = "Resource group of the sandbox VM."
  value       = data.azurerm_resource_group.main.name
}

output "worker_identity_client_id" {
  description = "Client id of the worker's identity (AZURE_CLIENT_ID on the VM). Not a secret."
  value       = azurerm_user_assigned_identity.worker.client_id
}
