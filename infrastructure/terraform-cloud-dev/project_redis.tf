# Project context cache. Internal TCP ingress; separate from gateway redis so cache
# evictions cannot drop rate-limit state. No volume, so cache is lost on restart (acceptable).
resource "azurerm_container_app" "project_redis" {
  container_app_environment_id = azurerm_container_app_environment.cloud_dev.id
  name                         = "project-redis"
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
      name   = "project-redis"

      # Cap memory so a runaway cache cannot starve the Consumption profile.
      args = [
        "redis-server",
        "--maxmemory", "128mb",
        "--maxmemory-policy", "allkeys-lru",
      ]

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
