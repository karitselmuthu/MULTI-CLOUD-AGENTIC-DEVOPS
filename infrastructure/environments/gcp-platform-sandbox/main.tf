provider "google" {
  project = var.gcp_project_id
  region  = var.gcp_region
  default_labels = {
    owner       = var.owner
    cost_center = var.cost_center
    environment = "sandbox"
  }
}

data "google_compute_subnetwork" "platform" {
  name   = var.subnetwork_id
  region = var.gcp_region
}

locals {
  runtime_secret_ids = toset([
    var.database_url_secret_id,
    var.temporal_api_key_secret_id,
    var.signing_key_secret_id,
    var.dashboard_token_secret_id,
  ])
  common_env = {
    AWS_SANDBOX_MODE            = "0"
    GCP_SANDBOX_MODE            = "1"
    LOCAL_MOCK_APPROVAL_ENABLED = "0"
    LOCAL_DASHBOARD_REQUESTER   = var.dashboard_requester
    TEMPORAL_ADDRESS            = var.temporal_address
    TEMPORAL_NAMESPACE          = var.temporal_namespace
    OPA_BIN                     = "/usr/local/bin/opa"
    FORWARDED_ALLOW_IPS         = "*"
  }
  common_secret_env = {
    DATABASE_URL          = var.database_url_secret_id
    TEMPORAL_API_KEY      = var.temporal_api_key_secret_id
    AGENT_SIGNING_KEY     = var.signing_key_secret_id
    LOCAL_DASHBOARD_TOKEN = var.dashboard_token_secret_id
  }
}

resource "google_service_account" "api" {
  account_id   = "${var.name}-api"
  display_name = "${var.name} Cloud Run API service account"
}

resource "google_service_account" "worker" {
  account_id   = "${var.name}-worker"
  display_name = "${var.name} Cloud Run worker pool service account"
}

resource "google_service_account" "migration" {
  account_id   = "${var.name}-migrate"
  display_name = "${var.name} Cloud Run migration job service account"
}

resource "google_artifact_registry_repository_iam_member" "api_reader" {
  project    = var.gcp_project_id
  location   = var.artifact_registry_location
  repository = var.artifact_registry_repository_id
  role       = "roles/artifactregistry.reader"
  member     = "serviceAccount:${google_service_account.api.email}"
}

resource "google_artifact_registry_repository_iam_member" "worker_reader" {
  project    = var.gcp_project_id
  location   = var.artifact_registry_location
  repository = var.artifact_registry_repository_id
  role       = "roles/artifactregistry.reader"
  member     = "serviceAccount:${google_service_account.worker.email}"
}

resource "google_artifact_registry_repository_iam_member" "migration_reader" {
  project    = var.gcp_project_id
  location   = var.artifact_registry_location
  repository = var.artifact_registry_repository_id
  role       = "roles/artifactregistry.reader"
  member     = "serviceAccount:${google_service_account.migration.email}"
}

resource "google_secret_manager_secret_iam_member" "api_secrets" {
  for_each  = local.runtime_secret_ids
  project   = var.gcp_project_id
  secret_id = each.value
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.api.email}"
}

resource "google_secret_manager_secret_iam_member" "worker_secrets" {
  for_each  = local.runtime_secret_ids
  project   = var.gcp_project_id
  secret_id = each.value
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.worker.email}"
}

resource "google_secret_manager_secret_iam_member" "migration_db" {
  project   = var.gcp_project_id
  secret_id = var.database_url_secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.migration.email}"
}

resource "google_cloud_run_v2_job" "migration" {
  name                = "${var.name}-migration"
  location            = var.gcp_region
  deletion_protection = var.deletion_protection

  template {
    template {
      service_account = google_service_account.migration.email
      max_retries     = 0

      vpc_access {
        network_interfaces {
          network    = var.network_id
          subnetwork = var.subnetwork_id
        }
        egress = var.vpc_egress
      }

      containers {
        image   = var.image_uri
        command = ["python", "-m", "apps.api.init_db"]

        resources {
          limits = {
            cpu    = "1"
            memory = "512Mi"
          }
        }

        env {
          name = "DATABASE_URL"
          value_source {
            secret_key_ref {
              secret  = var.database_url_secret_id
              version = "latest"
            }
          }
        }
      }
    }
  }

  depends_on = [
    google_secret_manager_secret_iam_member.migration_db,
    google_artifact_registry_repository_iam_member.migration_reader,
  ]

  lifecycle {
    precondition {
      condition     = data.google_compute_subnetwork.platform.private_ip_google_access
      error_message = "Subnetwork must enable Private Google Access."
    }
  }
}

resource "google_cloud_run_v2_service" "api" {
  name                = "${var.name}-api"
  location            = var.gcp_region
  ingress             = var.ingress
  deletion_protection = var.deletion_protection

  template {
    service_account = google_service_account.api.email

    scaling {
      min_instance_count = var.api_min_instances
      max_instance_count = var.api_max_instances
    }

    vpc_access {
      network_interfaces {
        network    = var.network_id
        subnetwork = var.subnetwork_id
      }
      egress = var.vpc_egress
    }

    containers {
      image = var.image_uri

      ports {
        container_port = 8000
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "1024Mi"
        }
      }

      startup_probe {
        initial_delay_seconds = 2
        timeout_seconds       = 3
        period_seconds        = 10
        failure_threshold     = 3
        http_get {
          path = "/health"
          port = 8000
        }
      }

      dynamic "env" {
        for_each = local.common_env
        content {
          name  = env.key
          value = env.value
        }
      }

      dynamic "env" {
        for_each = local.common_secret_env
        content {
          name = env.key
          value_source {
            secret_key_ref {
              secret  = env.value
              version = "latest"
            }
          }
        }
      }
    }
  }

  depends_on = [
    google_secret_manager_secret_iam_member.api_secrets,
    google_artifact_registry_repository_iam_member.api_reader,
  ]

  lifecycle {
    precondition {
      condition     = var.api_max_instances >= var.api_min_instances
      error_message = "api_max_instances must be greater than or equal to api_min_instances."
    }
    precondition {
      condition     = data.google_compute_subnetwork.platform.private_ip_google_access
      error_message = "Subnetwork must enable Private Google Access."
    }
  }
}

resource "google_cloud_run_v2_worker_pool" "worker" {
  name                = "${var.name}-worker"
  location            = var.gcp_region
  deletion_protection = var.deletion_protection

  scaling {
    scaling_mode          = "MANUAL"
    manual_instance_count = var.worker_instance_count
  }

  template {
    service_account = google_service_account.worker.email

    vpc_access {
      network_interfaces {
        network    = var.network_id
        subnetwork = var.subnetwork_id
      }
      egress = var.vpc_egress
    }

    containers {
      image   = var.image_uri
      command = ["python", "-m", "orchestration.temporal.workers.mock_worker"]

      resources {
        limits = {
          cpu    = "1"
          memory = "1024Mi"
        }
      }

      dynamic "env" {
        for_each = local.common_env
        content {
          name  = env.key
          value = env.value
        }
      }

      dynamic "env" {
        for_each = local.common_secret_env
        content {
          name = env.key
          value_source {
            secret_key_ref {
              secret  = env.value
              version = "latest"
            }
          }
        }
      }
    }
  }

  depends_on = [
    google_secret_manager_secret_iam_member.worker_secrets,
    google_artifact_registry_repository_iam_member.worker_reader,
  ]
}
