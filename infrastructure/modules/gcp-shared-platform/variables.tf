variable "project_id" {
  type = string
}

variable "name" {
  description = "Unique lowercase prefix for the shared GCP platform cluster."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,20}$", var.name))
    error_message = "Use 3-21 lowercase letters, digits, or hyphens, starting with a letter."
  }
}

variable "region" {
  type = string
}

variable "subnet_cidr" {
  type    = string
  default = "10.70.0.0/20"
}

variable "pods_cidr" {
  type    = string
  default = "10.72.0.0/16"
}

variable "services_cidr" {
  type    = string
  default = "10.73.0.0/20"
}

variable "master_ipv4_cidr_block" {
  type    = string
  default = "172.16.1.0/28"
}

variable "labels" {
  description = "Required governance labels (owner, cost_center, environment)."
  type        = map(string)
}
