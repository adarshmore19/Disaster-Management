# SentinelAI Frontend Architecture Review (`apps/web`)

**Scope:** Architecture, state management, MapLibre GIS performance, motion, design tokens, and testing audit of `apps/web` and `packages/shared-types`.  
**Stack Baseline:** Next.js `^15.3.3` (App Router), React `^19.1.0`, TypeScript `^5.8.3` (`strict: true`, `noUncheckedIndexedAccess: true`), Tailwind CSS `^3.4.17`, MapLibre GL JS `^6.23.1`, Motion `^15.0.3`, Zod `^3.25.0`, Vitest `^3.1.4` + Testing Library.

> **Verification Snapshot (Observed Before Any Edits):**
> - `pnpm --filter flood-action-console-web typecheck` **FAILS** (exit code `1`, 4 TypeScript errors in `src/components/Hydrometeorology/WeatherChart.tsx`).
> - `pnpm --filter flood-action-console-web lint` passes (exit code `0`).
> - `pnpm --filter flood-action-console-web test` passes (`4` test files, `8` tests).
> - `.github/workflows/frontend-ci.yml` gates PRs on `lint` -> `typecheck` -> `test` -> `build`; therefore CI is currently blocked at `typecheck`.

---

## 1. Existing Problems (File-Level Audit)

### 1.1 Broken Build & Typecheck (`WeatherChart.tsx`)
`apps/web/src/components/Hydrometeorology/WeatherChart.tsx` is an unintegrated Phase 1.3 draft committed directly into `src/components/` that breaks `tsc --noEmit`:
1. **Missing dependency (Line 2):** `import { ... } from 'recharts'` — `recharts` is not listed in `apps/web/package.json`.
2. **Non-existent API helper (Line 3):** `import { fetchApi } from '@/lib/api-client'` — `apps/web/src/lib/api-client.ts` defines an internal `getJson`, not `fetchApi`.
3. **Missing type contract (Line 4):** `import { WeatherObservation } from '@/types/api'` — neither `packages/shared-types/src/index.ts` nor `apps/web/src/types/api.ts` exports `WeatherObservation`. Moreover, `apps/api/app/api/v1/router.py` only mounts `system` and `geography` routers (no `/hydrometeorology/rainfall` endpoint exists yet; `WeatherObservation` only exists as a SQLAlchemy model in `apps/api/app/models/hydrometeorology.py`).
4. **Comparator bug (Line 47):** `.sort(([a]) => new Date(a))` passes a single-argument callback returning `Date` instead of a two-argument numeric comparator `(a, b) => number` (`TS2345`).
5. **Secondary defects in the same file:** Missing `"use client"` directive despite `useState`/`useEffect` usage; no `AbortController` cleanup on unmount/prop change; `obs.observation_date.split('T')[0]` would type-error under `noUncheckedIndexedAccess: true` (`string | undefined` index); raw `text-red-600` class and hardcoded `#2563eb` stroke bypass CSS design tokens.

### 1.2 App Router Structure & Server/Client Boundaries
- **`apps/web/src/app/page.tsx` is unnecessarily `"use client"`:** Marked client-only solely to render top-level `<motion.section>` and `<motion.div>` wrappers around static editorial copy (`01 / Chandrapur District` hero) and client children (`ConsoleShell`, `BasinConfluenceGraphic`, `SystemStatusPanel`, `ScopeSummary`). This disables Server Component streaming/RSC caching for static sections and ships hero prose + decorative SVG into the client bundle.
- **`apps/web/src/components/ConsoleShell.tsx` is `"use client"` around `<main>{children}</main>`:** Uses `usePathname()` and `useState` for mobile menu state. While Next.js supports passing Server Component children through a Client wrapper, `page.tsx` and `ScopeSummary.tsx` are also `"use client"`, collapsing the entire `/` route into client-rendered React.
- **`apps/web/src/app/map/page.tsx` performs zero server preloading:** Renders `<ConsoleShell><GeographyWorkspace /></ConsoleShell>` with no server-side initial summary/health fetch and no route-level `loading.tsx`, `error.tsx`, or `not-found.tsx` boundaries anywhere under `apps/web/src/app/`.
- **Hardcoded phase metrics in UI components:** `src/app/page.tsx` (lines 55–95) and `src/components/BasinConfluenceGraphic.tsx` (lines 14–36) hardcode `1,886`, `73`, `6,160`, `33,948`, `2 + 2`, and `83.7–584.1 m` in JSX instead of reading from a typed baseline manifest or live reconciliation summary endpoint. `GeographyWorkspace.tsx` (lines 840–841) similarly hardcodes `73 unnamed polygons, 7 duplicate Census codes, 45 duplicate name/taluka groups` in prose right above dynamic `reconciliationSummary` cards.

