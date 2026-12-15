provider "google" {
  project = var.gcp_project_id
  region  = var.gcp_region
}

module "shared_platform" {
  source = "../../modules/gcp-shared-platform"

  project_id = var.gcp_project_id
  name       = var.name
  region     = var.gcp_region
  labels = {
    owner       = var.owner
    cost_center = var.cost_center
    environment = "sandbox"
  }
}
