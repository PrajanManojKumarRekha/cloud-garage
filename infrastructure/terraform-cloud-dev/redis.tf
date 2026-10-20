# Gateway rate-limit store. Internal TCP ingress works without a custom VNet; the gateway
# reaches it as redis:6379. No volume, so state is lost on restart (acceptable for dev).
resource "azurerm_container_app" "redis" {
  container_app_environment_id = azurerm_container_app_environment.cloud_dev.id
  name                         = "redis"
  resource_group_name          = data.azurerm_resource_group.main.name
  revision_mode                = "Single"
  tags                         = local.common_tags
  workload_profile_name        = "Consumption"

  template {
    min_replicas = 1
    max_replicas = 1

    container {
      cpu    = 0.25
      image  = var.redis_image
      memory = "0.5Gi"
      name   = "redis"

      liveness_probe {
        port      = 6379
        transport = "TCP"
      }

      readiness_probe {
        port      = 6379
        transport = "TCP"
      }
    }
  }

  ingress {
    exposed_port     = 6379
    external_enabled = false
    target_port      = 6379
    transport        = "tcp"

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  depends_on = [azapi_update_resource.cloud_dev_environment_mode]
}
