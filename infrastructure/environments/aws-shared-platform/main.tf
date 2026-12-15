provider "aws" {
  region              = var.aws_region
  allowed_account_ids = [var.aws_account_id]
}

module "shared_platform" {
  source = "../../modules/aws-shared-platform"

  name                = var.name
  private_subnets     = var.private_subnets
  public_subnets      = var.public_subnets
  alb_scheme          = var.alb_scheme
  base_domain         = var.base_domain
  acm_certificate_arn = var.acm_certificate_arn
  route53_zone_id     = var.route53_zone_id
  tags = {
    owner       = var.owner
    cost_center = var.cost_center
    environment = "sandbox"
  }
}
