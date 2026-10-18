environment         = "dev"
location            = "northcentralus"
name_suffix         = "jawa"
resource_group_name = "garage-dev-rg"

container_app_environment_name = "garage-dev-cae"

acr_sku       = "Basic"
key_vault_sku = "standard"

subscription_id = "7f2d5655-1fdf-4c1b-9837-c2edae40696c"

tags = {
  environment = "dev"
  managed_by  = "terraform"
  project     = "garage"
}
