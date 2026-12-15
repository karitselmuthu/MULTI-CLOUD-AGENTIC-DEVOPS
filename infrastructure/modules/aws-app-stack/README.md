# AWS App Stack Module

Provisions a private, KMS-encrypted multi-AZ application stack on AWS:
- VPC with CloudWatch VPC Flow Logs and >=2 private subnets
- Immutable KMS-encrypted ECR repository with scan-on-push
- Private Amazon EKS cluster (secrets KMS encryption, control plane logging) + managed node group
- Multi-AZ private RDS PostgreSQL 16 instance (`rds.force_ssl = 1`, Secrets Manager managed password, IAM auth, 7-day backups)
