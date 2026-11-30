# SANGAMA on Google Cloud: Cloud Run (API, worker, web), Memorystore, Secret Manager,
# Artifact Registry, GCS, Serverless VPC access, HTTPS load balancer with Cloud Armor.
#
# The database is the operator's: by default (create_database = false) Terraform creates
# NO database and the API reads DATABASE_URL from the Secret Manager secret you populate.
# Set create_database = true only if you want Terraform to provision Cloud SQL for you.

terraform {
  required_version = ">= 1.6"
  required_providers {
    google = { source = "hashicorp/google", version = "~> 6.10" }
  }
  # backend "gcs" { bucket = "YOUR-TF-STATE-BUCKET", prefix = "sangama" }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

locals {
  labels = { app = "sangama", env = var.env }
  secrets = ["DATABASE_URL", "SANGAMA_SIGNING_KEY", "SANGAMA_FIELD_KEY", "SANGAMA_PII_PEPPER", "SANGAMA_JWT_SECRET",
  "SANGAMA_WEBHOOK_SECRET_TELEPHONY", "SANGAMA_WEBHOOK_SECRET_WHATSAPP", "SANGAMA_WEBHOOK_SECRET_PAYMENTS"]
}

resource "google_project_service" "apis" {
  for_each = toset(["run.googleapis.com", "secretmanager.googleapis.com", "artifactregistry.googleapis.com",
    "redis.googleapis.com", "vpcaccess.googleapis.com", "compute.googleapis.com",
  "sqladmin.googleapis.com", "cloudtrace.googleapis.com", "monitoring.googleapis.com"])
  service            = each.value
  disable_on_destroy = false
}

# ------------------------------------------------------------------ identity
resource "google_service_account" "api" {
  account_id   = "sangama-api-${var.env}"
  display_name = "SANGAMA API and worker (${var.env})"
}

resource "google_project_iam_member" "api_roles" {
  for_each = toset(["roles/cloudtrace.agent", "roles/monitoring.metricWriter", "roles/logging.logWriter",
  "roles/cloudsql.client"])
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.api.email}"
}

# ------------------------------------------------------------------ secrets (values are added out of band)
resource "google_secret_manager_secret" "s" {
  for_each  = toset(local.secrets)
  secret_id = "sangama-${var.env}-${lower(replace(each.value, "_", "-"))}"
  labels    = local.labels
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_iam_member" "api_access" {
  for_each  = google_secret_manager_secret.s
  secret_id = each.value.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.api.email}"
}

# ------------------------------------------------------------------ registry, storage
resource "google_artifact_registry_repository" "repo" {
  repository_id = "sangama"
  location      = var.region
  format        = "DOCKER"
  labels        = local.labels
}

# nosemgrep: gcp-cloud-storage-logging - this IS the access-log bucket; it cannot log into itself
resource "google_storage_bucket" "access_logs" {
  name                        = "${var.project_id}-sangama-${var.env}-access-logs"
  location                    = var.media_location
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  labels                      = local.labels
  lifecycle_rule {
    condition { age = 365 }
    action { type = "Delete" }
  }
}

resource "google_storage_bucket" "media" {
  name                        = "${var.project_id}-sangama-${var.env}-media"
  location                    = var.media_location # dual-region, e.g. ASIA1 (Mumbai + Delhi)
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  labels                      = local.labels
  versioning { enabled = true }
  logging { log_bucket = google_storage_bucket.access_logs.name }
  lifecycle_rule {
    condition { days_since_noncurrent_time = 30 }
    action { type = "Delete" }
  }
}

resource "google_storage_bucket_iam_member" "media_rw" {
  bucket = google_storage_bucket.media.name
  role   = "roles/storage.objectUser"
  member = "serviceAccount:${google_service_account.api.email}"
}

# ------------------------------------------------------------------ network, Redis
resource "google_compute_network" "vpc" {
  name                    = "sangama-${var.env}"
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "main" {
  name          = "sangama-${var.env}-main"
  network       = google_compute_network.vpc.id
  ip_cidr_range = "10.10.0.0/24"
  region        = var.region
}

resource "google_vpc_access_connector" "run" {
  name          = "sangama-${var.env}"
  region        = var.region
  network       = google_compute_network.vpc.name
  ip_cidr_range = "10.8.0.0/28"
  min_instances = 2
  max_instances = 3
}

resource "google_redis_instance" "cache" {
  name               = "sangama-${var.env}"
  tier               = var.env == "prod" ? "STANDARD_HA" : "BASIC"
  memory_size_gb     = 1
  region             = var.region
  authorized_network = google_compute_network.vpc.id
  redis_version      = "REDIS_7_2"
  persistence_config {
    persistence_mode    = "RDB"
    rdb_snapshot_period = "ONE_HOUR"
  }
  labels = local.labels
}

# ------------------------------------------------------------------ optional Cloud SQL (off by default)
resource "google_sql_database_instance" "pg" {
  count            = var.create_database ? 1 : 0
  name             = "sangama-${var.env}"
  database_version = "POSTGRES_16"
  region           = var.region
  settings {
    tier              = var.db_tier
    availability_type = var.env == "prod" ? "REGIONAL" : "ZONAL"
    backup_configuration {
      enabled                        = true
      point_in_time_recovery_enabled = true
      transaction_log_retention_days = 7
      backup_retention_settings { retained_backups = 30 }
    }
    ip_configuration {
      ipv4_enabled    = false
      private_network = google_compute_network.vpc.id
      # TLS is enforced and the instance has no public IP; client certificates are not used because the
      # app connects over the private VPC.
      ssl_mode = "ENCRYPTED_ONLY" # nosemgrep: gcp-sql-database-ssl-insecure-value-postgres-mysql
    }
    database_flags {
      name  = "log_min_duration_statement"
      value = "500"
    }
    insights_config { query_insights_enabled = true }
  }
  deletion_protection = true
}
