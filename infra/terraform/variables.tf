# Terraform variables for ionity-text (see main.tf). Provide via env:
#   TF_VAR_cloudflare_api_token=...  TF_VAR_cloudflare_account_id=...
variable "cloudflare_api_token" {
  type        = string
  sensitive   = true
  description = "Cloudflare API token scoped to ionity.co.za (Zone:DNS:Edit, Zone:Cache Rules:Edit, Zone:Firewall Services:Edit, Zone:Zone Settings:Edit)"
}
variable "cloudflare_account_id" {
  type        = string
  description = "Cloudflare account id (6c0280c272d9755d9e9d38845ecca0db for ai@ionity.today)"
}
variable "zone_id" {
  type        = string
  default     = "d1c9e85783d714e3e3d5ebac4a558042"
  description = "ionity.co.za zone"
}
variable "github_org" {
  type    = string
  default = "Ionity-Global"
}
