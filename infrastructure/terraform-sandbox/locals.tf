locals {
  common_tags = merge(var.tags, {
    environment = "cloud-dev"
    managed_by  = "terraform"
    project     = "garage"
    purpose     = "sandbox"
  })

  # Storage account names are 3-24 lowercase letters and digits and unique across Azure.
  storage_account_name = "garagesandbox${var.name_suffix}"

  worker_image  = "${data.azurerm_container_registry.main.login_server}/sandbox-worker:${var.worker_image_tag}"
  harness_image = "${data.azurerm_container_registry.main.login_server}/sandbox-harness:${var.harness_image_tag}"

  # Blob URL of the account, the form the diagnosis service and the worker are configured with.
  storage_account_url = "https://${local.storage_account_name}.blob.core.windows.net"
}
