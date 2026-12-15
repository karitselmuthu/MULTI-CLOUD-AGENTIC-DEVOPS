variable "name" {
  description = "Unique lowercase prefix for the shared AWS platform cluster."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,20}$", var.name))
    error_message = "Use 3-21 lowercase letters, digits, or hyphens, starting with a letter."
  }
}

variable "vpc_cidr" {
  type    = string
  default = "10.60.0.0/16"
}

variable "private_subnets" {
  description = "Map of Availability Zone to private subnet CIDR (>=2 AZs)."
  type        = map(string)
  validation {
    condition     = length(var.private_subnets) >= 2
    error_message = "Provide at least two private subnets across distinct Availability Zones."
  }
}

variable "kubernetes_version" {
  type    = string
  default = "1.32"
}

variable "node_instance_types" {
  type    = list(string)
  default = ["t3.medium"]
}

variable "node_max_size" {
  type    = number
  default = 6
}

variable "shared_alb_group_name" {
  type    = string
  default = "shared-platform-alb"
}

variable "tags" {
  description = "Required governance tags (owner, cost_center, environment)."
  type        = map(string)
}
