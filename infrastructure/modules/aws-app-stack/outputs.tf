output "vpc_id" {
  value = aws_vpc.app.id
}

output "private_subnet_ids" {
  value = [for s in aws_subnet.private : s.id]
}

output "ecr_repository_url" {
  value = aws_ecr_repository.app.repository_url
}

output "eks_cluster_name" {
  value = aws_eks_cluster.app.name
}

output "eks_cluster_endpoint" {
  value = aws_eks_cluster.app.endpoint
}

output "rds_endpoint" {
  value = aws_db_instance.postgres.endpoint
}

output "rds_secret_arn" {
  value = aws_db_instance.postgres.master_user_secret[0].secret_arn
}