### 1.3 TypeScript & `shared-types` Drift
- **Weak GeoJSON typing causes unsafe casts:** `packages/shared-types/src/index.ts` (lines 68–78) defines `GeoJsonGeometry` as `{ type: string; coordinates: unknown }`. Because MapLibre's `GeoJSONSource["setData"]` expects strict `GeoJSON.FeatureCollection` discriminated geometry unions, `ChandrapurMapCanvas.tsx` resorts to `as unknown as MapGeoJsonInput` casts at lines 89, 101, 430, 435, and 440.
- **Unnecessary re-export layer:** `apps/web/src/types/api.ts` simply re-exports everything from `@flood-console/shared-types` (lines 1–25), adding an extra file without adding Zod schemas or separating UI view-models from wire DTOs.
- **Backend/Schema PK type watchpoint:** Phase 1.2 geography models (`Locality`, `MonitoringStation`, `RiverSegment`) use integer primary keys reflected as `number` in `packages/shared-types/src/index.ts`, whereas Phase 1.3 `apps/api/app/models/hydrometeorology.py` uses `UUID` primary keys (`id: Mapped[uuid.UUID]`) and references `localities.id` as `UUID`. Before Phase 1.3/1.4 endpoints are exposed, `shared-types` must become the single authoritative contract synced against Pydantic schemas (`apps/api/app/schemas/`) rather than handwritten ad-hoc frontend interfaces.

### 1.4 Monolithic `GeographyWorkspace.tsx` (1,138 Lines)
`apps/web/src/components/map/GeographyWorkspace.tsx` concentrates six distinct responsibilities in one `"use client"` component:
1. Initial parallel loading of 8 API endpoints (`loadGeography`, lines 96–135).
2. Map layer visibility controls & legend (`visibility`, lines 75–83, 375–465).
3. Locality selection & detail fetching (`handleSelectLocality`, lines 143–160).
4. Terrain & ESA WorldCover feature extraction, scaling math, and dossier UI (`LANDCOVER_META`, `elevScale`, `worldcoverItems`, lines 261–306, 469–718).
5. Client-side searchable locality directory (lines 224–238, 720–772).
6. Three-tab provenance workbench: LGD CSV upload (`handleLgdFileUpload`), decision confirmation (`handleDecisionAction`), stations directory, and rasters/data-sources register (lines 162–222, 779–1135).

This coupling makes targeted unit testing, code splitting, and adding new GIS layers (rainfall grids, forecast polygons, flood extents) brittle.

### 1.5 API Client & Zod Validation Gaps (`apps/web/src/lib/api-client.ts`)
- **Zero runtime response validation:** `zod` (`^3.25.0`) is used in `apps/web/src/lib/env.ts`, yet `api-client.ts` blindly casts `(await response.json()) as T` in `getJson`, `fetchSystemReadiness`, and `postJson` (lines 97, 116, 187). A backend schema mismatch or malformed partial JSON fails silently until a downstream `.toFixed()` or `.map()` throws at render time.
- **Missing `AbortSignal` support on mutations and detail fetches:** `postJson` (lines 167–197) creates an internal timeout controller but accepts no external `AbortSignal`. Worse, `handleSelectLocality` (`GeographyWorkspace.tsx:148`) invokes `fetchLocalityDetail(localityId)` without an `AbortSignal`; rapid clicks across polygons create a race condition where an older, slower response can overwrite the newer selected locality's dossier.
- **`fetchWithTimeout` edge case (lines 51–52):** `externalSignal?.addEventListener("abort", onAbort)` does not check `if (externalSignal?.aborted) controller.abort()` up front; passing an already-aborted signal will still fire the network request.
- **Silent dataset truncation:** `fetchLocalities` defaults to `limit=2000` (backend max `2000`) and `fetchRivers` defaults to `limit=2500` (backend `le=3000`). With `6,160` total HydroRIVERS segments (or future districts > 2,000 localities), pagination (`offset` / `pagination.total`) is never checked, so truncated features are silently omitted without UI indication.
- **Unauthenticated raw `<a download>` links:** `getReconciliationReportUrl` (`api-client.ts:301–306`, used in `GeographyWorkspace.tsx:847, 855`) uses direct browser navigation. Once role-based auth (`SYSTEMDESIGN.md` §2) adds bearer/session headers or CSRF protection, raw `<a href>` downloads will fail or bypass client error handling.

### 1.6 State Management & Data Fetching Strategy Gaps
- **All-or-nothing `Promise.all` failure mode:** In `GeographyWorkspace.tsx:100`, `Promise.all` fetches 8 endpoints together. If `/rasters` or `/reconciliation/decisions` returns 500, the entire GIS workspace renders a full-page error banner (lines 365–371) and discards the valid map layers. Contrast this with `SystemStatusPanel.tsx:51`, which correctly uses `Promise.allSettled` for independent degradation.
- **No cross-route caching or request deduplication:** Navigating `/` -> `/map` -> `/` re-triggers `/health` and `/ready` fetches; navigating `/map` -> `/` -> `/map` re-downloads all `1,886` locality geometries and `2,500` river segments from PostGIS every time.
- **No URL state synchronization:** `selectedLocalityId`, `activeTab`, `searchQuery`, and `visibility` live in ephemeral `useState` inside `GeographyWorkspace.tsx`. Browser reload, back/forward navigation, and deep-linking to a specific locality (`/map?locality=42&tab=reconciliation`) are unsupported.
- **Minimal loading/offline UX:** Initial `/map` load renders a plain text box (`"Loading Chandrapur vector layers from PostGIS..."`, line 412) instead of structural skeletons, and there is no stale-while-offline banner or last-known-timestamp cache for field/control-room network drops.

