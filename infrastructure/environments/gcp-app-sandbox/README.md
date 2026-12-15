# GCP App Sandbox Root

Provisions a project-pinned private GCP GKE Autopilot + Cloud SQL PostgreSQL + Artifact Registry environment using `../../modules/gcp-app-stack`.
Intended to be planned by the control plane (`EXECUTION_MODE=live`), evaluated by OPA (`infrastructure/policies/sandbox_plan.rego`), approved by binary plan SHA-256, and applied before Helm/Argo CD deployment.
