variable "name" {
  description = "Unique lowercase sandbox resource prefix."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,30}$", var.name))
    error_message = "Use 3-31 lowercase letters, digits, or hyphens, starting with a letter."
  }
}

variable "region" {
  description = "GCP region chosen by the sandbox owner."
  type        = string
  validation {
    condition     = can(regex("^[a-z]+-[a-z]+[0-9]+$", var.region))
    error_message = "Use a valid GCP region such as us-central1."
  }
}

variable "subnet_cidr" {
  description = "Private IPv4 CIDR for the sandbox subnetwork."
  type        = string
  validation {
    condition     = can(cidrhost(var.subnet_cidr, 0))
    error_message = "Provide a valid IPv4 CIDR."
  }
}

variable "labels" {
  description = "Required ownership and cost allocation labels."
  type        = map(string)
  validation {
    condition     = alltrue([for key in ["owner", "cost_center", "environment"] : length(trimspace(lookup(var.labels, key, ""))) > 0]) && lookup(var.labels, "environment", "") == "sandbox"
    error_message = "owner, cost_center, and environment=sandbox labels are required."
  }
}