### 1.7 Tailwind & Design Token Inconsistencies
- **Missing semantic token bindings in `tailwind.config.ts`:** `globals.css` defines `--ok-{bg,border,fg}`, `--warn-{bg,border,fg}`, `--danger-{bg,border,fg}`, `--info-{bg,border,fg}`, and `--focus`, but `tailwind.config.ts` does not expose them under `theme.extend.colors`. Components are forced to repeat raw CSS var arbitrary values (`border-[var(--warn-border)] bg-[var(--warn-bg)] text-[var(--warn-fg)]`).
- **Hardcoded hex colors bypassing CSS variables:**
  - `src/app/page.tsx` (lines 41, 102): `#67C5D8`, `#8ED8E6`, `#0B191F`.
  - `src/components/BasinConfluenceGraphic.tsx` (lines 70, 83, 95, 107, 116–207, 234): `#9FC0CB`, `#67C5D8`, `#5EEAD4`, `#A5B4FC`, `#163C4D`, `#F6F3EB`, `#F59E0B`, `#FDE68A`, `#8ED8E6`.
  - `src/components/map/GeographyWorkspace.tsx` (lines 39–46, 446–455): hardcoded landcover swatch hexes and river legend hexes (`#1d4ed8`, `#0f766e`, `#4338ca`) duplicated separately from `ChandrapurMapCanvas.tsx` `getMapPalette()`.
  - `src/components/Hydrometeorology/WeatherChart.tsx` (lines 38, 59): `text-red-600`, `#2563eb`.
- **Dead CSS class & wasted hook slot:**
  - `ThemeSwitcher.tsx:34` uses `control-press`, which is undefined in `globals.css` and `tailwind.config.ts`.
  - `ThemeProvider.tsx:107` allocates `const [fallbackPref, setFallbackPref] = useState<ThemePreference>("system")` *before* checking `if (ctx !== null) return ctx;`, allocating an unused `useState` hook in every `useTheme()` consumer when mounted inside `ThemeProvider`. Also, `ThemeProvider` initializes state to `"system"` on SSR and updates in `useEffect` (lines 52–61), causing a brief active-button switch in `ThemeSwitcher` on first client render when `localStorage` holds `"light"` or `"dark"`.

### 1.8 MapLibre Worker, Rendering, & Payload Handling (`ChandrapurMapCanvas.tsx`)
- **Static import inflates `/map` initial JS:** `GeographyWorkspace.tsx:7` imports `ChandrapurMapCanvas` statically, bundling `maplibre-gl` synchronously instead of lazy-loading via `next/dynamic(..., { ssr: false })`.
- **Unthrottled `mousemove` state thrashing (lines 334–356):** Every mousemove event runs `map.queryRenderedFeatures(e.point, { layers: ["localities-fill"] })` and unconditionally calls `setHoverReadout(...)`, triggering full React re-renders of `ChandrapurMapCanvas` at 60–120 Hz during cursor movement across the map.
- **Coarse `setData()` re-uploads (lines 424–447):** A single `useEffect([mapReady, districts, localities, rivers, stations])` calls `.setData(...)` on **all four** GeoJSON sources whenever *any* of the four props changes, re-parsing and re-transferring `1,886` polygons and `2,500` river segments to the WebWorker unnecessarily.
- **No LOD / clustering / viewport bounding:** Full district-wide GeoJSON (`1,886` MultiPolygons at `simplify_m=40` + `2,500` river segments) is pushed into memory at zoom `8.3` with zero zoom-based filtering, zero symbol/cluster layers for dense stations/incidents, and zero `bbox` fetching.
- **Fragile click typing & missing map affordances (lines 326–332):** Click handler checks `if (typeof id === "number")` on `feature?.properties?.id` (ignoring `feature.id` or numeric strings). There is no station click interaction on `stations-circle` (stations can only be inspected in the bottom tab), no "Fit district bounds" / "Zoom to selected locality" action, and no keyboard navigation within the map container itself.
- **Worker bundling note:** `package.json` copies `maplibre-gl-worker.mjs` to `public/` on `predev`/`prebuild`, and `ChandrapurMapCanvas.tsx:130` calls `setWorkerUrl("/maplibre-gl-worker.mjs")` inside the mount `useEffect`. This works in standard `next dev`/`next build`, though `public/maplibre-gl-worker.mjs` is currently committed/left on disk and excluded in `eslint.config.mjs:14`, and calling `setWorkerUrl` should be idempotent at module initialization rather than repeated per mount.

### 1.9 Animation Usage
- **`motion` (`^15.0.3`) is installed and properly wrapped in `<MotionConfig reducedMotion="user">` (`ThemeProvider.tsx:97`)**, paired with CSS `@media (prefers-reduced-motion: reduce)` (`globals.css:97–105`).
- **Layout-thrashing `width` animations:** `ScopeSummary.tsx:118` and `GeographyWorkspace.tsx:571, 663` animate `initial={{ width: 0 }} animate={{ width: ... }}`. Animating `width` forces browser layout recalculation on every frame; GPU-composited `scaleX` with `style={{ transformOrigin: "left" }}` avoids layout thrashing.
- **Latency in emergency triage tabs:** `GeographyWorkspace.tsx:821` wraps tab panels in `<AnimatePresence mode="wait">` with `duration: 0.18`. Exiting the old tab before entering the new tab introduces ~360 ms of dead transition time when an operator switches rapidly between LGD Reconciliation, Stations, and Data Sources.

