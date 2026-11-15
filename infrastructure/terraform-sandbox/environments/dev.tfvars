# Non-secret settings only. Image tags, the caller's object ids and the VM's public key are passed on the
# command line (see backend.tf).

subscription_id = "7f2d5655-1fdf-4c1b-9837-c2edae40696c"

resource_group_name = "garage-dev-rg"
acr_name            = "garagedevacrjawa"
name_suffix         = "jawa"

tags = {
  environment = "cloud-dev"
  managed_by  = "terraform"
  project     = "garage"
}
