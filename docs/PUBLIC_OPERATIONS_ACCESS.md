# Public Operations Read-Only Access Policy & Implementation

> **Status:** Implemented and verified (`pytest`, `Vitest`, `Playwright`)  
> **Primary modules:** `apps/api/app/core/auth.py`, `apps/api/app/api/v1/{operations,incidents,shelters,resources,assignments,road_closures}.py`, `apps/web/src/features/operations/*`

## 1. Access Model Overview

Unauthenticated visitors to SentinelAI India no longer encounter an authentication wall on public situational intelligence pages (`/operations`, `/incidents`, `/shelters`, `/resources`, `/assignments`, `/road-closures`).

Instead, FastAPI separates **optional public read dependencies** (`get_optional_actor_context`) from **strict officer RBAC dependencies** (`require_permission(...)` / `get_actor_context`):

| Capability | Public Visitor (`public_viewer`) | Authenticated Officer / Admin |
|---|---|---|
| Operations Overview (`GET /api/v1/operations/overview`) | Allowed (`access_mode: "public_readonly"`, audit & contact counts omitted) | Allowed (`access_mode: "officer"`) |
| Published Incidents (`GET /api/v1/incidents`, `/{id}`, `/geojson`) | Allowed (drafts hidden, reporter PII & assigned officer PII redacted) | Allowed (role-scoped PII) |
| Public Citizen Report (`POST /api/v1/incidents/public-report`) | Allowed (rate-limited, forces `status="reported"`, `verification_status="unverified"`, `source="citizen_public_portal"`) | Allowed |
| Verified Shelters (`GET /api/v1/shelters`, `/{id}`, `/geojson`) | Allowed (restricted to `verification_status="verified"`; `verified_by` & private accessibility notes redacted) | Allowed (includes unverified drafts) |
| Resource Availability (`GET /api/v1/resources`, `/{id}`, `/geojson`) | Allowed (location strings generalized, GeoJSON stockpile coordinates redacted) | Allowed (full coordinates & staging notes) |
| Assignment Progress (`GET /api/v1/assignments`) | Allowed (`responder_id`, `responder_name`, `operational_notes` redacted) | Allowed |
| Verified Road Closures (`GET /api/v1/road-closures`, `/geojson`) | Allowed (`verification_status="verified"` only; attribution redacted) | Allowed |
| Audit Ledger (`GET /api/v1/audit`), Contacts (`GET /api/v1/operations/contacts`), Imports (`GET /api/v1/operations/imports`) | **Blocked (HTTP 401)** | **Allowed per RBAC** |
| All Mutations (Verify, Reject, Dispatch, Shelter Occupancy, Approvals) | **Blocked (HTTP 401 / 403)** | **Allowed per RBAC + CSRF** |

## 2. Frontend Experience

- `OperatorAuthPanel` (`apps/web/src/features/operations/ops-ui.tsx`) renders a compact **Public Information Mode** header with a collapsible **Officer Sign In** trigger (`#ops-login-username` / `#ops-login-password`).
- Every subpage (`/incidents`, `/shelters`, `/resources`, `/assignments`, `/road-closures`) displays `AccessModeBanner` indicating `Public Read-Only View` vs `Officer Session Active`.
- Public visitors can submit citizen alerts via **+ Submit Citizen Report** on `/incidents`, routed exclusively to `POST /api/v1/incidents/public-report` and queued as `unverified`.