### 1.10 Responsive & Testing Gaps
- **Mobile/tablet ergonomics:** On viewports `< xl` (`< 1280px`), `GeographyWorkspace` stacks the `420px` map above the Locality Dossier, Directory, and 3-tab Workbench (`1,138` lines of vertical flow). Search directory silently truncates results to `.slice(0, 60)` (lines 227, 237) without displaying `"Showing 60 of N"` or pagination controls. LGD review action buttons (`Confirm` / `Reject`, lines 971–986) are `py-1 text-[11px]` (~26 px tall), below the 44 px touch target guideline for field/tablet use.
- **Test coverage gaps (`apps/web/src/__tests__/`):**
  - Only 4 test files (8 tests total) exist.
  - `WeatherChart.tsx` has 0 tests and fails `tsc`.
  - `geography-map.test.tsx` mocks `maplibre-gl` completely and never tests LGD CSV upload (`handleLgdFileUpload`), confirm/reject decision submission (`handleDecisionAction`), search filtering (`village-search`), partial endpoint failures, or out-of-order locality selection cancellation.
  - `api-client.test.ts` covers `parseClientEnv`, `fetchSystemReadiness` 503s, and network rejection on `fetchSystemHealth`, leaving `fetchLocalities`, `fetchRivers`, `uploadLgdCsv`, `submitReconciliationDecision`, timeout aborts, and `ErrorResponse` JSON parsing untested.
  - No automated accessibility checks (`vitest-axe` / Playwright `axe-core`) or browser E2E smoke tests exist in `.github/workflows/frontend-ci.yml`.

---

## 2. Proposed Component & Feature Architecture

Preserve the existing stack (`Next.js App Router`, `React 19`, `TypeScript`, `Tailwind`, `MapLibre GL JS`, `Zod`, `Vitest`, `Motion`) and organize `apps/web/src/` around **domain features + shared primitives**, creating directories only as features become active (no empty speculative folders):

```text
apps/web/src/
├── app/
│   ├── layout.tsx                   # Server: fonts, inline theme script, ThemeProvider + MotionConfig
│   ├── globals.css                  # CSS custom properties & reduced-motion rules
│   ├── error.tsx                    # Client: root route error boundary with retry
│   ├── loading.tsx                  # Server: root loading skeleton
│   ├── page.tsx                     # Server Component: composes OverviewHero (server) + StatusStrip (client) + ScopeSummary (server)
│   └── map/
│       ├── page.tsx                 # Server Component: reads searchParams, wraps MapWorkspace with Suspense/ErrorBoundary
│       ├── loading.tsx              # Structural map + dossier skeleton
│       └── error.tsx                # GIS workspace error boundary
├── features/
│   ├── overview/                    # Operations overview ("/" route)
│   │   ├── components/
│   │   │   ├── OverviewHero.tsx     # Server Component (pure editorial prose + static metrics)
│   │   │   ├── BasinConfluenceGraphic.tsx # Client interactive SVG schematic
│   │   │   ├── SystemStatusPanel.tsx      # Client live /health + /ready polling strip
│   │   │   └── ScopeSummary.tsx     # Server Component (or thin animated bar leaf only)
│   │   └── constants/
│   │       └── baseline-metrics.ts  # Typed Phase 1.2 reference constants (single source for overview)
│   ├── geography/                   # Geographic intelligence & LGD desk ("/map" route)
│   │   ├── components/
│   │   │   ├── GeographyWorkspace.tsx     # Lean orchestrator (<200 lines): URL state + layout composition
│   │   │   ├── LayerControlDeck.tsx       # Layer checkboxes + shared legend swatches
│   │   │   ├── LocalityDossier.tsx        # Selected locality attributes, DEM & WorldCover bars
│   │   │   ├── LocalityDirectory.tsx      # Search input + virtualized/paginated locality list
│   │   │   ├── ProvenanceWorkbench.tsx    # Tabbed container (Reconciliation | Stations | Sources)
│   │   │   ├── LgdReconciliationPanel.tsx # Summary strip, CSV upload, decision review table
│   │   │   ├── StationsPanel.tsx          # Verified vs unverified station quality cards
│   │   │   └── DataSourcesPanel.tsx       # Rasters & immutable source register
│   │   ├── hooks/
│   │   │   ├── useGeographyLayers.ts      # Independent Promise.allSettled layer loading + per-resource errors
│   │   │   ├── useLocalityDetail.ts       # AbortController-safe locality selection + cache
│   │   │   └── useMapSearchParams.ts      # Syncs selectedLocalityId, tab, q, layers with URL searchParams
│   │   └── constants/
│   │       └── landcover.ts               # Shared ESA WorldCover & river palette constants
│   └── hydrometeorology/            # Phase 1.3+ rainfall/hydrology (replaces broken WeatherChart draft)
│       └── components/
│           └── WeatherChart.tsx           # Fixed, typed, SVG/Canvas or approved chart lib once API exists
├── components/
│   ├── layout/
│   │   ├── ConsoleShell.tsx         # Client navigation + header + EmergencyBanner slot
│   │   ├── EmergencyBanner.tsx      # Server-safe operational boundary banner
│   │   └── ThemeSwitcher.tsx        # Client theme toggle
│   ├── maps/
│   │   ├── ChandrapurMapCanvas.tsx  # Client MapLibre wrapper (dynamically imported with ssr: false)
│   │   ├── map-palette.ts           # Light/dark MapLibre & legend shared color tokens
│   │   └── map-layers.ts            # Declarative MapLibre source/layer spec builders
│   └── ui/
│       ├── Icons.tsx
│       ├── StatusBadge.tsx          # Unified ok/warn/danger/info/loading badge
│       └── ThemeProvider.tsx
├── lib/
│   ├── api-client.ts                # Base fetchWithTimeout + Zod schema validation + typed endpoints
│   ├── api-schemas.ts               # Zod schemas validating @flood-console/shared-types responses
│   └── env.ts                       # Client env validation
└── types/
    └── api.ts                       # Re-exports @flood-console/shared-types + UI-only view types
```

