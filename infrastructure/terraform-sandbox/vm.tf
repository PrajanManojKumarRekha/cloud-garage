# The worker's own identity. It is a separate resource (not the VM's system identity) so a rebuilt VM keeps its
# roles: an Owner is needed to create them (roles.tf), not to replace a VM.
resource "azurerm_user_assigned_identity" "worker" {
  location            = data.azurerm_resource_group.main.location
  name                = "garage-sandbox-worker"
  resource_group_name = data.azurerm_resource_group.main.name
  tags                = local.common_tags
}

resource "azurerm_linux_virtual_machine" "worker" {
  admin_username                  = "garageadmin"
  disable_password_authentication = true
  location                        = data.azurerm_resource_group.main.location
  name                            = "garage-sandbox-worker"
  network_interface_ids           = [azurerm_network_interface.worker.id]
  resource_group_name             = data.azurerm_resource_group.main.name
  size                            = var.vm_size
  tags                            = local.common_tags

  # Runs once, on first boot. A new image is rolled out with az vm run-command (see the README), so changing a tag
  # does not replace the VM.
  custom_data = base64encode(templatefile("${path.module}/cloud-init.yaml.tftpl", {
    acr_login_server    = data.azurerm_container_registry.main.login_server
    client_id           = azurerm_user_assigned_identity.worker.client_id
    harness_image       = local.harness_image
    receiver_port       = var.receiver_port
    storage_account_url = local.storage_account_url
    worker_image        = local.worker_image
  }))

  admin_ssh_key {
    public_key = var.admin_ssh_public_key
    username   = "garageadmin"
  }

  identity {
    identity_ids = [azurerm_user_assigned_identity.worker.id]
    type         = "UserAssigned"
  }

  os_disk {
    caching              = "ReadWrite"
    disk_size_gb         = 64
    storage_account_type = "StandardSSD_LRS"
  }

  source_image_reference {
    offer     = "ubuntu-24_04-lts"
    publisher = "Canonical"
    sku       = "server"
    version   = "latest"
  }

  lifecycle {
    ignore_changes = [custom_data]
  }

  # The role assignments must exist before the first boot signs in with them.
  depends_on = [
    azurerm_role_assignment.worker_acr_pull,
    azurerm_role_assignment.worker_blob,
    azurerm_role_assignment.worker_queue_processor,
    azurerm_role_assignment.worker_queue_sender,
  ]
}

# Off by default: a cost control, not a feature. Deallocates the VM every night; az vm start brings it back.
resource "azurerm_dev_test_global_vm_shutdown_schedule" "worker" {
  daily_recurrence_time = var.shutdown_time
  enabled               = true
  location              = data.azurerm_resource_group.main.location
  timezone              = var.shutdown_timezone
  virtual_machine_id    = azurerm_linux_virtual_machine.worker.id
  tags                  = local.common_tags

  notification_settings {
    enabled = false
  }
}
