variable "acr_name" {
  description = "Name of the shared Azure Container Registry the worker and harness images are pulled from."
  type        = string
  nullable    = false
}

variable "admin_ssh_public_key" {
  description = "Public key Azure requires on a Linux VM. Nothing can connect with it (no inbound access): administer the VM with az vm run-command. Generate a pair, pass the public half, and delete the pair."
  type        = string
  nullable    = false
}

variable "diagnosis_principal_ids" {
  description = "Object ids of the identities that call the sandbox from the diagnosis service side: the diagnosis app's identity, or your own for verification."
  type        = list(string)
  nullable    = false
}

variable "harness_image_tag" {
  description = "Tag of sandbox-harness in the registry (first boot only; see the README for updating a running VM)."
  type        = string
  nullable    = false
}

variable "name_suffix" {
  description = "Short lowercase token that makes the storage account name unique across Azure."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-z0-9]{2,8}$", var.name_suffix))
    error_message = "name_suffix must be 2-8 lowercase alphanumeric characters."
  }
}

variable "receiver_port" {
  description = "Port the worker's results receiver listens on, on the VM."
  type        = number
  default     = 8090
  nullable    = false
}

variable "resource_group_name" {
  description = "Name of the existing resource group that holds Garage development infrastructure."
  type        = string
  nullable    = false
}

variable "shutdown_time" {
  description = "Time of day the VM is deallocated each night, as HHmm in shutdown_timezone. Start it again with az vm start."
  type        = string
  default     = "2300"
  nullable    = false

  validation {
    condition     = can(regex("^([01][0-9]|2[0-3])[0-5][0-9]$", var.shutdown_time))
    error_message = "shutdown_time must be HHmm, for example 2300."
  }
}

variable "shutdown_timezone" {
  description = "Windows time zone name for shutdown_time."
  type        = string
  default     = "Central Standard Time"
  nullable    = false
}

variable "subscription_id" {
  description = "Azure subscription id. Prefer environments/*.tfvars or ARM_SUBSCRIPTION_ID."
  type        = string
  default     = null
}

variable "tags" {
  description = "Extra tags merged onto every resource."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "allow_burstable_vm" {
  description = "Allow a burstable B-series vm_size. For testing the sandbox pipeline only: B-series CPU credits change speed mid-run, so benchmark numbers from such a VM are not comparable."
  type        = bool
  default     = false
  nullable    = false
}

variable "vm_size" {
  description = "VM size. Use a fixed-performance size such as Standard_D4as_v5: burstable B-series CPU credits change speed mid-run and make measurements incomparable. A B-series size is accepted only with allow_burstable_vm = true."
  type        = string
  default     = "Standard_D4as_v5"
  nullable    = false

  validation {
    condition     = var.allow_burstable_vm || !can(regex("^Standard_B", var.vm_size))
    error_message = "Burstable B-series sizes make benchmark numbers incomparable; pick a D-series size, or set allow_burstable_vm = true to test the pipeline only."
  }
}

variable "worker_image_tag" {
  description = "Tag of sandbox-worker in the registry (first boot only; see the README for updating a running VM)."
  type        = string
  nullable    = false
}
