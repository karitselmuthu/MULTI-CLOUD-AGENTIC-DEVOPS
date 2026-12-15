variable "gcp_project_id" {
  type = string
}

variable "gcp_region" {
  type = string
}

variable "name" {
  type = string
}

variable "ingress_mode" {
  type    = string
  default = "internal"
}

variable "base_domain" {
  type    = string
  default = ""
}

variable "cloud_dns_zone_name" {
  type    = string
  default = ""
}

variable "owner" {
  type = string
}

variable "cost_center" {
  type = string
}
