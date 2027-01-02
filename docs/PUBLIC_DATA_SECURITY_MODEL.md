# Public Data Security & Redaction Model

> **Scope:** Security controls balancing open public disaster situational awareness with strict RBAC protection for sensitive operations, PII, and logistics.

## 1. Security Boundaries Preserved

- **`AUTH_REQUIRED` Remains Enforced for Sensitive Paths:** Cookie-session authentication (`scrypt` + `SHA-256` hashed tokens), double-submit `X-CSRF-Token` validation, HTTP security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`), and `Cache-Control: no-store` on `/auth` and `/audit` remain enforced in `apps/api/app/main.py` and `apps/api/app/core/auth.py`.
- **Blocked Without Authentication (HTTP 401):**
  - `GET /api/v1/audit`
  - `GET /api/v1/auth/me`, `/api/v1/auth/users`, `/api/v1/auth/responders`
  - `GET /api/v1/operations/contacts`, `GET /api/v1/operations/imports`
  - All state-changing mutations (`POST`, `PATCH`) across incidents (except public citizen report), shelters, resources, assignments, road closures, disaster reviews, image staging/verification, and operational imports.

## 2. Public Serializer Redaction Rules

When `actor.role == "public_viewer"`:
- **Incidents:** `draft` and `is_test_data` rows excluded; `reporter_name`, `reporter_contact`, `assigned_officer_id`, `assigned_officer_name`, and `created_by` redacted.
- **Public Citizen Submissions (`POST /api/v1/incidents/public-report`):** Restricted via `PublicCitizenReportRequest` (max severity `high`, no `reporter_name`/`reporter_contact` leakage, always `status="reported"` & `verification_status="unverified"`), guarded by `public_report_rate_limiter` (6 requests / IP window).
- **Shelters:** Restricted to `verification_status="verified"`; `verified_by` and internal `accessibility_notes` nulled.
- **Resources:** `geometry` coordinates nulled in list responses, `assigned_responder_id` nulled, `current_location_text` masked, and `GET /api/v1/resources/geojson` returns empty `features` with `restricted_locations_redacted: true`.
- **Assignments:** `responder_id`, `responder_name`, `operational_notes`, `history[].reason` nulled; `assigned_by` masked.
- **Road Closures:** Restricted to `verification_status="verified"`; `reported_by` masked and `verified_by` / `evidence_references` redacted.

