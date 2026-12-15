variable "name" {
  description = "Unique lowercase prefix for AWS app stack resources."
  type        = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,20}$", var.name))
    error_message = "Use 3-21 lowercase letters, digits, or hyphens, starting with a letter."
  }
}

variable "vpc_cidr" {
  description = "CIDR block for the dedicated private application VPC."
  type        = string
  default     = "10.40.0.0/16"
}

variable "private_subnets" {
  description = "Map of availability zone suffix to private subnet CIDR (minimum 2 AZs for EKS and RDS)."
  type        = map(string)
  validation {
    condition     = length(var.private_subnets) >= 2
    error_message = "Provide at least two private subnets across distinct Availability Zones."
  }
}

variable "kubernetes_version" {
  description = "Amazon EKS Kubernetes version."
  type        = string
  default     = "1.32"
}

variable "node_instance_types" {
  description = "EC2 instance types for the managed EKS node group."
  type        = list(string)
  default     = ["t3.medium"]
}

variable "node_desired_size" {
  type    = number
  default = 2
}

variable "node_min_size" {
  type    = number
  default = 1
}

variable "node_max_size" {
  type    = number
  default = 4
}

variable "postgres_version" {
  type    = string
  default = "16.6"
}

variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "db_allocated_storage" {
  type    = number
  default = 20
}

variable "db_name" {
  type    = string
  default = "appdb"
}

variable "db_username" {
  type    = string
  default = "appadmin"
}

variable "deletion_protection" {
  type    = bool
  default = true
}

variable "tags" {
  description = "Required governance tags (owner, cost_center, environment)."
  type        = map(string)
}
