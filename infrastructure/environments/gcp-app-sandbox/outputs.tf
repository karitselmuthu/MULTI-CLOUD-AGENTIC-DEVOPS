output "network_id" {
  value = module.app_stack.network_id
}

output "artifact_registry_url" {
  value = module.app_stack.artifact_registry_url
}

output "gke_cluster_name" {
  value = module.app_stack.gke_cluster_name
}

output "gke_cluster_endpoint" {
  value = module.app_stack.gke_cluster_endpoint
}

output "cloudsql_connection_name" {
  value = module.app_stack.cloudsql_connection_name
}

output "cloudsql_private_ip" {
  value = module.app_stack.cloudsql_private_ip
}

output "workload_service_account" {
  value = module.app_stack.workload_service_account
}
