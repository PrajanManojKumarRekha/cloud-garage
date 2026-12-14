# Always-on Prometheus remote-write agent; scrapes project-service inside the CAE (internal DNS).
resource "azurerm_container_app" "metrics_scraper" {
  container_app_environment_id = azurerm_container_app_environment.cloud_dev.id
  name                         = "metrics-scraper"
  resource_group_name          = data.azurerm_resource_group.main.name
  revision_mode                = "Single"
  tags                         = local.common_tags
  workload_profile_name        = "Consumption"

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.metrics_scraper.id]
  }

  secret {
    name  = "prometheus-config"
    value = local.prometheus_scraper_config
  }

  template {
    min_replicas = 1
    max_replicas = 1

    # azurerm 4.x Secret volumes mount each app secret by secret name (no path mapping).
    volume {
      name         = "prometheus-config"
      storage_type = "Secret"
    }

    container {
      cpu    = 0.25
      image  = var.prometheus_image
      memory = "0.5Gi"
      name   = "prometheus"

      args = [
        "--config.file=/etc/prometheus/prometheus-config",
        "--storage.tsdb.path=/tmp/prometheus",
        "--storage.tsdb.retention.time=2h",
        "--web.enable-lifecycle",
      ]

      env {
        name  = "AZURE_CLIENT_ID"
        value = azurerm_user_assigned_identity.metrics_scraper.client_id
      }

      volume_mounts {
        name = "prometheus-config"
        path = "/etc/prometheus"
      }

      liveness_probe {
        failure_count_threshold = 3
        interval_seconds        = 30
        path                    = "/-/healthy"
        port                    = 9090
        timeout                 = 3
        transport               = "HTTP"
      }

      readiness_probe {
        failure_count_threshold = 3
        interval_seconds        = 10
        path                    = "/-/ready"
        port                    = 9090
        timeout                 = 3
        transport               = "HTTP"
      }
    }
  }

  ingress {
    allow_insecure_connections = true
    external_enabled           = false
    target_port                = 9090
    transport                  = "http"

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  depends_on = [
    azapi_update_resource.cloud_dev_environment_mode,
    time_sleep.metrics_scraper_rbac,
    azurerm_container_app.project_service,
  ]
}