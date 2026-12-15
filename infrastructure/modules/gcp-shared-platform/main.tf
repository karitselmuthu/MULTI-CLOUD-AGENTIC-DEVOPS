resource "google_compute_network" "platform" {
  name                    = "${var.name}-vpc"
  auto_create_subnetworks = false
  routing_mode            = "REGIONAL"
}

resource "google_compute_subnetwork" "private" {
  name                     = "${var.name}-private"
  ip_cidr_range            = var.subnet_cidr
  region                   = var.region
  network                  = google_compute_network.platform.id
  private_ip_google_access = true

  log_config {
    aggregation_interval = "INTERVAL_5_SEC"
    flow_sampling        = 0.5
    metadata             = "INCLUDE_ALL_METADATA"
  }

  secondary_ip_range {
    range_name    = "pods"
    ip_cidr_range = var.pods_cidr
  }

  secondary_ip_range {
    range_name    = "services"
    ip_cidr_range = var.services_cidr
  }
}

# Persistent container registry retained across EOD app teardowns.
resource "google_artifact_registry_repository" "shared" {
  location      = var.region
  repository_id = "${var.name}-apps"
  description   = "Persistent shared application container repository."
  format        = "DOCKER"
  docker_config {
    immutable_tags = true
  }
  labels = var.labels
}

resource "google_container_cluster" "shared" {
  name                = "${var.name}-gke"
  location            = var.region
  enable_autopilot    = true
  network             = google_compute_network.platform.id
  subnetwork          = google_compute_subnetwork.private.id
  deletion_protection = true

  ip_allocation_policy {
    cluster_secondary_range_name  = "pods"
    services_secondary_range_name = "services"
  }

  private_cluster_config {
    enable_private_nodes    = true
    enable_private_endpoint = true
    master_ipv4_cidr_block  = var.master_ipv4_cidr_block
  }

  master_authorized_networks_config {
    cidr_blocks {
      cidr_block   = var.subnet_cidr
      display_name = "private-vpc-subnet"
    }
  }

  release_channel {
    channel = "REGULAR"
  }

  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }

  resource_labels = var.labels
}

resource "google_compute_global_address" "ingress" {
  count = var.ingress_mode == "external" ? 1 : 0
  name  = "${var.name}-ingress-ip"
}

resource "google_compute_router" "platform" {
  count   = var.ingress_mode == "external" ? 1 : 0
  name    = "${var.name}-router"
  region  = var.region
  network = google_compute_network.platform.id
}

resource "google_compute_router_nat" "platform" {
  count                              = var.ingress_mode == "external" ? 1 : 0
  name                               = "${var.name}-nat"
  router                             = google_compute_router.platform[0].name
  region                             = var.region
  nat_ip_allocate_option             = "AUTO_ONLY"
  source_subnetwork_ip_ranges_to_nat = "ALL_SUBNETWORKS_ALL_IP_RANGES"
}

resource "google_dns_record_set" "wildcard" {
  count        = var.ingress_mode == "external" && var.base_domain != "" && var.cloud_dns_zone_name != "" ? 1 : 0
  name         = "*.${trimsuffix(var.base_domain, ".")}."
  managed_zone = var.cloud_dns_zone_name
  type         = "A"
  ttl          = 300
  rrdatas      = [google_compute_global_address.ingress[0].address]
}
