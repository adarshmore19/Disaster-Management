# SentinelAI: Final Website Completion & Release Baseline Report

> **Milestone:** Final Website Completion (pre-ML model training & SentinelAI mobile application handoff)  
> **Scope:** `apps/web` Next.js App Router operational console across all 13 implemented routes (`/` Overview, `/map`, `/digital-twin`, `/predictions`, `/operations`, `/incidents`, `/incidents/[id]`, `/shelters`, `/resources`, `/assignments`, `/road-closures`, `/imports`, `/audit`) aligned strictly to [`../design.md`](../design.md).

---

## 1. Overall Release Status

The SentinelAI web console is cohesive, responsive, accessible, integrated with live FastAPI + PostgreSQL/PostGIS APIs, and free of fabricated operational or prediction data. No mock prediction weights, synthetic shelter capacities, or unverified route-safety guarantees exist in the UI.

- **Auth & Account Route Decision:** Backend auth contracts (`/api/v1/auth/login`, `/logout`, `/me`, `/session`, `/change-password`, `/users/{id}/reset-password`) are fully wired inside `/operations` (`OperatorAuthPanel`) and the sidebar footer sign-in shortcut. Standalone `/login`, `/profile`, and `/security` routes are deferred as explicit release-scope limitations rather than duplicating unrequested pages.

---

## 2. Completed Website Routes

All 13 routes share `ConsoleShell`, `EmergencyBanner` (`India Emergency 112`), single document `<h1>` (`"Chandrapur Flood Action Console"`), skip-to-content navigation, Warm-Stone Daylight Light and Marine-Slate Control-Room Dark themes, and live FastAPI integration:

1. **`/` (`OverviewHero`, `SystemStatusPanel`, `ScopeSummary`, `ProvenanceLadder`)**: Chandrapur `1,886` locality baseline, HydroRIVERS DAG topology, live PostgreSQL/PostGIS readiness ledger, live hydrometeorology availability (`Stations (With Data)`, `Rainfall Rows`, `Flood Events / SAR`), ML pipeline readiness status, and links to `/digital-twin` and `/predictions`.
2. **`/map` (`GeographyWorkspace`)**: MapLibre GL JS vector/raster workspace, layer toggles, locality search/filtering, LGD reconciliation upload & JSON/CSV export, CWC station provenance, and `prefers-reduced-motion` `jumpTo` support.
3. **`/digital-twin` (`DigitalTwinConsoleView`, `DigitalTwinMapCanvas`)**: 12-layer evidence registry, Rust D8 HAND relief vs ML risk vs LGD identity styling, responsive canvas sizing (`h-[380px] sm:h-[480px] lg:h-[560px]`), event observation timeline (`No flood events ingested`), and explicit `BLOCKED_MISSING_HYDRAULIC_INPUTS` disclosure.
4. **`/predictions` (`PredictionConsoleView`)**: Pre-cutoff dataset readiness audit (`BLOCKED_INSUFFICIENT_LABELS` when verified event labels are below thresholds), feature attribution explorer, and zero fabricated risk scores.
5. **`/operations` (`OperationsDashboardView`, `OperatorAuthPanel`)**: Inline RBAC session sign-in, signed-in `Rotate Password` workflow (`POST /api/v1/auth/change-password`), real-time incident/shelter/resource/assignment counts, and explicit empty/unauthenticated error banners.
6. **`/incidents` & `/incidents/[id]` (`IncidentsWorkspaceView`, `IncidentDetailView`)**: Optimistic-concurrency incident lifecycle, search & filters, verify/reject workflows, notes/evidence updates, and transition audit timeline.
7. **`/shelters` (`SheltersView`)**: Shelter registry, capacity/occupancy validation, verification badges, never marking unverified shelters as safe.
8. **`/resources` (`ResourcesView`)**: Resource inventory, availability filters, and conflict-safe allocation state (`409` handling).
9. **`/assignments` (`AssignmentsView`)**: Responder dispatch assignment lifecycle (`accept`, `decline`, `progress`, `complete`, `cancel`) with loading locks and `try/catch` error banners.
10. **`/road-closures` (`RoadClosuresView`)**: Reported vs verified closures with `verify`/`reopen` loading locks and `try/catch` error handling; never certifies unverified routes as safe.
11. **`/imports` (`DataImportsView`)**: Two-stage CSV/GeoJSON staging with `.csv`/`.geojson` local file loader, explicit `is_test_data` flag, validation error table, approval/publish workflow, and verified Chandrapur control-room contacts.
12. **`/audit` (`AuditLedgerView`)**: Searchable/filterable immutable `audit_events` viewer with clean single `PageHeading`.

