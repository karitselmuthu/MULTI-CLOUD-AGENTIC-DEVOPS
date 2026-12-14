terraform {
  required_version = ">= 1.15.0, < 2.0.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 6.37.0, < 7.0.0"
    }
  }

  # Supply bucket and prefix at terraform init.
  # https://developer.hashicorp.com/terraform/language/backend/gcs
  backend "gcs" {}
}
