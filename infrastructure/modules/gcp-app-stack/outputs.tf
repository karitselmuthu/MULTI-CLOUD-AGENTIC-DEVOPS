output "network_id" {
  value = google_compute_network.app.id
}

output "subnetwork_id" {
  value = google_compute_subnetwork.private.id
}

output "artifact_registry_url" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.app.repository_id}"
}

output "gke_cluster_name" {
  value = google_container_cluster.app.name
}

output "gke_cluster_endpoint" {
  value = google_container_cluster.app.endpoint
}

output "cloudsql_connection_name" {
  value = google_sql_database_instance.postgres.connection_name
}

output "cloudsql_private_ip" {
  value = google_sql_database_instance.postgres.private_ip_address
}

output "workload_service_account" {
  value = google_service_account.app.email
}
