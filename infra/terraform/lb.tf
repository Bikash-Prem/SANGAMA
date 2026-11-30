# Global HTTPS load balancer: Google-managed TLS certificate, HTTP/2, Cloud CDN for the web
# assets, Cloud Armor (rate limiting + OWASP preconfigured rules) in front of the API.

resource "google_compute_global_address" "ip" {
  name = "sangama-${var.env}"
}

resource "google_compute_managed_ssl_certificate" "cert" {
  name = "sangama-${var.env}"
  managed {
    domains = [var.domain, "m.${var.domain}"]
  }
}

resource "google_compute_region_network_endpoint_group" "neg" {
  for_each              = { api = google_cloud_run_v2_service.api.name, web = google_cloud_run_v2_service.web.name }
  name                  = "sangama-${var.env}-${each.key}"
  region                = var.region
  network_endpoint_type = "SERVERLESS"
  cloud_run {
    service = each.value
  }
}

resource "google_compute_security_policy" "armor" {
  name = "sangama-${var.env}"
  rule {
    action   = "deny(403)"
    priority = 1000
    match {
      expr { expression = "evaluatePreconfiguredWaf('sqli-v33-stable') || evaluatePreconfiguredWaf('xss-v33-stable')" }
    }
    description = "OWASP CRS: SQLi and XSS"
  }
  rule {
    action   = "throttle"
    priority = 2000
    match {
      versioned_expr = "SRC_IPS_V1"
      config { src_ip_ranges = ["*"] }
    }
    rate_limit_options {
      conform_action = "allow"
      exceed_action  = "deny(429)"
      enforce_on_key = "IP"
      rate_limit_threshold {
        count        = 600
        interval_sec = 60
      }
    }
    description = "edge rate limit per IP (the app also limits per user)"
  }
  rule {
    action   = "allow"
    priority = 2147483647
    match {
      versioned_expr = "SRC_IPS_V1"
      config { src_ip_ranges = ["*"] }
    }
    description = "default allow"
  }
}

resource "google_compute_backend_service" "api" {
  name                  = "sangama-${var.env}-api"
  protocol              = "HTTPS"
  load_balancing_scheme = "EXTERNAL_MANAGED"
  security_policy       = google_compute_security_policy.armor.id
  timeout_sec           = 3600
  backend {
    group = google_compute_region_network_endpoint_group.neg["api"].id
  }
  log_config { enable = true }
}

resource "google_compute_backend_service" "web" {
  name                  = "sangama-${var.env}-web"
  protocol              = "HTTPS"
  load_balancing_scheme = "EXTERNAL_MANAGED"
  enable_cdn            = true
  compression_mode      = "AUTOMATIC" # brotli/gzip at the edge
  cdn_policy {
    cache_mode = "USE_ORIGIN_HEADERS" # hashed assets are immutable; index.html is no-cache
    cache_key_policy {
      include_host         = true
      include_protocol     = true
      include_query_string = false
    }
  }
  backend {
    group = google_compute_region_network_endpoint_group.neg["web"].id
  }
}

resource "google_compute_url_map" "map" {
  name            = "sangama-${var.env}"
  default_service = google_compute_backend_service.web.id
  host_rule {
    hosts        = [var.domain, "m.${var.domain}"]
    path_matcher = "main"
  }
  path_matcher {
    name            = "main"
    default_service = google_compute_backend_service.web.id
    path_rule {
      paths   = ["/v1/*", "/p/*", "/healthz", "/readyz"]
      service = google_compute_backend_service.api.id
    }
  }
}

resource "google_compute_target_https_proxy" "https" {
  name             = "sangama-${var.env}"
  url_map          = google_compute_url_map.map.id
  ssl_certificates = [google_compute_managed_ssl_certificate.cert.id]
  ssl_policy       = google_compute_ssl_policy.modern.id
}

resource "google_compute_ssl_policy" "modern" {
  name            = "sangama-${var.env}"
  profile         = "MODERN"
  min_tls_version = "TLS_1_2"
}

resource "google_compute_global_forwarding_rule" "https" {
  name                  = "sangama-${var.env}-https"
  target                = google_compute_target_https_proxy.https.id
  ip_address            = google_compute_global_address.ip.id
  port_range            = "443"
  load_balancing_scheme = "EXTERNAL_MANAGED"
}

# HTTP -> HTTPS redirect
resource "google_compute_url_map" "redirect" {
  name = "sangama-${var.env}-redirect"
  default_url_redirect {
    https_redirect = true
    strip_query    = false
  }
}

resource "google_compute_target_http_proxy" "http" {
  name    = "sangama-${var.env}-http"
  url_map = google_compute_url_map.redirect.id
}

resource "google_compute_global_forwarding_rule" "http" {
  name                  = "sangama-${var.env}-http"
  target                = google_compute_target_http_proxy.http.id
  ip_address            = google_compute_global_address.ip.id
  port_range            = "80"
  load_balancing_scheme = "EXTERNAL_MANAGED"
}
