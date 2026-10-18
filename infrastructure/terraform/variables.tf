variable "acr_sku" {
  description = "Azure Container Registry SKU. Basic is sufficient for the development environment."
  type        = string
  default     = "Basic"
  nullable    = false

  validation {
    condition     = contains(["Basic", "Standard", "Premium"], var.acr_sku)
    error_message = "acr_sku must be Basic, Standard, or Premium."
  }
}

variable "container_app_environment_name" {
  description = "Name of the shared Azure Container Apps environment. Individual apps are not created here."
  type        = string
  nullable    = false
}

variable "environment" {
  description = "Target deployment environment. Used in names, tags, and unique resource identifiers."
  type        = string
  nullable    = false

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be dev, staging, or prod."
  }
}

variable "key_vault_sku" {
  description = "Azure Key Vault SKU name."
  type        = string
  default     = "standard"
  nullable    = false

  validation {
    condition     = contains(["standard", "premium"], var.key_vault_sku)
    error_message = "key_vault_sku must be standard or premium."
  }
}

variable "location" {
  description = "Azure region for Garage development resources."
  type        = string
  default     = "northcentralus"
  nullable    = false
}

variable "name_suffix" {
  description = "Short lowercase token used to make ACR, Key Vault, and related names globally unique."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-z0-9]{2,8}$", var.name_suffix))
    error_message = "name_suffix must be 2-8 lowercase alphanumeric characters."
  }
}

variable "resource_group_name" {
  description = "Name of the Azure resource group that holds Garage development infrastructure."
  type        = string
  nullable    = false
}

variable "subscription_id" {
  description = "Azure subscription ID for the azurerm provider. Omit to use ARM_SUBSCRIPTION_ID or Azure CLI."
  type        = string
  default     = null
}

variable "tags" {
  description = "Common Azure resource tags applied to all Garage infrastructure resources."
  type        = map(string)
  nullable    = false
  default = {
    managed_by = "terraform"
    project    = "garage"
  }
}