### Server vs. Client Component Boundaries
- **Server Components by default:** `app/layout.tsx`, `app/page.tsx`, `app/map/page.tsx`, `EmergencyBanner.tsx`, `ScopeSummary.tsx` (extracting only the animated land-cover bar if motion is kept), `DataSourcesPanel`, and static editorial headers. Keeping `app/page.tsx` as a Server Component trims client hydration cost and allows Next.js to stream static overview sections immediately even when the FastAPI backend is cold or unreachable.
- **Client Component islands (`"use client"`):** Strictly reserved for browser-API / interactive state boundaries:
  - `ThemeProvider` & `ThemeSwitcher` (`localStorage`, `matchMedia`)
  - `ConsoleShell` (`usePathname`, mobile drawer state)
  - `SystemStatusPanel` (live `/health` and `/ready` refresh)
  - `BasinConfluenceGraphic` (interactive SVG node inspector)
  - `GeographyWorkspace` & `ChandrapurMapCanvas` (loaded via `next/dynamic(..., { ssr: false })` inside `GeographyWorkspace`)

---

## 3. State Management & Data Fetching Strategy

### 3.1 Do We Need TanStack Query Right Now?
**Phase A (Current Phase 1.2–1.3): No — avoid adding TanStack Query yet.**
- **Why:** Currently the frontend only serves two routes (`/` and `/map`) with mostly read-only GIS baseline data (`1,886` localities, `2,500`–`6,160` river segments, static rasters/data sources) and two low-frequency operator mutations (CSV upload, LGD decision confirm/reject). Adding `@tanstack/react-query` today introduces provider boilerplate, hydration/SSR dehydration setup, and bundle overhead for 8 one-shot reads.
- **What to use in Phase A instead:**
  1. **URL Search Params (`useSearchParams` / `router.replace`)** as the source of truth for shareable workspace state on `/map`: `?locality=42&tab=reconciliation&q=Bamni&layers=district,localities,rivers`.
  2. **Hardened `api-client.ts` with `AbortController` + Zod validation:**
     - Add `signal` support to `postJson` and fix `fetchWithTimeout` to immediately reject/abort if `externalSignal?.aborted` is already `true`.
     - Validate API payloads with Zod (`safeParse` / `parse` in `lib/api-schemas.ts`) aligned 1:1 with `packages/shared-types`. On schema mismatch, throw a typed `ApiClientError("Invalid backend response shape", 502, "schema_mismatch")` so corrupt payloads never crash React rendering silently.
  3. **Custom feature hooks (`useGeographyLayers`, `useLocalityDetail`)** using `Promise.allSettled` + `Map<number, LocalityDetailResponse>` in-memory detail cache + `AbortController` ref so clicking polygon B cancels any in-flight fetch for polygon A.
- **When to adopt TanStack Query (Phase B / Phase 4):** Once Phase 1.3+ live telemetry polling (15–60 s station hydrographs, forecast ingestion freshness), Phase 4 priority-ranking worklists with optimistic officer overrides, and multi-route mutations across `/events` and `/response` arrive, TanStack Query becomes strongly justified for stale-while-revalidate caching, background polling, and mutation invalidation. Keep the `api-client.ts` functions pure (`(params, signal) => Promise<T>`) so they drop cleanly into `queryFn` later with zero rewrite.

### 3.2 Error, Loading, and Offline-Resilience Boundaries
- **Independent degradation (`Promise.allSettled`):** In `useGeographyLayers`, split critical spatial layers (`districts`, `localities`, `rivers`, `stations`) from secondary provenance panels (`dataSources`, `rasters`, `reconciliationSummary`, `reviewQueue`). If `/rasters` fails, the map remains interactive and only the `Sources` tab displays a scoped retry alert.
- **Route-level boundaries:** Add `app/error.tsx` and `app/map/error.tsx` for unexpected render failures, plus `app/map/loading.tsx` matching the 8/4-column map + dossier grid skeleton to prevent Cumulative Layout Shift (CLS).
- **Offline / Weak-Connectivity Readiness (Control-Room Requirement):**
  - Display a non-blocking connectivity status indicator when `navigator.onLine === false` or when API requests return `timeout` / `network_error`, showing the UTC timestamp of the last successful fetch (`lastSyncedUtc`).
  - Surface explicit pagination completeness warnings whenever `features.length < pagination.total` (e.g., if river segments exceed the query `limit`), never silently dropping features.

