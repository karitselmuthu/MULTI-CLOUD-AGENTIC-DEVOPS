provider "google" {
  project = var.gcp_project_id
  region  = var.gcp_region
}

module "shared_platform" {
  source = "../../modules/gcp-shared-platform"

  project_id          = var.gcp_project_id
  name                = var.name
  region              = var.gcp_region
  ingress_mode        = var.ingress_mode
  base_domain         = var.base_domain
  cloud_dns_zone_name = var.cloud_dns_zone_name
  labels = {
    owner       = var.owner
    cost_center = var.cost_center
    environment = "sandbox"
  }
}
