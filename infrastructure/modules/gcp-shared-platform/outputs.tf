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
  value = "gce-internal"
}
