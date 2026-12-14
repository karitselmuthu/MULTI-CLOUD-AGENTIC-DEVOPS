output "api_service_uri" {
  value = google_cloud_run_v2_service.api.uri
}

output "api_service_name" {
  value = google_cloud_run_v2_service.api.name
}

output "worker_pool_name" {
  value = google_cloud_run_v2_worker_pool.worker.name
}

output "migration_job_name" {
  value = google_cloud_run_v2_job.migration.name
}

output "api_service_account_email" {
  value = google_service_account.api.email
}

output "worker_service_account_email" {
  value = google_service_account.worker.email
}
