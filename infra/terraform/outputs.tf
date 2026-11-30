output "load_balancer_ip" {
  value       = google_compute_global_address.ip.address
  description = "Point A records for <domain> and m.<domain> here"
}

output "artifact_registry" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.repo.repository_id}"
}

output "secrets_to_populate" {
  value       = [for s in google_secret_manager_secret.s : s.secret_id]
  description = "Add a version to each (gcloud secrets versions add ...). DATABASE_URL is your own PostgreSQL."
}

output "cloud_sql_connection" {
  value = var.create_database ? google_sql_database_instance.pg[0].connection_name : "not created (create_database = false)"
}
