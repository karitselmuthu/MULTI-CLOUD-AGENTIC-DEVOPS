output "network_id" {
  description = "Sandbox VPC network identifier."
  value       = google_compute_network.sandbox.id
}

output "private_subnet_id" {
  description = "Private subnetwork identifier."
  value       = google_compute_subnetwork.private.id
}

output "registry_url" {
  description = "Private Artifact Registry Docker repository URL."
  value       = "${google_artifact_registry_repository.images.location}-docker.pkg.dev/${google_artifact_registry_repository.images.project}/${google_artifact_registry_repository.images.repository_id}"
}
