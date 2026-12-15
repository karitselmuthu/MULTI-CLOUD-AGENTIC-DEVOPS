# AWS App Sandbox Root

Provisions an account-guarded private AWS EKS + RDS PostgreSQL + ECR application environment using `../../modules/aws-app-stack`.
Intended to be planned by the control plane (`EXECUTION_MODE=live`), evaluated by OPA (`infrastructure/policies/sandbox_plan.rego`), approved by binary plan SHA-256, and applied before Helm/Argo CD deployment.
