variable "gcp_project_id" {
  description = "Approved GCP sandbox project ID."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.gcp_project_id))
    error_message = "gcp_project_id must be a valid 6-30 character GCP project ID."
  }
}

variable "gcp_region" {
  description = "Approved GCP region for this sandbox."
  type        = string
  validation {
    condition     = can(regex("^[a-z]+-[a-z]+[0-9]+$", var.gcp_region))
    error_message = "gcp_region must be a GCP region such as us-central1."
  }
}

variable "name" {
  description = "Unique prefix for the three sandbox resources."
  type        = string
}

variable "subnet_cidr" {
  description = "Private subnetwork IPv4 CIDR, approved by the project owner."
  type        = string
}

variable "owner" {
  description = "Owner label value."
  type        = string
}

variable "cost_center" {
  description = "Cost allocation label value."
  type        = string
}
