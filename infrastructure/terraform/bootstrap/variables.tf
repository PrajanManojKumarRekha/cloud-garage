variable "location" {
  description = "Azure region for Terraform state storage."
  type        = string
  default     = "northcentralus"
  nullable    = false
}

variable "name_suffix" {
  description = "Short lowercase token used to make the storage account name globally unique."
  type        = string
  default     = "jawa"
  nullable    = false

  validation {
    condition     = can(regex("^[a-z0-9]{2,8}$", var.name_suffix))
    error_message = "name_suffix must be 2-8 lowercase alphanumeric characters."
  }
}

variable "resource_group_name" {
  description = "Resource group dedicated to Terraform remote state. Keep this separate from garage-dev-rg."
  type        = string
  default     = "garage-tfstate-rg"
  nullable    = false
}

variable "subscription_id" {
  description = "Azure subscription ID for the azurerm provider. Omit to use ARM_SUBSCRIPTION_ID or Azure CLI."
  type        = string
  default     = null
}

variable "tags" {
  description = "Tags applied to Terraform state resources."
  type        = map(string)
  nullable    = false
  default = {
    managed_by = "terraform"
    project    = "garage"
    purpose    = "tfstate"
  }
}
