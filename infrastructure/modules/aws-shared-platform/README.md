# AWS Shared Platform Module

Persistent Tier-1 foundation for ephemeral per-app namespaces:
- Private multi-AZ VPC + VPC Flow Logs
- Persistent KMS-encrypted ECR repository
- Private EKS cluster with OIDC provider, `aws-ebs-csi-driver` add-on, and scale-to-zero (`min_size = 0`) node group
