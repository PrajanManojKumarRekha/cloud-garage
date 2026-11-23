# Internal ingress: reachable from apps in this environment, never from the public internet.
resource "azurerm_container_app" "repository_integration_service" {
  container_app_environment_id = azurerm_container_app_environment.cloud_dev.id
  name                         = "repository-integration-service"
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
    key_vault_secret_id = local.db_password_secret_id
    name                = "db-password"
  }

  # The shared secret for /internal calls, both ways: the Diagnosis Service sends it here, and this
  # service sends it to Project Service's ownership check.
  secret {
    identity            = data.azurerm_user_assigned_identity.apps.id
    key_vault_secret_id = local.internal_api_secret_id
    name                = "internal-api-secret"
  }

  template {
    min_replicas = var.repository_integration_service_min_replicas
    max_replicas = 1

    http_scale_rule {
      name                = "http-scaler"
      concurrent_requests = 10
    }

    container {
      cpu    = 0.5
      image  = local.repository_integration_service_image
      memory = "1Gi"
      name   = "repository-integration-service"

      env {
        name  = "SPRING_PROFILES_ACTIVE"
        value = "dev-cloud"
      }

      env {
        name  = "PROJECT_DB_URL"
        value = local.project_db_url
      }

      env {
        name  = "PROJECT_DB_USERNAME"
        value = var.project_db_username
      }

      env {
        name        = "PROJECT_DB_PASSWORD"
        secret_name = "db-password"
      }

      env {
        name  = "REPO_CREDENTIALS_VAULT_URI"
        value = data.azurerm_key_vault.repo_credentials.vault_uri
      }

      env {
        name  = "PROJECT_SERVICE_URI"
        value = "http://${azurerm_container_app.project_service.name}"
      }

      env {
        name        = "INTERNAL_API_SECRET"
        secret_name = "internal-api-secret"
      }

      # Tells DefaultAzureCredential which user-assigned identity to sign in as.
      env {
        name  = "AZURE_CLIENT_ID"
        value = data.azurerm_user_assigned_identity.apps.client_id
      }

      # JVM start, Flyway, and the first Supabase connection can take ~40s.
      startup_probe {
        failure_count_threshold = 10
        initial_delay           = 10
        interval_seconds        = 5
        path                    = "/actuator/health/liveness"
        port                    = 8080
        timeout                 = 3
        transport               = "HTTP"
      }

      liveness_probe {
        failure_count_threshold = 3
        interval_seconds        = 10
        path                    = "/actuator/health/liveness"
        port                    = 8080
        timeout                 = 3
        transport               = "HTTP"
      }

      readiness_probe {
        failure_count_threshold = 3
        interval_seconds        = 5
        path                    = "/actuator/health/readiness"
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
    time_sleep.db_password_rbac,
    time_sleep.diagnosis_secrets_rbac,
    azurerm_role_assignment.apps_repo_credentials_officer,
  ]
}
