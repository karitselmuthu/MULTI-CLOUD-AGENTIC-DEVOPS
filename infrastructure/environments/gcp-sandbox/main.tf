# The provider binds all operations to one explicitly approved GCP project.
# https://registry.terraform.io/providers/hashicorp/google/latest/docs/guides/provider_reference
provider "google" {
  project = var.gcp_project_id
  region  = var.gcp_region
}

module "sandbox" {
  source = "../../modules/gcp"

  name        = var.name
  region      = var.gcp_region
  subnet_cidr = var.subnet_cidr
  labels = {
    owner       = var.owner
    cost_center = var.cost_center
    environment = "sandbox"
  }
}
