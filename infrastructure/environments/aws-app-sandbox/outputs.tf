output "vpc_id" {
  value = module.app_stack.vpc_id
}

output "ecr_repository_url" {
  value = module.app_stack.ecr_repository_url
}

output "eks_cluster_name" {
  value = module.app_stack.eks_cluster_name
}

output "eks_cluster_endpoint" {
  value = module.app_stack.eks_cluster_endpoint
}

output "rds_endpoint" {
  value = module.app_stack.rds_endpoint
}

output "rds_secret_arn" {
  value = module.app_stack.rds_secret_arn
}
