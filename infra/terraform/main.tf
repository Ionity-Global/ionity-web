# ============================================================================
# IONITY GLOBAL — text.ionity.co.za (SPLITZ v0.5) Terraform (FREE TIER ONLY)
# Policy 986 AED · License AED 900 · Building Tomorrow, Today · Proudly South African
#
# Free-tier mapping (Cloudflare + GitHub + Firebase):
#   Cloudflare: DNS, proxied CDN, cache rules, WAF managed rules (free), Bot Fight
#               Mode (free), Security Headers, Transform Rules, Cloudflare Pages/
#               Workers free plan (100k req/day), Zone Analytics (free).
#   GitHub:     GitHub Pages (free) for ionity-web + ionity-assets.
#   Firebase:   Spark (free) — Auth (OAuth2), Firestore (1 DB, 1 GiB), Hosting,
#               Cloud Messaging (FCM), Crashlytics, Analytics, Cloud Storage 5GB.
#   Google Cloud FREE: Cloud Run (2M req/mo), BigQuery (1 TiB queries/mo),
#               Artifact Registry, Secret Manager (limited), Cloud Logging.
#
# NOTE: This stack ADOPTS the existing zone. It does not create paid resources.
# Apply only with a token scoped to the ionity.co.za zone (DNS + rulesets).
# ============================================================================

terraform {
  required_version = ">= 1.6.0"
  required_providers {
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "~> 4.44"
    }
  }
}

variable "cloudflare_api_token" {
  type      = string
  sensitive = true
}
variable "cloudflare_account_id" {
  type = string
}
variable "zone_id" {
  type    = string
  default = "d1c9e85783d714e3e3d5ebac4a558042" # ionity.co.za
}

provider "cloudflare" {
  api_token = var.cloudflare_api_token
}

# ---- DNS: text.ionity.co.za -> GitHub Pages (proxied) -----------------------
resource "cloudflare_record" "text_cname" {
  zone_id = var.zone_id
  name    = "text"
  type    = "CNAME"
  value   = "ionity-global.github.io"
  ttl     = 1
  proxied = true
  comment = "IONITY OFFICIAL SPLITZ portal (IONITY-POLICY-986aed-POC)"
}

# ---- DNS TXT attestation for the SPLITZ standard (well-known) ---------------
resource "cloudflare_record" "splitz_txt" {
  zone_id = var.zone_id
  name    = "_ionity-text.text"
  type    = "TXT"
  value   = "v=ionity-text1; policy=986aed; spec=https://text.ionity.co.za/ionity.schema.json; mcp=https://text.ionity.co.za/api/mcp; wiki=https://text.ionity.co.za/wiki/"
  ttl     = 300
  comment = "IONITY Global SPLITZ v0.5 discovery"
}

# ---- Free security rules: WAF custom rules (rate-limit API, challenge bots) --
resource "cloudflare_ruleset" "zone_waf_custom" {
  zone_id = var.zone_id
  name    = "IONITY OFFICIAL - text.ionity API protection"
  kind    = "zone"
  phase   = "http_request_firewall_custom"

  rules {
    action      = "skip"
    description = "Allow static site and well-known"
    expression  = "(http.host eq \"text.ionity.co.za\" and starts_with(http.request.uri.path, \"/assets/\") or starts_with(http.request.uri.path, \"/wiki/\") or starts_with(http.request.uri.path, \"/unified-icon-pack/\") or starts_with(http.request.uri.path, \"/packs/\") or starts_with(http.request.uri.path, \"/.well-known/\"))"
  }
  rules {
    action      = "managed_challenge"
    description = "Challenge non-browser API bursts on /api/*"
    expression  = "(http.host eq \"text.ionity.co.za\" and starts_with(http.request.uri.path, \"/api/\") and not cf.client.bot and not http.user_agent contains \"curl\" and not http.user_agent contains \"python\")"
  }
}

# ---- Free cache rule: long-cache static assets and font ---------------------
resource "cloudflare_ruleset" "cache_rules" {
  zone_id = var.zone_id
  name    = "IONITY OFFICIAL - text.ionity cache"
  kind    = "zone"
  phase   = "http_request_cache_settings"

  rules {
    action      = "set_cache_settings"
    description = "Cache SPLITZ font/assets 1 day"
    expression  = "(http.host eq \"text.ionity.co.za\" and (ends_with(http.request.uri.path, \".ttf\") or ends_with(http.request.uri.path, \".svg\") or ends_with(http.request.uri.path, \".png\") or ends_with(http.request.uri.path, \".css\") or ends_with(http.request.uri.path, \".js\")))"
    action_parameters {
      cache = true
      edge_ttl {
        mode    = "override_origin"
        default = 86400
      }
      browser_ttl {
        mode    = "override_origin"
        default = 3600
      }
    }
  }
}

# ---- Free response headers (security + brand) -------------------------------
resource "cloudflare_ruleset" "transform_headers" {
  zone_id = var.zone_id
  name    = "IONITY OFFICIAL - headers"
  kind    = "zone"
  phase   = "http_response_headers_transform"

  rules {
    action      = "rewrite"
    description = "Security + brand headers for text.ionity.co.za"
    expression  = "(http.host eq \"text.ionity.co.za\")"
    action_parameters {
      headers {
        name      = "Strict-Transport-Security"
        value     = "max-age=31536000; includeSubDomains; preload"
        operation = "set"
      }
      headers {
        name      = "X-Content-Type-Options"
        value     = "nosniff"
        operation = "set"
      }
      headers {
        name      = "Referrer-Policy"
        value     = "strict-origin-when-cross-origin"
        operation = "set"
      }
      headers {
        name      = "Permissions-Policy"
        value     = "camera=(), microphone=(), geolocation=()"
        operation = "set"
      }
      headers {
        name      = "X-Ionity-Policy"
        value     = "986 AED"
        operation = "set"
      }
    }
  }
}

# ---- Outputs ----------------------------------------------------------------
output "live_url" { value = "https://text.ionity.co.za/" }
output "mcp_endpoint" { value = "https://text.ionity.co.za/api/mcp" }
