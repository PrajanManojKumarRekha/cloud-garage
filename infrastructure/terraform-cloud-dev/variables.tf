variable "acr_name" {
  description = "Name of the existing Azure Container Registry that holds Garage images."
  type        = string
  nullable    = false
}

variable "api_gateway_image_tag" {
  description = "api-gateway image tag in ACR. Use the git short SHA of the commit that was built."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9_.-]{1,128}$", var.api_gateway_image_tag)) && var.api_gateway_image_tag != "latest"
    error_message = "api_gateway_image_tag must be a valid, immutable image tag (not 'latest')."
  }
}

variable "container_app_environment_name" {
  description = "Name of the standard (non-Express) Container Apps environment this root creates for cloud-dev."
  type        = string
  nullable    = false
}

variable "container_apps_identity_name" {
  description = "Name of the existing user-assigned identity that apps use for ACR pull and Key Vault reads."
  type        = string
  nullable    = false
}

variable "diagnosis_database_url_secret_id" {
  description = "Key Vault secret URI for the Diagnosis Service PostgreSQL URL."
  type        = string
  nullable    = false
}

variable "diagnosis_gemini_api_key_secret_id" {
  description = "Key Vault secret URI for the Diagnosis Service Gemini API key."
  type        = string
  nullable    = false
}

variable "diagnosis_openai_api_key_secret_id" {
  description = "Key Vault secret URI for the Diagnosis Service OpenAI API key."
  type        = string
  nullable    = false
}

variable "diagnosis_service_image_tag" {
  description = "diagnosis-service image tag in ACR. Use the git short SHA of the commit that was built."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9_.-]{1,128}$", var.diagnosis_service_image_tag)) && var.diagnosis_service_image_tag != "latest"
    error_message = "diagnosis_service_image_tag must be a valid, immutable image tag (not 'latest')."
  }
}

variable "diagnosis_service_min_replicas" {
  description = "Minimum Diagnosis Service replicas. Must remain one while the app hosts a Service Bus consumer."
  type        = number
  default     = 1
  nullable    = false

  validation {
    condition     = var.diagnosis_service_min_replicas == 1
    error_message = "diagnosis_service_min_replicas must be 1 because the Service Bus worker has no queue-triggered scaler."
  }
}

variable "diagnosis_sandbox_backend" {
  description = "Where the Diagnosis Service builds and measures users' code. none: no real benchmarking, so diagnoses finish as not measured. remote: the sandbox worker VM from infrastructure/terraform-sandbox."
  type        = string
  default     = "none"
  nullable    = false

  validation {
    condition     = contains(["none", "remote"], var.diagnosis_sandbox_backend)
    error_message = "diagnosis_sandbox_backend must be none or remote (docker is for local development only)."
  }
}

variable "diagnosis_sandbox_storage_account_url" {
  description = "Blob URL of the sandbox storage account: the storage_account_url output of infrastructure/terraform-sandbox. Required when diagnosis_sandbox_backend is remote."
  type        = string
  default     = ""
  nullable    = false

  validation {
    condition     = var.diagnosis_sandbox_backend != "remote" || startswith(var.diagnosis_sandbox_storage_account_url, "https://")
    error_message = "diagnosis_sandbox_storage_account_url must be an https:// URL when diagnosis_sandbox_backend is remote."
  }
}

variable "diagnosis_service_bus_concurrency" {
  description = "Maximum number of Service Bus diagnosis messages the worker can process concurrently."
  type        = number
  default     = 1
  nullable    = false

  validation {
    condition     = var.diagnosis_service_bus_concurrency >= 1 && var.diagnosis_service_bus_concurrency <= 64 && var.diagnosis_service_bus_concurrency == floor(var.diagnosis_service_bus_concurrency)
    error_message = "diagnosis_service_bus_concurrency must be an integer from 1 to 64."
  }
}

variable "diagnosis_service_bus_lock_renewal_seconds" {
  description = "Maximum seconds to renew a Service Bus message lock while a diagnosis job runs."
  type        = number
  default     = 3600
  nullable    = false

  validation {
    condition     = var.diagnosis_service_bus_lock_renewal_seconds >= 30 && var.diagnosis_service_bus_lock_renewal_seconds <= 86400 && var.diagnosis_service_bus_lock_renewal_seconds == floor(var.diagnosis_service_bus_lock_renewal_seconds)
    error_message = "diagnosis_service_bus_lock_renewal_seconds must be an integer from 30 to 86400."
  }
}

variable "db_password_secret_name" {
  description = "Name of the existing Key Vault secret holding the Supabase database password."
  type        = string
  default     = "db-password"
  nullable    = false
}

variable "frontend_origin" {
  description = "Browser origin allowed by the gateway CORS policy. Angular always runs locally."
  type        = string
  default     = "http://localhost:4200"
  nullable    = false
}

