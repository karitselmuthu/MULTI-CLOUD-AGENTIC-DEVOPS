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

variable "vpc_cidr" {
  type    = string
  default = "10.40.0.0/16"
}

variable "private_subnets" {
  type = map(string)
}

variable "owner" {
  type = string
}

variable "cost_center" {
  type = string
}