### 3.3 Alignment with `packages/shared-types`
- Keep wire DTOs strictly in `packages/shared-types/src/index.ts`, mirroring `apps/api/app/schemas/*.py`.
- Replace `GeoJsonGeometry.coordinates: unknown` with strict GeoJSON coordinate/geometry types (or discriminated `Point | MultiPoint | LineString | MultiLineString | Polygon | MultiPolygon` union) so `ChandrapurMapCanvas.tsx` eliminates all `as unknown as MapGeoJsonInput` assertions.
- Add `WeatherObservation` / `HydrologicalObservation` types to `packages/shared-types` **only** alongside the corresponding FastAPI Pydantic schemas in `apps/api/app/schemas/` — never invent unbacked frontend DTOs.

---

## 4. Animation Strategy

### 4.1 Primary Library Recommendation: `motion/react` (`^15.0.3`)
- **Use `motion` (`motion/react`) exclusively.** It is already installed in `apps/web/package.json`, natively integrates with React 19, and is globally configured via `<MotionConfig reducedMotion="user">` in `ThemeProvider.tsx:97`.
- **Do NOT install GSAP.** GSAP adds a duplicate imperative animation runtime (~25–70 KB gzip depending on plugins), requires manual `gsap.context()` / `ScrollTrigger` cleanup inside `useEffect` across React Strict Mode double-mounts, and offers no value for a high-trust operational console over `motion/react` + CSS transitions.
- **When GSAP would ever be justified (explicit rule):** Only if a future Phase 4 feature requires a synchronized, multi-track canvas/timeline scrub (e.g., 50+ simultaneous hydrograph + flood-plume replay layers tied frame-by-frame to a scrubbable timeline controller) where React state updates are too slow. Even then, MapLibre's native `paint`/`filter` transitions or `requestAnimationFrame` should be evaluated first.

### 4.2 Performance & Emergency-Critical Motion Rules
1. **Zero blocking exits on operational controls:** Remove `<AnimatePresence mode="wait">` on `ProvenanceWorkbench` tabs and `LocalityDossier` (`GeographyWorkspace.tsx:501, 821`). Use immediate cross-fade or instant swap (`duration: 0.12`, no `mode="wait"`) so rapid triage clicks are never delayed by exiting animations.
2. **GPU-composited properties only:** Replace `initial={{ width: 0 }} animate={{ width: ... }}` (`ScopeSummary.tsx:118`, `GeographyWorkspace.tsx:571, 663`) with `initial={{ scaleX: 0 }} animate={{ scaleX: 1 }}` + `style={{ width: `${pct}%`, transformOrigin: "left" }}`. Only animate `transform` and `opacity`.
3. **Reserve motion for hierarchy & state clarity:** Keep subtle entrance fades (`<= 220ms`) and `layoutId` tab indicators; forbid continuous ambient pulsing/bouncing animations on non-critical elements, and ensure `@media (prefers-reduced-motion: reduce)` (`globals.css:97`) and `<MotionConfig reducedMotion="user">` stay active at the root.

---

## 5. MapLibre Architecture & Performance

