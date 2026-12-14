output "acr_login_server" {
  description = "Registry login server to tag and push images against."
  value       = data.azurerm_container_registry.main.login_server
}

output "container_app_environment_default_domain" {
  description = "Default domain of the cloud-dev Container Apps environment."
  value       = azurerm_container_app_environment.cloud_dev.default_domain
}

output "api_gateway_url" {
  description = "Public HTTPS URL of the cloud-dev gateway. Must match frontend/garage-web/proxy.dev-cloud.json."
  value       = "https://${azurerm_container_app.api_gateway.ingress[0].fqdn}"
}

output "diagnosis_service_internal_fqdn" {
  description = "Internal-only FQDN of diagnosis-service. Not reachable from outside the environment."
  value       = azurerm_container_app.diagnosis_service.ingress[0].fqdn
}

output "diagnosis_service_bus_namespace_fqdn" {
  description = "Fully qualified namespace used by the Diagnosis Service Bus worker."
  value       = "${local.diagnosis_service_bus_namespace_name}.servicebus.windows.net"
}

output "diagnosis_service_bus_queue_name" {
  description = "Queue used for persisted Diagnosis Service jobs."
  value       = local.diagnosis_service_bus_queue_name
}

output "project_service_internal_fqdn" {
  description = "Internal-only FQDN of project-service. Not reachable from outside the environment."
  value       = azurerm_container_app.project_service.ingress[0].fqdn
}

output "user_service_internal_fqdn" {
  description = "Internal-only FQDN of user-service. Not reachable from outside the environment."
  value       = azurerm_container_app.user_service.ingress[0].fqdn
}

output "monitor_workspace_id" {
  description = "Resource ID of the cloud-dev Azure Monitor workspace (Managed Prometheus)."
  value       = azurerm_monitor_workspace.cloud_dev.id
}

output "monitor_workspace_query_endpoint" {
  description = "PromQL query endpoint for the cloud-dev Azure Monitor workspace."
  value       = azurerm_monitor_workspace.cloud_dev.query_endpoint
}

output "prometheus_remote_write_url" {
  description = "Remote-write URL for self-managed Prometheus (sensitive: do not log in CI)."
  value       = local.prometheus_remote_write_url
  sensitive   = true
}

output "metrics_scraper_internal_fqdn" {
  description = "Internal-only FQDN of the Prometheus metrics scraper."
  value       = azurerm_container_app.metrics_scraper.ingress[0].fqdn
}

output "repository_integration_service_internal_fqdn" {
  description = "Internal-only FQDN of repository-integration-service. Not reachable from outside the environment."
  value       = azurerm_container_app.repository_integration_service.ingress[0].fqdn
}
