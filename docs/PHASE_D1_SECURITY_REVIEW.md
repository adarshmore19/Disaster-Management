# SentinelAI Phase D.1 Security Review

**Review Scope:** Authentication, Session Management, Password Security, CSRF, Rate Limiting, RBAC Matrix, Input/XSS/SQLi Validation, Concurrency Locking, and Audit Integrity (`apps/api` & `apps/web`).

---

## 1. Authentication, Session & Password Posture

| Control | Implementation & Verified Behavior | Status & Residual Risk |
| --- | --- | --- |
| **Password Hashing** | `hashlib.scrypt` (`N=16384, r=8, p=1`, random 16-byte salt per user) verified with `hmac.compare_digest` (`app/core/auth.py`). | **Strong.** Resistant to rainbow/timing attacks. |
| **Password Rotation** | Added self-service `POST /api/v1/auth/change-password` (revokes all *other* active user sessions) and admin `POST /api/v1/auth/users/{id}/reset-password` (revokes *all* active user sessions). | **Implemented & Tested.** |
| **Bootstrap Credentials** | `scripts/bootstrap_ops_users.py` skips existing users (never overwrites credentials) and rejects default dev password outside `development`/`test`. | **Protected** against accidental staging/prod default passwords. |
| **Session Cookies & CSRF** | Opaque `32`-byte tokens stored only as SHA-256 hex digests in `user_sessions`; `sentinelai_session` is `HttpOnly`, `SameSite=Lax`, `Secure` when `ENVIRONMENT=production`; mutations require matching `X-CSRF-Token` verified via `hmac.compare_digest`. | **Strong.** HTTPS mandatory in production (`Secure=True`). |
| **Session Fixation & Revocation** | `POST /api/v1/auth/login` revokes any prior `sentinelai_session` cookie supplied in the request before issuing a new session ID/token; `/auth/logout` and user deactivation revoke DB rows immediately. | **Verified.** |
| **Login Rate Limiting** | Thread-safe sliding window `LoginRateLimiter` enforces `8` failures / `60s` per `(ip, username)` AND `24` failures / `60s` per source `ip`, logging HTTP `429` + `auth.rate_limited` audit event. | **Single-process limit (`shortcut`)**: requires Redis if scaling to multiple worker processes. |

---

## 2. Six-Role RBAC Permission Matrix

Enforced strictly server-side via `require_permission(...)` in FastAPI dependencies (never via frontend checks alone):

| Permission / Endpoint Scope | `admin` | `ddma_officer` | `control_room_operator` | `field_responder` | `ngo_coordinator` | `readonly_reviewer` |
| --- | :---: | :---: | :---: | :---: | :---: | :---: |
| `operations:view` (`GET /operations/overview`) | ✓ | ✓ | ✓ | ✓ (`recent_audit=[]`) | ✓ (`recent_audit=[]`) | ✓ |
| `incidents:view` / `incidents:create` / `notes` | ✓ | ✓ | ✓ | ✓ | ✓ | View only (`403` create) |
| `incidents:view_pii` (reporter name & contact) | ✓ | ✓ | ✓ | ✓ | Redacted (`None`) | Redacted (`None`) |
| `incidents:verify` / `manage` (`verify`, `reject`, `assign`, `transition`, `approve import`) | ✓ | ✓ | ✓ | `403` | `403` | `403` |
| `shelters:create` / `shelters:verify` | ✓ | ✓ | ✓ | `403` | `403` | `403` |
| `shelters:update_occupancy` | ✓ | ✓ | ✓ | ✓ | ✓ | `403` |
| `resources:manage` / `resources:assign` / `imports:preview` | ✓ | ✓ | ✓ | `403` | `403` | `403` |
| `assignments:create` / `cancel` / `GET /auth/users` / `GET /auth/responders` | ✓ | ✓ | ✓ | `403` | `403` | `403` |
| `assignments:update_progress` (`accept`, `decline`, `progress`, `complete`) | ✓ | ✓ | ✓ | Own assignments (`403` others) | `403` | `403` |
| `closures:report` / `closures:verify` & `reopen` | ✓ / ✓ | ✓ / ✓ | ✓ / ✓ | ✓ / `403` | ✓ / `403` | `403` / `403` |
| `audit:read` (`GET /api/v1/audit` & overview `recent_audit`) | ✓ | ✓ | ✓ | `403` | `403` | ✓ |
| `auth:manage_users` (`create`, `patch`, `reset-password`) | ✓ | `403` | `403` | `403` | `403` | `403` |

---

## 3. Input Validation, XSS, SQLi & Audit Integrity

- **SQL Injection:** All Phase D & D.1 queries use SQLAlchemy ORM / bound parameters; string searches use bound `.ilike(pattern)` parameters without dynamic SQL concatenation.
- **Stored XSS & Dangerous URI Schemes:** React JSX escapes all rendered text nodes by default; Pydantic schema validators reject `javascript:`, `vbscript:`, and `data:` URIs on `evidence_references` and import URLs (`422`).
- **Native Popups Eliminated:** Removed blocking `window.prompt` and `window.confirm` dialogs in operational views (`IncidentsWorkspaceView`, `IncidentDetailView`, `AssignmentsView`, `SheltersView`), replacing them with keyboard-accessible inline forms.
- **Concurrency & Optimistic Locking:** Incidents, shelters, resources, assignments, road closures, and import batches execute `SELECT ... FOR UPDATE` row locking inside service transactions and validate `expected_version` (`409 Conflict` on stale updates or resource double-allocation).
- **Immutable Audit Ledger:** `audit_events` enforces PostgreSQL `BEFORE UPDATE OR DELETE` trigger `trg_audit_events_immutable`; failed logins, rate-limit `429` rejections, password rotations/resets, verification overrides, and import publications are recorded without passwords, tokens, or secrets.

---

## 4. Residual Constraints Before Internet Production

1. Deploy behind TLS termination with `ENVIRONMENT=production` (automatically enforces `Secure` cookies, rejects `DEBUG=true`, rejects `*` CORS origins, and enables mandatory authentication).
2. Provision production `SECRET_KEY`, operator credentials, and Redis-backed shared rate limiting if scaling horizontally past one Uvicorn worker.
3. Add HTTP security response headers (`Strict-Transport-Security`, `Content-Security-Policy`, `X-Content-Type-Options: nosniff`) at the reverse proxy (Nginx/Caddy) layer.

