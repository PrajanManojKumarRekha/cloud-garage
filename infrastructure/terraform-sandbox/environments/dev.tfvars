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

# What is deployed today (SCRUM-147 cloud run), so a plan proposes no change to the VM.
# Burstable: fine for proving the pipeline, not for comparable numbers (see README).
vm_size            = "Standard_B4as_v2"
allow_burstable_vm = true
worker_image_tag   = "18ce3f7"
harness_image_tag  = "18ce3f7"

# Who may send sandbox commands: the cloud Diagnosis Service's identity (garage-dev-apps)
# and Prajan's own sign-in for running the Azure end-to-end tests.
diagnosis_principal_ids = [
  "b54af5db-0576-4a19-baf4-2f5b15304eab",
  "e18f407e-baec-4ba8-b6a8-5c991698a7f7",
]