variable "jwt_audience" {
  description = "Expected access-token audience (the Auth0 API identifier). Not a secret."
  type        = string
  nullable    = false
}

variable "jwt_issuer_uri" {
  description = "OIDC issuer URI used to validate access tokens (the Auth0 tenant). Not a secret."
  type        = string
  nullable    = false
}

variable "key_vault_name" {
  description = "Name of the existing Key Vault."
  type        = string
  nullable    = false
}

variable "project_db_host" {
  description = "Supabase session-pooler host."
  type        = string
  nullable    = false
}

variable "project_db_name" {
  description = "Supabase database name."
  type        = string
  default     = "postgres"
  nullable    = false
}

variable "project_db_port" {
  description = "Supabase session-pooler port."
  type        = number
  default     = 5432
  nullable    = false
}

variable "project_db_username" {
  description = "Supabase session-pooler username (postgres.<project-ref>). Not a secret."
  type        = string
  nullable    = false
}

variable "project_service_image_tag" {
  description = "project-service image tag in ACR. Use the git short SHA of the commit that was built."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9_.-]{1,128}$", var.project_service_image_tag)) && var.project_service_image_tag != "latest"
    error_message = "project_service_image_tag must be a valid, immutable image tag (not 'latest')."
  }
}

variable "redis_image" {
  description = "Redis image for the gateway rate limiter."
  type        = string
  default     = "docker.io/library/redis:7.4-alpine"
  nullable    = false
}

variable "repo_credentials_key_vault_name" {
  description = "Name of the existing Key Vault that holds repository credentials."
  type        = string
  nullable    = false
}

variable "resource_group_name" {
  description = "Name of the existing resource group that holds the shared platform."
  type        = string
  nullable    = false
}

variable "subscription_id" {
  description = "Azure subscription ID for the azurerm provider. Omit to use ARM_SUBSCRIPTION_ID or Azure CLI."
  type        = string
  default     = null
}

variable "tags" {
  description = "Tags applied to the cloud-dev Container Apps."
  type        = map(string)
  nullable    = false
  default     = {}
}

variable "user_service_image_tag" {
  description = "user-service image tag in ACR. Use the git short SHA of the commit that was built."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9_.-]{1,128}$", var.user_service_image_tag)) && var.user_service_image_tag != "latest"
    error_message = "user_service_image_tag must be a valid, immutable image tag (not 'latest')."
  }
}

variable "metrics_scraper_identity_name" {
  description = "User-assigned identity for the cloud-dev Prometheus metrics scraper (remote write)."
  type        = string
  default     = "garage-dev-metrics-scraper"
  nullable    = false
}

variable "monitor_workspace_name" {
  description = "Azure Monitor workspace name for Managed Prometheus metrics."
  type        = string
  default     = "garage-cloud-dev-amw"
  nullable    = false
}

variable "monitor_workspace_location" {
  description = "Region for the Azure Monitor workspace. Must be in the subscription allowed-region policy and support Microsoft.Monitor/accounts (not northcentralus)."
  type        = string
  default     = "westus"
  nullable    = false
}

variable "prometheus_image" {
  description = "Prometheus image for the in-environment metrics scraper (>= 2.45 for Azure AD remote_write)."
  type        = string
  default     = "docker.io/prom/prometheus:v3.1.0"
  nullable    = false
}

variable "repository_integration_service_min_replicas" {
  description = "Minimum Repository Integration Service replicas. 0 scales it to zero when idle: the first repository download after a quiet spell then waits for a cold start, which the Diagnosis Service allows for and retries. 1 keeps it warm, for example while benchmarking."
  type        = number
  default     = 0
  nullable    = false

  validation {
    condition     = contains([0, 1], var.repository_integration_service_min_replicas)
    error_message = "repository_integration_service_min_replicas must be 0 or 1 (max_replicas is 1)."
  }
}

variable "user_service_min_replicas" {
  description = "Minimum User Service replicas. The gateway resolves the caller's identity through it on every request and gives up after 2 s, so at 0 the first page after a quiet spell fails with 'account services unavailable' while it cold-starts (about 20 s). 1 keeps it warm."
  type        = number
  default     = 1
  nullable    = false

  validation {
    condition     = contains([0, 1], var.user_service_min_replicas)
    error_message = "user_service_min_replicas must be 0 or 1 (max_replicas is 1)."
  }
}

variable "repository_integration_service_image_tag" {
  description = "repository-integration-service image tag in ACR. Use the git short SHA of the commit that was built."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9_.-]{1,128}$", var.repository_integration_service_image_tag)) && var.repository_integration_service_image_tag != "latest"
    error_message = "repository_integration_service_image_tag must be a valid, immutable image tag (not 'latest')."
  }
}
