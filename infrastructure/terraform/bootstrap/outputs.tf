output "container_name" {
  description = "Blob container used for Terraform state files."
  value       = azurerm_storage_container.tfstate.name
}

output "resource_group_name" {
  description = "Resource group that holds Terraform state storage."
  value       = azurerm_resource_group.tfstate.name
}

output "storage_account_name" {
  description = "Storage account name to copy into environments/*.backend.hcl."
  value       = azurerm_storage_account.tfstate.name
}
