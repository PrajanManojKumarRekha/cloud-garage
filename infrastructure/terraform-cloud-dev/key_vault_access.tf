# Least privilege: read access to the one secret project-service needs, not the whole vault.
resource "azurerm_role_assignment" "apps_db_password_reader" {
  principal_id         = data.azurerm_user_assigned_identity.apps.principal_id
  principal_type       = "ServicePrincipal"
  role_definition_name = "Key Vault Secrets User"
  scope                = local.db_password_secret_scope
}

# Container Apps resolves Key Vault references when the revision is created, so the role
# assignment has to propagate first.
resource "time_sleep" "db_password_rbac" {
  create_duration = "60s"

  depends_on = [azurerm_role_assignment.apps_db_password_reader]
}

# project-service saves, reads, deletes, recovers, and purges repository tokens, so it needs
# Secrets Officer. Scoped to the credentials vault only, never the platform vault.
resource "azurerm_role_assignment" "apps_repo_credentials_officer" {
  principal_id         = data.azurerm_user_assigned_identity.apps.principal_id
  principal_type       = "ServicePrincipal"
  role_definition_name = "Key Vault Secrets Officer"
  scope                = data.azurerm_key_vault.repo_credentials.id
}

