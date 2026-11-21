# Public HTTPS entry point for cloud-dev, protected by Auth0 JWT validation only.
# Private networking is deferred; see docs/decisions/0001-cloud-dev-public-gateway.md.
resource "azurerm_container_app" "api_gateway" {
  container_app_environment_id = azurerm_container_app_environment.cloud_dev.id
  name                         = "api-gateway"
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

  template {
    min_replicas = 0
    max_replicas = 1

    container {
      cpu    = 0.5
      image  = local.api_gateway_image
      memory = "1Gi"
      name   = "api-gateway"

      env {
        name  = "SPRING_PROFILES_ACTIVE"
        value = "dev-cloud"
      }

      # Container Apps internal service discovery: app name on port 80.
      env {
        name  = "PROJECT_SERVICE_URI"
        value = "http://${azurerm_container_app.project_service.name}"
      }

      env {
        name  = "USER_SERVICE_URI"
        value = "http://${azurerm_container_app.user_service.name}"
      }

      env {
        name  = "DIAGNOSIS_SERVICE_URI"
        value = "http://${azurerm_container_app.diagnosis_service.name}"
      }

      env {
        name  = "REPOSITORY_INTEGRATION_SERVICE_URI"
        value = "http://${azurerm_container_app.repository_integration_service.name}"
      }

      env {
        name  = "SPRING_DATA_REDIS_HOST"
        value = azurerm_container_app.redis.name
      }

      env {
        name  = "SPRING_DATA_REDIS_PORT"
        value = "6379"
      }

      env {
        name  = "JWT_ISSUER_URI"
        value = var.jwt_issuer_uri
      }

      env {
        name  = "JWT_AUDIENCE"
        value = var.jwt_audience
      }

      env {
        name  = "FRONTEND_ORIGIN"
        value = var.frontend_origin
      }

      startup_probe {
        failure_count_threshold = 10
        initial_delay           = 5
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
    allow_insecure_connections = false
    external_enabled           = true
    target_port                = 8080
    transport                  = "auto"

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }
}
