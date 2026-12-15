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

output "ingress_mode" {
  value = module.shared_platform.ingress_mode
}

output "base_domain" {
  value = module.shared_platform.base_domain
}

output "global_static_ip_name" {
  value = module.shared_platform.global_static_ip_name
}

output "global_static_ip_address" {
  value = module.shared_platform.global_static_ip_address
}
