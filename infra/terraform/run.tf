# Cloud Run services. Canary: deploy a new revision with tag "canary", then shift
# var.canary_percent of traffic to it; promote by setting api_image to the canary image.

locals {
  api_env = {
    SANGAMA_ENV          = var.env
    SANGAMA_PUBLIC_URL   = "https://${var.domain}"
    SANGAMA_CORS_ORIGINS = "https://${var.domain},https://m.${var.domain}"
    SANGAMA_STORAGE      = "gcs"
    GCS_BUCKET           = google_storage_bucket.media.name
    REDIS_URL            = "redis://${google_redis_instance.cache.host}:${google_redis_instance.cache.port}/0"
  }
}

resource "google_cloud_run_v2_service" "api" {
  name     = "sangama-api"
  location = var.region
  ingress  = "INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER" # only via the HTTPS LB + Cloud Armor
  labels   = local.labels

  template {
    service_account                  = google_service_account.api.email
    max_instance_request_concurrency = 40
    timeout                          = "3600s" # SSE streams
    scaling {
      min_instance_count = var.env == "prod" ? 1 : 0
      max_instance_count = 20
    }
    vpc_access {
      connector = google_vpc_access_connector.run.id
      egress    = "PRIVATE_RANGES_ONLY"
    }
    containers {
      image = var.api_image
      ports { container_port = 8000 }
      resources {
        limits            = { cpu = "1", memory = "1Gi" }
        startup_cpu_boost = true
      }
      dynamic "env" {
        for_each = local.api_env
        content {
          name  = env.key
          value = env.value
        }
      }
      dynamic "env" {
        for_each = toset(local.secrets)
        content {
          name = env.value
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.s[env.value].secret_id
              version = "latest"
            }
          }
        }
      }
      startup_probe {
        http_get { path = "/healthz" }
        period_seconds    = 2
        failure_threshold = 30
      }
      liveness_probe {
        http_get { path = "/healthz" }
        period_seconds = 15
      }
    }
  }

  traffic {
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
    percent = 100 - var.canary_percent
  }
  dynamic "traffic" {
    for_each = var.canary_percent > 0 ? [1] : []
    content {
      type     = "TRAFFIC_TARGET_ALLOCATION_TYPE_REVISION"
      revision = var.canary_revision
      percent  = var.canary_percent
      tag      = "canary"
    }
  }
  depends_on = [google_project_service.apis]
}

# The worker needs CPU outside requests (Arq cron + queue): always-allocated CPU, one instance.
resource "google_cloud_run_v2_service" "worker" {
  name     = "sangama-worker"
  location = var.region
  ingress  = "INGRESS_TRAFFIC_INTERNAL_ONLY"
  labels   = local.labels
  template {
    service_account = google_service_account.api.email
    scaling {
      min_instance_count = 1
      max_instance_count = 2
    }
    vpc_access {
      connector = google_vpc_access_connector.run.id
      egress    = "PRIVATE_RANGES_ONLY"
    }
    containers {
      image   = var.api_image
      command = ["sh", "-c", "python -m http.server 8080 --bind 0.0.0.0 & exec arq workers.arq_worker.WorkerSettings"]
      ports { container_port = 8080 }
      resources {
        limits   = { cpu = "1", memory = "1Gi" }
        cpu_idle = false
      }
      dynamic "env" {
        for_each = local.api_env
        content {
          name  = env.key
          value = env.value
        }
      }
      dynamic "env" {
        for_each = toset(local.secrets)
        content {
          name = env.value
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.s[env.value].secret_id
              version = "latest"
            }
          }
        }
      }
    }
  }
  depends_on = [google_project_service.apis]
}

resource "google_cloud_run_v2_service" "web" {
  name     = "sangama-web"
  location = var.region
  ingress  = "INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER"
  labels   = local.labels
  template {
    scaling {
      min_instance_count = 0
      max_instance_count = 5
    }
    containers {
      image = var.web_image
      ports { container_port = 8080 }
      resources { limits = { cpu = "1", memory = "256Mi" } }
    }
  }
}

resource "google_cloud_run_v2_service_iam_member" "public" {
  for_each = { api = google_cloud_run_v2_service.api.name, web = google_cloud_run_v2_service.web.name }
  name     = each.value
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers" # reachable only through the LB (ingress setting above); auth is in the app
}
