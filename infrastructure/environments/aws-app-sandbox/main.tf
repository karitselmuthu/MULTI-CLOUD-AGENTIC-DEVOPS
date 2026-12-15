provider "aws" {
  region              = var.aws_region
  allowed_account_ids = [var.aws_account_id]
}

module "app_stack" {
  source = "../../modules/aws-app-stack"

  name            = var.name
  vpc_cidr        = var.vpc_cidr
  private_subnets = var.private_subnets
  tags = {
    owner       = var.owner
    cost_center = var.cost_center
    environment = "sandbox"
  }
}
