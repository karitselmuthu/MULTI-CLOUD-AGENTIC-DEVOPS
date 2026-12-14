# GCP sandbox module reference (local fixture)

This module declares a custom-mode VPC network (`auto_create_subnetworks = false`), a private subnetwork with `private_ip_google_access = true`, and a Docker Artifact Registry repository with `immutable_tags = true`. Inputs are `name`, `region`, `subnet_cidr`, and `labels` (`owner`, `cost_center`, and `environment=sandbox`). See `variables.tf` for exact validation rules. The module does not create Cloud NAT, GKE clusters, or Workload Identity pools and has not been applied in a GCP project.
