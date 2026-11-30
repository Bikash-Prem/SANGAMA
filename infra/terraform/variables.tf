variable "project_id" {
  type        = string
  description = "GCP project id"
}

variable "region" {
  type    = string
  default = "asia-south1" # Mumbai: data stays in India (DPDP)
}

variable "env" {
  type    = string
  default = "staging"
  validation {
    condition     = contains(["staging", "prod"], var.env)
    error_message = "env must be staging or prod"
  }
}

variable "domain" {
  type        = string
  description = "portal domain; the maker app is served on m.<domain>"
}

variable "media_location" {
  type    = string
  default = "ASIA1"
}

variable "api_image" {
  type = string
}

variable "web_image" {
  type = string
}

variable "canary_percent" {
  type    = number
  default = 0
  validation {
    condition     = var.canary_percent >= 0 && var.canary_percent <= 50
    error_message = "canary_percent must be 0-50"
  }
}

variable "canary_revision" {
  type    = string
  default = ""
}

variable "create_database" {
  type        = bool
  default     = false
  description = "false (default): use the operator's own PostgreSQL via the DATABASE_URL secret; true: provision Cloud SQL"
}

variable "db_tier" {
  type    = string
  default = "db-custom-2-7680"
}
