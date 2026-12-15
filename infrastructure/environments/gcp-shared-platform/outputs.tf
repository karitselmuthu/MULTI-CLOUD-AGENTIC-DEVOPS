output "artifact_registry_url" {
  value = module.shared_platform.artifact_registry_url
}

output "gke_cluster_name" {
  value = module.shared_platform.gke_cluster_name
}

output "gke_cluster_endpoint" {
  value = module.shared_platform.gke_cluster_endpoint
}

output "storage_class" {
  value = module.shared_platform.storage_class
}

output "ingress_class" {
  value = module.shared_platform.ingress_class
}
