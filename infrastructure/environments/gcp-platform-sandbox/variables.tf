variable "gcp_project_id" {
  description = "Approved GCP sandbox project ID."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.gcp_project_id))
    error_message = "Use a valid 6-30 character GCP project ID."
  }
}

variable "gcp_region" {
  description = "Approved GCP region for Cloud Run and Artifact Registry."
  type        = string
  validation {
    condition     = can(regex("^[a-z]+-[a-z]+[0-9]+$", var.gcp_region))
    error_message = "Use a valid GCP region such as us-central1."
  }
}

variable "name" {
  description = "Unique lowercase prefix for sandbox platform resources."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,20}$", var.name))
    error_message = "Use 3-21 lowercase letters, digits, or hyphens, starting with a letter."
  }
}

variable "network_id" {
  description = "VPC network name or self-link for Direct VPC Egress."
  type        = string
}

variable "subnetwork_id" {
  description = "Private subnetwork name or self-link in gcp_region with Private Google Access enabled."
  type        = string
}

variable "ingress" {
  description = "Cloud Run API ingress policy; restricted to internal traffic or internal load balancer."
  type        = string
  default     = "INGRESS_TRAFFIC_INTERNAL_ONLY"
  validation {
    condition     = contains(["INGRESS_TRAFFIC_INTERNAL_ONLY", "INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER"], var.ingress)
    error_message = "Public Cloud Run ingress is forbidden for this sandbox; use INGRESS_TRAFFIC_INTERNAL_ONLY or INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER."
  }
}

variable "vpc_egress" {
  description = "Direct VPC Egress mode for Cloud Run workloads."
  type        = string
  default     = "ALL_TRAFFIC"
  validation {
    condition     = contains(["ALL_TRAFFIC", "PRIVATE_RANGES_ONLY"], var.vpc_egress)
    error_message = "vpc_egress must be ALL_TRAFFIC or PRIVATE_RANGES_ONLY."
  }
}

variable "image_uri" {
  description = "Artifact Registry image reference pinned to a sha256 digest."
  type        = string
  validation {
    condition     = can(regex("^[a-z0-9-]+-docker\\.pkg\\.dev/[a-z0-9-]+/[a-z0-9-]+/.+@sha256:[0-9a-f]{64}$", var.image_uri))
    error_message = "Pin an Artifact Registry image by sha256 digest."
  }
}

variable "artifact_registry_repository_id" {
  description = "Artifact Registry repository ID holding image_uri."
  type        = string
}

variable "artifact_registry_location" {
  description = "Artifact Registry location holding image_uri."
  type        = string
}

variable "database_url_secret_id" {
  description = "Secret Manager secret ID containing a complete PostgreSQL connection URL."
  type        = string
}

variable "temporal_api_key_secret_id" {
  description = "Secret Manager secret ID containing the Temporal Cloud API key."
  type        = string
}

variable "signing_key_secret_id" {
  description = "Secret Manager secret ID containing the HMAC agent signing key."
  type        = string
}

variable "dashboard_token_secret_id" {
  description = "Secret Manager secret ID containing the local dashboard bearer token."
  type        = string
}

variable "temporal_address" {
  description = "Temporal Cloud namespace endpoint, host:7233."
  type        = string
  validation {
    condition     = can(regex("^[A-Za-z0-9.-]+:7233$", var.temporal_address))
    error_message = "Use a Temporal Cloud host on port 7233."
  }
}

variable "temporal_namespace" {
  type = string
}

variable "dashboard_requester" {
  description = "Single approved sandbox operator email."
  type        = string
}

variable "owner" {
  type = string
}

variable "cost_center" {
  type = string
}

variable "api_min_instances" {
  description = "Keep at zero until the migration job succeeds."
  type        = number
  default     = 0
  validation {
    condition     = var.api_min_instances >= 0 && var.api_min_instances <= 2
    error_message = "Sandbox API min instances must be between zero and two."
  }
}

variable "api_max_instances" {
  description = "Upper scaling bound for the sandbox Cloud Run API service."
  type        = number
  default     = 1
  validation {
    condition     = var.api_max_instances >= 1 && var.api_max_instances <= 2
    error_message = "Sandbox API max instances must be one or two."
  }
}

variable "worker_instance_count" {
  description = "Keep at zero until the migration job succeeds."
  type        = number
  default     = 0
  validation {
    condition     = var.worker_instance_count >= 0 && var.worker_instance_count <= 1
    error_message = "Sandbox worker instance count must be zero or one."
  }
}

variable "deletion_protection" {
  description = "Protect Cloud Run resources from accidental deletion."
  type        = bool
  default     = false
}
