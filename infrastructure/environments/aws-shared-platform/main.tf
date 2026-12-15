provider "aws" {
  region              = var.aws_region
  allowed_account_ids = [var.aws_account_id]
}

module "shared_platform" {
  source = "../../modules/aws-shared-platform"

  name            = var.name
  private_subnets = var.private_subnets
  tags = {
    owner       = var.owner
    cost_center = var.cost_center
    environment = "sandbox"
  }
}
