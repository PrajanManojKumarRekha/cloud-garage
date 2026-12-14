# Internal ingress: reachable from apps in this environment, never from the public internet.
resource "azurerm_container_app" "user_service" {
  container_app_environment_id = azurerm_container_app_environment.cloud_dev.id
  name                         = "user-service"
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

  template {
    min_replicas = var.user_service_min_replicas
    max_replicas = 1

    http_scale_rule {
      name                = "http-scaler"
      concurrent_requests = 10
    }

    container {
      cpu    = 0.5
      image  = local.user_service_image
      memory = "1Gi"
      name   = "user-service"

      env {
        name  = "SPRING_PROFILES_ACTIVE"
        value = "dev-cloud"
      }

      env {
        name  = "USER_DB_URL"
        value = local.project_db_url
      }

      env {
        name  = "USER_DB_USERNAME"
        value = var.project_db_username
      }

      env {
        name        = "USER_DB_PASSWORD"
        secret_name = "db-password"
      }

      env {
        name  = "SPRING_DATA_REDIS_HOST"
        value = azurerm_container_app.user_redis.name
      }

      env {
        name  = "SPRING_DATA_REDIS_PORT"
        value = "6381" # user-redis's exposed port (see user_redis.tf)
      }

      # application.yml's 250ms is too short for a new connection through the environment's TCP
      # ingress; the handshake times out and every identity request fails.
      env {
        name  = "SPRING_DATA_REDIS_CONNECT_TIMEOUT"
        value = "2s"
      }

      env {
        name  = "SPRING_DATA_REDIS_TIMEOUT"
        value = "2s"
      }

      env {
        name  = "JWT_ISSUER_URI"
        value = var.jwt_issuer_uri
      }

      env {
        name  = "JWT_AUDIENCE"
        value = var.jwt_audience
      }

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
    azurerm_container_app.user_redis,
  ]
}
