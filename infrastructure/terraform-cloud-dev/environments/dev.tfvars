# Non-secret settings only. The database password stays in Key Vault (db-password).
# Image tags are passed on the command line: -var="api_gateway_image_tag=<git short sha>".

resource_group_name             = "garage-dev-rg"
container_app_environment_name  = "garage-cloud-dev-cae"
acr_name                        = "garagedevacrjawa"
key_vault_name                  = "garage-dev-kv-jawa"
repo_credentials_key_vault_name = "garage-dev-rc-jawa"
container_apps_identity_name    = "garage-dev-apps"

jwt_issuer_uri = "https://dev-o6bi0egy5euafjnh.us.auth0.com/"
jwt_audience   = "https://garage-project-service"
frontend_origin = "https://cloud-garage-garage-web-lyart.vercel.app"

project_db_host     = "aws-0-us-east-1.pooler.supabase.com"
project_db_port     = 5432
project_db_name     = "postgres"
project_db_username = "postgres.hinwbuncqvtatuafakff"

tags = {
  environment = "cloud-dev"
  managed_by  = "terraform"
  project     = "garage"
}

# Real benchmarking in the Azure sandbox (SCRUM-147). Keep "none" until the sandbox worker VM is running (see
# infrastructure/terraform-sandbox/README.md); then set "remote" and the storage URL from that stack's output.
diagnosis_sandbox_backend = "none"
# diagnosis_sandbox_storage_account_url = "<storage_account_url output of terraform-sandbox>"

# 0 lets the Repository Integration Service scale to zero; 1 keeps it warm (for example while benchmarking).
repository_integration_service_min_replicas = 0
