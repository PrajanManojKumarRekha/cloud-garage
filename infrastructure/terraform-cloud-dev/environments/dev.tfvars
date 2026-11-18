# Non-secret settings only. The database password stays in Key Vault (db-password).
# Image tags are passed on the command line: -var="api_gateway_image_tag=<git short sha>".

subscription_id = "7f2d5655-1fdf-4c1b-9837-c2edae40696c"

resource_group_name             = "garage-dev-rg"
container_app_environment_name  = "garage-cloud-dev-cae"
acr_name                        = "garagedevacrjawa"
key_vault_name                  = "garage-dev-kv-jawa"
repo_credentials_key_vault_name = "garage-dev-rc-jawa"
container_apps_identity_name    = "garage-dev-apps"

jwt_issuer_uri = "https://dev-o6bi0egy5euafjnh.us.auth0.com/"
jwt_audience   = "https://garage-project-service"

project_db_host     = "aws-0-us-east-1.pooler.supabase.com"
project_db_port     = 5432
project_db_name     = "postgres"
project_db_username = "postgres.hinwbuncqvtatuafakff"

tags = {
  environment = "cloud-dev"
  managed_by  = "terraform"
  project     = "garage"
}
