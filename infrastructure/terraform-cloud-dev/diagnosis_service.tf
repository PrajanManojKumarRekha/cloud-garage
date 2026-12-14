# Internal ingress only: reachable from apps in this environment as
# http://diagnosis-service, never from the public internet.
resource "azurerm_container_app" "diagnosis_service" {
  container_app_environment_id = azurerm_container_app_environment.cloud_dev.id
  name                         = local.diagnosis_service_name
  resource_group_name          = data.azurerm_resource_group.main.name
  revision_mode                = "Single"
  tags                         = local.common_tags
  workload_profile_name        = "Consumption"

  identity {
    type         = "UserAssigned"
    identity_ids = [data.azurerm_user_assigned_identity.apps.id]
  }

  registry {
    identity = data.azurerm_user_assigned_identity.apps.id
    server   = data.azurerm_container_registry.main.login_server
  }

  secret {
    identity            = data.azurerm_user_assigned_identity.apps.id
    key_vault_secret_id = var.diagnosis_database_url_secret_id
    name                = "diagnosis-database-url"
  }

  secret {
    identity            = data.azurerm_user_assigned_identity.apps.id
    key_vault_secret_id = var.diagnosis_gemini_api_key_secret_id
    name                = "diagnosis-gemini-api-key"
  }

  secret {
    identity            = data.azurerm_user_assigned_identity.apps.id
    key_vault_secret_id = var.diagnosis_openai_api_key_secret_id
    name                = "diagnosis-openai-api-key"
  }

  secret {
    identity            = data.azurerm_user_assigned_identity.apps.id
    key_vault_secret_id = local.internal_api_secret_id
    name                = "internal-api-secret"
  }

  template {
    # The app hosts the queue consumer; without a queue-triggered scaler it must stay running.
    min_replicas = var.diagnosis_service_min_replicas
    max_replicas = 1

    http_scale_rule {
      name                = "http-scaler"
      concurrent_requests = 10
    }

    container {
      cpu    = 0.5
      image  = local.diagnosis_service_image
      memory = "1Gi"
      name   = "diagnosis-service"

      env {
        name  = "DIAGNOSIS_ENVIRONMENT"
        value = "dev"
      }

      # DefaultAzureCredential uses this client ID to select the attached user-assigned identity.
      env {
        name  = "AZURE_CLIENT_ID"
        value = data.azurerm_user_assigned_identity.apps.client_id
      }

      env {
        name  = "DIAGNOSIS_SERVICE_BUS_NAMESPACE"
        value = "${local.diagnosis_service_bus_namespace_name}.servicebus.windows.net"
      }

      env {
        name  = "DIAGNOSIS_SERVICE_BUS_QUEUE_NAME"
        value = local.diagnosis_service_bus_queue_name
      }

      env {
        name  = "DIAGNOSIS_SERVICE_BUS_CONCURRENCY"
        value = tostring(var.diagnosis_service_bus_concurrency)
      }

      env {
        name  = "DIAGNOSIS_SERVICE_BUS_LOCK_RENEWAL_SECONDS"
        value = tostring(var.diagnosis_service_bus_lock_renewal_seconds)
      }

      env {
        name  = "PROJECT_SERVICE_URI"
        value = "http://${azurerm_container_app.project_service.name}"
      }

      # Linked repositories, their files and archives come from here since SCRUM-140.
      env {
        name  = "REPOSITORY_SERVICE_URI"
        value = "http://${azurerm_container_app.repository_integration_service.name}"
      }

      # The code-change prompt for a real service is large; at the 60 s default the fallback model timed out on it.
      env {
        name  = "DIAGNOSIS_LLM_TIMEOUT_PER_PROVIDER"
        value = "180"
      }

      env {
        name  = "DIAGNOSIS_LLM_TIMEOUT_OVERALL"
        value = "300"
      }

      # Real benchmarking in the Azure sandbox. "none" (the default) leaves every diagnosis "not measured".
      env {
        name  = "DIAGNOSIS_SANDBOX_BACKEND"
        value = var.diagnosis_sandbox_backend
      }

      dynamic "env" {
        for_each = var.diagnosis_sandbox_backend == "remote" ? {
          DIAGNOSIS_SANDBOX_STORAGE_ACCOUNT_URL = var.diagnosis_sandbox_storage_account_url
          DIAGNOSIS_SANDBOX_RESULTS_URL         = "http://${local.diagnosis_service_name}"
        } : {}

        content {
          name  = env.key
          value = env.value
        }
      }

      env {
        name        = "DIAGNOSIS_DATABASE_URL"
        secret_name = "diagnosis-database-url"
      }

      env {
        name        = "DIAGNOSIS_GEMINI_API_KEY"
        secret_name = "diagnosis-gemini-api-key"
      }

      env {
        name        = "DIAGNOSIS_OPENAI_API_KEY"
        secret_name = "diagnosis-openai-api-key"
      }

      env {
        name        = "INTERNAL_API_SECRET"
        secret_name = "internal-api-secret"
      }

      startup_probe {
        failure_count_threshold = 10
        initial_delay           = 5
        interval_seconds        = 5
        path                    = "/health"
        port                    = 8080
        timeout                 = 3
        transport               = "HTTP"
      }

      liveness_probe {
        failure_count_threshold = 3
        interval_seconds        = 10
        path                    = "/health"
        port                    = 8080
        timeout                 = 3
        transport               = "HTTP"
      }

      readiness_probe {
        failure_count_threshold = 3
        interval_seconds        = 5
        path                    = "/health"
        port                    = 8080
        timeout                 = 3
        transport               = "HTTP"
      }
    }
  }

  ingress {
    allow_insecure_connections = true
    external_enabled           = false
    target_port                = 8080
    transport                  = "http"

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  depends_on = [
    azapi_update_resource.cloud_dev_environment_mode,
    time_sleep.diagnosis_secrets_rbac,
    azurerm_role_assignment.diagnosis_service_bus_sender,
    azurerm_role_assignment.diagnosis_service_bus_receiver,
  ]
}
