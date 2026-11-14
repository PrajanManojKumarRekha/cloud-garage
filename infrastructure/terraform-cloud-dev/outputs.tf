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

output "project_service_internal_fqdn" {
  description = "Internal-only FQDN of project-service. Not reachable from outside the environment."
  value       = azurerm_container_app.project_service.ingress[0].fqdn
}

output "user_service_internal_fqdn" {
  description = "Internal-only FQDN of user-service. Not reachable from outside the environment."
  value       = azurerm_container_app.user_service.ingress[0].fqdn
}

output "repository_integration_service_internal_fqdn" {
  description = "Internal-only FQDN of repository-integration-service. Not reachable from outside the environment."
  value       = azurerm_container_app.repository_integration_service.ingress[0].fqdn
}
