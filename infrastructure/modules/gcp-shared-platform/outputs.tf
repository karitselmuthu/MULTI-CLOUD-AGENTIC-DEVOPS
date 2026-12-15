output "network_id" {
  value = google_compute_network.platform.id
}

output "subnetwork_id" {
  value = google_compute_subnetwork.private.id
}

output "artifact_registry_url" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.shared.repository_id}"
}

output "gke_cluster_name" {
  value = google_container_cluster.shared.name
}

output "gke_cluster_endpoint" {
  value = google_container_cluster.shared.endpoint
}

output "workload_identity_pool" {
  value = "${var.project_id}.svc.id.goog"
}

output "storage_class" {
  value = "standard-rwo"
}

output "ingress_class" {
  value = var.ingress_mode == "external" ? "gce" : "gce-internal"
}

output "ingress_mode" {
  value = var.ingress_mode
}

output "base_domain" {
  value = var.base_domain
}

output "global_static_ip_name" {
  value = length(google_compute_global_address.ingress) > 0 ? google_compute_global_address.ingress[0].name : ""
}

output "global_static_ip_address" {
  value = length(google_compute_global_address.ingress) > 0 ? google_compute_global_address.ingress[0].address : ""
}
