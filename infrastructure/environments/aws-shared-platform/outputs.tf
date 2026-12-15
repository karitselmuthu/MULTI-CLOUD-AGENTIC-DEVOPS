output "ecr_repository_url" {
  value = module.shared_platform.ecr_repository_url
}

output "eks_cluster_name" {
  value = module.shared_platform.eks_cluster_name
}

output "eks_cluster_endpoint" {
  value = module.shared_platform.eks_cluster_endpoint
}

output "storage_class" {
  value = module.shared_platform.storage_class
}

output "ingress_class" {
  value = module.shared_platform.ingress_class
}

output "alb_group_name" {
  value = module.shared_platform.alb_group_name
}

output "alb_scheme" {
  value = module.shared_platform.alb_scheme
}

output "base_domain" {
  value = module.shared_platform.base_domain
}

output "acm_certificate_arn" {
  value = module.shared_platform.acm_certificate_arn
}