### 5.1 Lazy Loading & Worker Bundling
- **Lazy-load `ChandrapurMapCanvas`:** Wrap with `next/dynamic(() => import("@/components/maps/ChandrapurMapCanvas"), { ssr: false, loading: () => <MapSkeleton /> })`. This removes `maplibre-gl` (~800 KB+ JS/CSS) from non-map routes and avoids SSR `window` guards.
- **Worker bundling (`maplibre-gl-worker.mjs`):** Keep the `prepare:maplibre` script in `package.json`, ensure `public/maplibre-gl-worker.mjs` is gitignored (verify `.gitignore` vs `.gitkeep` so stale worker versions aren't accidentally committed across `maplibre-gl` upgrades), and call `setWorkerUrl("/maplibre-gl-worker.mjs")` once at module scope in `ChandrapurMapCanvas.tsx` guarded by `typeof window !== "undefined"` rather than inside every mount `useEffect`.

### 5.2 Source Diffing & Avoiding Full GeoJSON Re-Serialization
- **Split the single `useEffect` (lines 424–447) into one `useEffect` per source** (`districts`, `localities`, `rivers`, `stations`) and track the last applied reference with a `useRef` (or memoized `buildVerifiedStationsFc` via `useMemo`). Updating `stations` must never re-upload `localities` or `rivers` to the MapLibre WebWorker.
- **Dynamic selection via `setFeatureState` or layer `filter`:** Keep `selectedLocalityId` isolated to its dedicated filter `useEffect` (`setFilter` on `localities-selected-fill` / `localities-selected-outline`), or set `promoteId: "id"` on the `chandrapur-localities` source and use `map.setFeatureState({ source: "chandrapur-localities", id }, { selected: true })` so selection styling updates in <1 ms without re-evaluating layer filters over 1,886 polygons.

### 5.3 Scaling Beyond 1,886 Localities & 6,160 River Segments (LOD & Clustering)
- **Current state:** `fetchLocalities({ limit: 2000, simplify_m: 40 })` and `fetchRivers({ limit: 2500, hydrological_scope: "chandrapur_local" })` load full GeoJSON into browser memory.
- **Near-term LOD (Phase A):**
  - Default initial river query to `min_order=3` (or `mainstem` + higher Strahler orders) at district zoom (`zoom < 10`), fetching order 1–2 tributaries only when `zoom >= 10.5` using the viewport `bbox` parameter already supported by `GET /api/v1/geography/rivers?bbox=...` (`apps/api/app/api/v1/geography.py:151`).
  - Use MapLibre `minzoom` / `maxzoom` on `localities-outline` and `rivers-unclassified-line` so fine hairline boundaries don't clutter district overview zoom (`zoom < 9`).
  - Enable `cluster: true, clusterMaxZoom: 11, clusterRadius: 40` on point sources once incident reports or dense gauges (> 50 points) are plotted.
- **Medium-term vector tiles (Phase B):** When multi-district boundaries or all `6,160`+ catchment river segments are needed simultaneously without `limit` caps, add a PostGIS `ST_AsMVT` tile endpoint (`/api/v1/geography/tiles/{z}/{x}/{y}.pbf`) and switch `chandrapur-localities` / `chandrapur-rivers` from `type: "geojson"` to `type: "vector"`. MapLibre's layer specs in `map-layers.ts` remain largely identical (`"source-layer"` added).

### 5.4 Interaction, Controls, & Rendering Budget
- **Throttle `mousemove` hover readouts:** Wrap `mousemove` handling in `requestAnimationFrame` and compare `(hitId, roundedLat, roundedLon)` before calling `setHoverReadout`. Move the hover readout badge into a tiny isolated `<MapHoverReadout />` child or update DOM/state without re-rendering the map wrapper.
- **Robust feature selection & station clicks:**
  - Read `const rawId = feature?.properties?.id ?? feature?.id; const id = Number(rawId);` and guard `Number.isFinite(id)` so numeric or stringified IDs work reliably.
  - Add click interaction on `stations-circle` to highlight/open the station in the inspector or switch to the `Stations` tab and scroll to that station card.
- **Missing map controls:** Add a `ScaleControl` (`unit: "metric"`), a "Reset District View" (`flyTo` `[79.35, 20.0]`, zoom `8.3`) button, and a "Zoom to Selected Locality" action using the locality's `centroid_lat`/`centroid_lon` or geometry bbox.
- **Rendering budget target:**
  - Initial `/map` JS chunk (excluding lazy MapLibre): `< 180 KB` gzipped.
  - MapLibre style init + initial GeoJSON `setData` frame time: `< 16 ms` main-thread block per tick (geometry parsing offloaded to `maplibre-gl-worker.mjs`).
  - Hover pointer move React re-renders: `<= 15–20 Hz` (throttled via `rAF` + early-out when hovered locality ID hasn't changed), `0` allocations on `localities`/`rivers` sources after initial load.

---

## 6. UX Hierarchy & Route Organization

### 6.1 Current vs. Target Route Map
Preserve the clean 2-route simplicity for Phase 1.2 while structuring routes so Phase 1.3–4 capabilities slot in without crowding `/map`:

| Route | Role | Status | Primary Content & Epistemic Boundary |
|---|---|---|---|
| `/` | **Operations Overview** | Active (Phase 0–1.2) | Central operational question, verified baseline ledger, live `/health` & `/ready` dependency telemetry, Wardha–Wainganga–Pranhita schematic, Pilot Scope & Epistemic Provenance Ladder (`SRC-01` .. `OFC-05`). |
| `/map` | **Geographic Intelligence & Data Quality** | Active (Phase 1.2) | Primary MapLibre canvas + Layer Control Deck, Locality Polygon Dossier (Census/LGD + DEM + WorldCover), Searchable Directory, and Provenance Workbench (`LGD Reconciliation`, `Monitoring Stations`, `Rasters & Data Sources`). |
| `/hydrometeorology` | **Hydrometeorology & Gauges** | Planned (Phase 1.3) | Dedicated route (or gated tab) once `/api/v1/hydrometeorology/*` endpoints exist: IMD/GPM IMERG rainfall time series (`WeatherChart` rebuilt properly) + CWC gauge hydrographs with WL/DL/HFL threshold lines. |
| `/events` | **Event Investigation & Replay** | Planned (Phase 4) | Historical flood event replay timeline, label quality audit, model vs baseline comparison without future-data leakage. |
| `/response` | **Priority Triage & Assignments** | Gated (Phase 4) | Feature-flagged (`NEXT_PUBLIC_ENABLE_RESPONSE_MODULES=false` until Phase 1.3+ labels & backend auth are verified). Houses LLM report extraction review (`LLM-04`), duplicate grouping, rubric-based priority ranking, and human-approved assignments (`OFC-05`). |

### 6.2 Feature-Gating Rule for Future Modules
- Never render interactive controls for unbacked Phase 4 workflows (flood-risk scores, AI triage rankings, evacuation routing) in production/pilot UI.
- Gate planned routes behind explicit environment/capability flags and backend readiness metadata so `ConsoleShell` navigation displays only active, data-backed routes (plus a clear non-interactive roadmap status line as it does today).

---

## 7. Implementation Priorities

### Critical Fixes (Immediate — Unblock CI & Fix Bugs)
1. **Unbreak `tsc --noEmit` in `WeatherChart.tsx`:** Either remove/quarantine the premature `apps/web/src/components/Hydrometeorology/WeatherChart.tsx` draft (since `/hydrometeorology/rainfall`, `recharts`, `fetchApi`, and `WeatherObservation` do not exist yet) OR replace it with a clean, dependency-free/validated component once Phase 1.3 backend routes land. Fix the `.sort((a, b) => ...)` bug in the process.
2. **Fix `handleSelectLocality` race condition (`GeographyWorkspace.tsx:143–160`):** Attach an `AbortController` per selection so rapid polygon clicks cancel superseded `/api/v1/geography/localities/{id}` requests.
3. **Fix `fetchWithTimeout` already-aborted signal check & add `signal` to `postJson` (`api-client.ts:44–70, 167–197`).**
4. **Fix `useTheme()` wasted hook call (`ThemeProvider.tsx:107`)** and remove the dead `control-press` class (`ThemeSwitcher.tsx:34`).
5. **Switch `GeographyWorkspace` initial fetch from `Promise.all` to `Promise.allSettled` (`GeographyWorkspace.tsx:100`)** so non-critical provenance endpoint failures do not blank out the GIS map.

### High-Value Refactors (Phase A Quality & Performance)
1. **Decompose `GeographyWorkspace.tsx` (1,138 lines)** into `features/geography/` components (`LayerControlDeck`, `LocalityDossier`, `LocalityDirectory`, `ProvenanceWorkbench` + 3 tab panels) and hooks (`useGeographyLayers`, `useLocalityDetail`, `useMapSearchParams`).
2. **Split `ChandrapurMapCanvas.tsx` source updates & throttle `mousemove`:** Separate `setData` effects per source, memoize `buildVerifiedStationsFc`, `rAF`-throttle `mousemove` hover readouts, lazy-load the map via `next/dynamic(..., { ssr: false })`, and add "Reset District View" + station click support.
3. **Add Zod validation in `api-client.ts`** (`lib/api-schemas.ts`) and tighten `GeoJsonGeometry` in `packages/shared-types/src/index.ts` to remove `as unknown as MapGeoJsonInput` casts.
4. **Restore Server Component boundaries:** Remove `"use client"` from `app/page.tsx`, extract static overview prose into Server Components, and add `app/error.tsx`, `app/map/loading.tsx`, and `app/map/error.tsx`.
5. **Consolidate design tokens:** Register `--ok-*`, `--warn-*`, `--danger-*`, `--info-*`, and `--focus` in `tailwind.config.ts`, centralize landcover/river palettes in shared constants, switch width animations to GPU `scaleX`, and remove `mode="wait"` from workbench tabs.
6. **URL sync & mobile ergonomics:** Sync `locality`, `tab`, and `q` to URL search params; show `"Showing 60 of N"` (or pagination) in the locality directory; enforce `>= 40–44px` touch targets on LGD `Confirm`/`Reject` buttons.
7. **Expand test coverage:** Add Vitest suites for LGD CSV upload, manual confirm/reject actions, locality search, `AbortController` cancellation on rapid selection, `api-client` timeouts/Zod validation errors, and automated `axe` accessibility assertions on `/` and `/map`.

### Future Architectural Preparation (Phase 1.3 – Phase 4)
1. **Sync `packages/shared-types` with Pydantic OpenAPI / schemas** before implementing Phase 1.3 `/hydrometeorology/*` endpoints (explicitly resolving `UUID` vs `int` ID types across `hydrometeorology.py` and `geography.py`).
2. **Viewport-driven river LOD & PostGIS `ST_AsMVT` vector tiles** when expanding beyond `2,500` local river segments or adding multi-district coverage.
3. **Adopt TanStack Query** when live station telemetry polling, forecast freshness indicators, and Phase 4 optimistic officer priority overrides are introduced.
4. **Authenticated file downloads:** Replace raw `<a href={getReconciliationReportUrl(...)}>` links with `fetch` + `Blob` downloads once role-based auth headers are enforced.

### Unnecessary Complexity to Avoid
- **Do NOT install GSAP** while `motion/react` handles all UI transitions cleanly under `<MotionConfig reducedMotion="user">`.
- **Do NOT add Redux, Zustand, or a global client store** — URL search params + React component/hook state (and TanStack Query later when polling/mutations multiply) cover all needs cleanly.
- **Do NOT create speculative empty directories or stub pages** for Phase 4 AI/response workflows before backend contracts exist.
- **Do NOT add a second charting library** until Phase 1.3 hydrometeorology API contracts are finalized (evaluate lightweight SVG vs `recharts` at that time, keeping bundle size and dark-mode token compatibility in mind).

