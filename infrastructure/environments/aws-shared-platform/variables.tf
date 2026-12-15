variable "aws_account_id" {
  type = string
  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws_account_id))
    error_message = "Use the approved 12-digit AWS account ID."
  }
}

variable "aws_region" {
  type = string
}

variable "name" {
  type = string
}

variable "private_subnets" {
  type = map(string)
}

variable "public_subnets" {
  type    = map(string)
  default = {}
}

variable "alb_scheme" {
  type    = string
  default = "internal"
}

variable "base_domain" {
  type    = string
  default = ""
}

variable "acm_certificate_arn" {
  type    = string
  default = ""
}

variable "route53_zone_id" {
  type    = string
  default = ""
}

variable "owner" {
  type = string
}

variable "cost_center" {
  type = string
}
