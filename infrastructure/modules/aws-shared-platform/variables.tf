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

variable "public_subnets" {
  description = "Optional map of Availability Zone to public subnet CIDR for internet-facing shared ALBs."
  type        = map(string)
  default     = {}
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

variable "alb_scheme" {
  description = "Shared ALB scheme: internal (private VPC/VPN) or internet-facing (public HTTPS)."
  type        = string
  default     = "internal"
  validation {
    condition     = contains(["internal", "internet-facing"], var.alb_scheme)
    error_message = "alb_scheme must be internal or internet-facing."
  }
}

variable "base_domain" {
  description = "Base wildcard domain for dedicated app subdomains (e.g. apps.example.com)."
  type        = string
  default     = ""
}

variable "acm_certificate_arn" {
  description = "Existing wildcard ACM certificate ARN for *.base_domain (optional)."
  type        = string
  default     = ""
}

variable "route53_zone_id" {
  description = "Optional Route 53 hosted zone ID to automatically issue and DNS-validate a wildcard ACM cert."
  type        = string
  default     = ""
}

variable "tags" {
  description = "Required governance tags (owner, cost_center, environment)."
  type        = map(string)
}
