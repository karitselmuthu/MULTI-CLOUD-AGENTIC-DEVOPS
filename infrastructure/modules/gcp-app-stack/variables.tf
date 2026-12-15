variable "project_id" {
  type = string
}

variable "name" {
  description = "Unique lowercase prefix for GCP app stack resources."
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
  default = "10.50.0.0/20"
}

variable "pods_cidr" {
  type    = string
  default = "10.52.0.0/16"
}

variable "services_cidr" {
  type    = string
  default = "10.53.0.0/20"
}

variable "master_ipv4_cidr_block" {
  type    = string
  default = "172.16.0.0/28"
}

variable "db_tier" {
  type    = string
  default = "db-custom-2-4096"
}

variable "db_name" {
  type    = string
  default = "appdb"
}

variable "deletion_protection" {
  type    = bool
  default = true
}

variable "labels" {
  description = "Required governance labels (owner, cost_center, environment)."
  type        = map(string)
}
