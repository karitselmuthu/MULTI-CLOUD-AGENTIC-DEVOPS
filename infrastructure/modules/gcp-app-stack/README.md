# GCP App Stack Module

Provisions a private, Workload Identity-enabled application stack on GCP:
- Custom VPC and private subnetwork with VPC Flow Logs and secondary pod/service ranges
- Private Service Access peering for Cloud SQL
- Immutable Docker Artifact Registry repository
- Private GKE Autopilot cluster (private nodes + private control plane endpoint, Workload Identity)
- Regional private Cloud SQL PostgreSQL 16 instance (private IP only, `ENCRYPTED_ONLY` SSL, PITR backups)