---

## 3. UI & Accessibility Fixes Applied

- **Navigation & Sidebar (`ConsoleShell.tsx`, `ThemeSwitcher.tsx`)**: Restored all 12 navigation links across `Situational Core`, `Emergency Operations`, and `Governance`; fixed stacked `Appearance` + `ThemeSwitcher` width overflow inside the `248px` rail; added compact collapsed (`72px`) auth button; added `Escape` dismissal for the mobile drawer; tracked `--emergency-banner-height` dynamically across resizes.
- **Heading & Control Semantics (`Primitives.tsx`)**: Switched `PageHeading` from `<h1>` to `<h2>` to enforce one document `<h1>`; defaulted `Button` `type="button"` to prevent accidental form submission; unified `StatusBadge`, `EmptyState`, and `Skeleton` across operational views.
- **Error Handling & Auth UX**: Added `try/catch` + `busyId` locks to assignment and road-closure mutations, inline `Rotate Password` (`changeOwnPassword`) in `/operations`, and local `.csv`/`.geojson` file loading in `/imports`.

---

## 4. Browser Verification & Compatibility

Playwright QA (`apps/web/e2e/sentinel.spec.ts`, `pnpm --filter flood-action-console-web test:e2e`) reuses the local cached Chromium binary (`chromium-1248`) via `apps/web/playwright.config.ts` without reinstalling dependencies:

- **Chromium (`chromium-1248`):** Covered route navigation without console/page errors across all 12 workspace routes, Light & Dark themes, Digital Twin layer toggles/search, `/imports` unauthenticated guard & disposable `is_test_data` preview validation, `/audit` filter interactions, `1440×900` / `1280×800` / `768×1024` / `390×844` responsive overflow checks (`scrollWidth <= innerWidth + 1`), mobile drawer `Escape` close, and `prefers-reduced-motion` support.
- **Firefox compatibility:** Stock `/usr/bin/firefox` lacks Playwright's patched Juggler binary and no Firefox build is present in `~/.cache/ms-playwright`, so Firefox execution was not performed cleanly without downloading dependencies outside scope.

---

## 5. Known Limitations & Handoff for ML / Mobile

1. **Blocked Live ML Training:** Supervised flood-impact training (`can_train_supervised_model=false`) requires ingested historical Chandrapur `flood_events`, IMD/GPM `weather_observations`, CWC `hydrological_observations`, and `>= 25` confirmed positive/negative `locality_flood_labels` (`>= 3` dated events). Website prediction contracts (`/api/v1/predictions/*`) and UI views are ready for model weights without frontend rewrites.
2. **Blocked Hydrodynamic Solver:** Coupled 1D/2D inundation simulation (`can_run_physical_simulation=false`) requires surveyed channel bathymetry, CWC rating curves, and Manning's `n` inputs; currently D8 HAND terrain remains explicitly labeled static relief.
3. **Standalone Account Pages Deferred:** Dedicated `/login`, `/profile`, and `/security` routes are omitted in this release; operator login and password rotation run cleanly inside `/operations`.
4. **Mobile App Handoff:** Mobile clients should authenticate against `/api/v1/auth/login` + CSRF/session headers, consume `/api/v1/geography/*`, `/api/v1/digital-twin/*`, `/api/v1/predictions/*`, and `/api/v1/incidents/*` + `/api/v1/shelters/*`, preserve the verified vs unverified trust badges, and retain the India Emergency 112 fallback banner.

