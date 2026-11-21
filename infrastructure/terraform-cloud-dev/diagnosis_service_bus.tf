locals {
  diagnosis_service_bus_namespace_name = "garage-diagnosis-${substr(sha1(data.azurerm_resource_group.main.id), 0, 12)}"
  diagnosis_service_bus_queue_name     = "diagnosis-jobs"
}

resource "azurerm_servicebus_namespace" "diagnosis" {
  name                = local.diagnosis_service_bus_namespace_name
  location            = data.azurerm_resource_group.main.location
  resource_group_name = data.azurerm_resource_group.main.name
  sku                 = "Standard"

  local_auth_enabled  = false
  minimum_tls_version = "1.2"
  tags                = local.common_tags
}

resource "azurerm_servicebus_queue" "diagnosis_jobs" {
  name         = local.diagnosis_service_bus_queue_name
  namespace_id = azurerm_servicebus_namespace.diagnosis.id

  lock_duration                        = "PT5M"
  default_message_ttl                  = "PT1H"
  max_delivery_count                   = 10
  dead_lettering_on_message_expiration = true
  requires_duplicate_detection         = false
  requires_session                     = false
}

resource "azurerm_role_assignment" "diagnosis_service_bus_sender" {
  principal_id         = data.azurerm_user_assigned_identity.apps.principal_id
  principal_type       = "ServicePrincipal"
  role_definition_name = "Azure Service Bus Data Sender"
  scope                = azurerm_servicebus_queue.diagnosis_jobs.id
}

resource "azurerm_role_assignment" "diagnosis_service_bus_receiver" {
  principal_id         = data.azurerm_user_assigned_identity.apps.principal_id
  principal_type       = "ServicePrincipal"
  role_definition_name = "Azure Service Bus Data Receiver"
  scope                = azurerm_servicebus_queue.diagnosis_jobs.id
}
