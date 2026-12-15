output "vpc_id" {
  value = aws_vpc.platform.id
}

output "private_subnet_ids" {
  value = [for s in aws_subnet.private : s.id]
}

output "public_subnet_ids" {
  value = [for s in aws_subnet.public : s.id]
}

output "ecr_repository_url" {
  value = aws_ecr_repository.shared.repository_url
}

output "eks_cluster_name" {
  value = aws_eks_cluster.shared.name
}

output "eks_cluster_endpoint" {
  value = aws_eks_cluster.shared.endpoint
}

output "oidc_provider_arn" {
  value = aws_iam_openid_connect_provider.eks.arn
}

output "storage_class" {
  value = "gp3"
}

output "ingress_class" {
  value = "alb"
}

output "alb_group_name" {
  value = var.shared_alb_group_name
}

output "alb_scheme" {
  value = var.alb_scheme
}

output "base_domain" {
  value = var.base_domain
}

output "acm_certificate_arn" {
  value = var.acm_certificate_arn != "" ? var.acm_certificate_arn : (length(aws_acm_certificate_validation.wildcard) > 0 ? aws_acm_certificate_validation.wildcard[0].certificate_arn : "")
}
