# Frontend Design & Engineering Audit (`docs/DESIGN_AUDIT.md`)

> **Scope & Method:** Static inspection of `apps/web/` (`package.json`, `tailwind.config.ts`, `src/app/*`, `src/components/**/*`, `src/lib/*`, `src/types/*`) cross-referenced against `docs/DESIGN.md`, `docs/INFO.md`, `docs/ARCHITECTURE.md`, and `docs/HASE_1_3_ACCEPTANCE_REPORT.md`. **No application code was modified during this audit.**

---

## Executive Summary

The existing Chandrapur Phase 1.2 web console establishes several strong engineering habits—a synchronous no-flash theme script (`layout.tsx:32`), `<MotionConfig reducedMotion="user">` (`ThemeProvider.tsx:97`), a persistent India Emergency 112 boundary notice (`EmergencyBanner.tsx`), and explicit epistemic separation of unverified vs. verified stations. However, the UI suffers from **critical compile/runtime breakage in Phase 1.3 charting**, **emergency-color misuse on the GIS map**, **accessibility defects on interactive SVG and live-region nodes**, **monolithic component density**, and **unresolved brand/typography governance drift**.

| Severity | Count | Key Themes |
|---|---|---|
| **P0 — Critical / Broken** | 3 | `WeatherChart.tsx` broken imports/API/sort; missing `DataAvailabilityDashboard.tsx`; `BasinConfluenceGraphic.tsx` suppressed focus rings |
| **P1 — High (Safety / UX / A11y)** | 6 | Red color on verified CWC stations & built-up landcover; `mousemove` `aria-live` spam; sub-36px touch targets; no map pan-to-selection; silent 60-item directory slice |
| **P2 — Medium (Visual / Architecture)** | 7 | Brand/name conflict (`SentinelAI` vs `District Flood Action Console`); `Fraunces` serif vs `Geist` telemetry; 1,138-line `GeographyWorkspace.tsx`; hardcoded hex values; dead `control-press` class; cramped mobile telemetry; missing skeletons & offline states |

---

## 1. Broken State & Missing Phase 1.3 Artifacts (P0)

### 1.1 `apps/web/src/components/Hydrometeorology/WeatherChart.tsx` Is Non-Functional
- **Missing Dependency (`package.json`):** `WeatherChart.tsx:2` imports `recharts` (`LineChart`, `Line`, `XAxis`, `YAxis`, `CartesianGrid`, `Tooltip`, `Legend`, `ResponsiveContainer`), which is **not declared** in `apps/web/package.json`. Importing this component breaks `next build` / `tsc --noEmit`.
- **Non-Existent Exports (`api-client.ts`, `types/api.ts`):**
  - `WeatherChart.tsx:3` imports `fetchApi` from `@/lib/api-client`, which does not exist (`api-client.ts` exports `getJson` privately and typed endpoint helpers publicly).
  - `WeatherChart.tsx:4` imports `WeatherObservation` from `@/types/api`, which does not exist (`src/types/api.ts` exports only Phase 1.2 geography/system types).
- **Wrong API Path (`WeatherChart.tsx:25`):** Calls `/hydrometeorology/rainfall` without the `/api/v1` prefix used across all endpoints in `api-client.ts`.
- **Broken Sort Comparator (`WeatherChart.tsx:47`):** `.sort(([a]) => new Date(a))` passes a single-argument callback returning a `Date` object instead of a numeric difference `(a, b) => a[0].localeCompare(b[0])`, leaving chronological ordering unreliable.
- **Token & State Violations (`WeatherChart.tsx:37–60`):** Hardcodes `text-red-600` (`line 38`) and `#2563eb` (`line 59`), lacks `AbortController` cleanup, lacks an empty-data (`chartData.length === 0`) state, and uses unstyled text for loading.

### 1.2 `DataAvailabilityDashboard.tsx` Missing Despite Acceptance Report Claim
- `docs/HASE_1_3_ACCEPTANCE_REPORT.md:53` lists `apps/web/src/components/Hydrometeorology/DataAvailabilityDashboard.tsx` as a delivered frontend component, but `apps/web/src/components/Hydrometeorology/` contains **only** `WeatherChart.tsx`.

---

## 2. Brand, Naming & Scope Governance Drift

### 2.1 `District Flood Action Console` vs. `SentinelAI` Conflict
- **Current UI:** `apps/web/src/app/layout.tsx:27` (`District Flood Action Console · Chandrapur`), `ConsoleShell.tsx:43` (`District Flood Action Console`), and `dashboard.test.tsx:54` enforce the descriptive pilot title.
- **Governance Record (`docs/INFO.md:7–9, 206`):** Explicitly states *"The project was once referred to as 'SentinelAI'. The user explicitly rejected that name. Do not use it as the current project name."*
- **Architectural Tension:** The redesign brief targets **SentinelAI** and multi-module navigation (Predictions, Digital Twin, Shelters, Routes, Citizen Reports), whereas `docs/INFO.md` (lines 29, 34, 53) and `docs/ARCHITECTURE.md` (line 140) forbid Phase 2 scope, route-safety claims, or labeling the Phase 1 GIS map a Digital Twin.
- **Audit Recommendation:** Centralize branding behind a single `BRAND_CONFIG` token and keep all Phase 2–4 modules strictly gated behind roadmap state until the Chief Architect / user resolves naming and phase scope.

---

## 3. Colour Discipline & Token Violations

### 3.1 Red Reserved for Danger Violated in Map & Landcover
- **`ChandrapurMapCanvas.tsx:65, 82`:** Plots **verified CWC monitoring stations** (`verification_status === "verified_cwc"`) in danger red (`#B91C1C` light / `#F87171` dark). In a flood command center, red circles on active rivers visually signal critical danger even when water levels are normal. **Fix:** Use emerald/teal (`--ok-border`) for normal verified stations and shift to amber/red *only* on Warning/Danger threshold breach.
- **`GeographyWorkspace.tsx:44`:** Assigns danger red (`#B91C1C`) to ESA WorldCover `Built-up (50)` landcover, competing with danger indicators. **Fix:** Use neutral slate (`#64748B` / `#94A3B8`).

### 3.2 Hardcoded Hex Literals Bypassing CSS Tokens
- **`page.tsx:41, 102`:** Primary CTA button hardcodes `border-[#8ED8E6] bg-[#67C5D8] text-[#0B191F] hover:bg-[#8ED8E6]`, and Compass icon hardcodes `text-[#67C5D8]`.
- **`ScopeSummary.tsx:52–56`:** Hardcodes 5 landcover colors (`#D99B26`, `#2D6A4F`, `#74A57F`, `#9E8D74`, `#1D4D8B`) and omits 3 classes present in `GeographyWorkspace.tsx` (`Built-up`, `Bare/Sparse`, `Wetland`).
- **`BasinConfluenceGraphic.tsx:83, 95, 107, 147–206, 234`:** Hardcodes `#163C4D`, `#67C5D8`, `#5EEAD4`, `#A5B4FC`, `#F59E0B`, `#8ED8E6`, `#FDE68A`, `#F6F3EB` inside SVG nodes and labels.
- **`ChandrapurMapCanvas.tsx:51–86` & `GeographyWorkspace.tsx:446–454`:** Duplicates river & map hex colors in JS and inline Tailwind arbitrary classes (`bg-[#1d4ed8] dark:bg-[#60a5fa]`) instead of shared design tokens.

### 3.3 Inverted Hero Surface & Visual Contrast Jump
- `page.tsx:21` renders a dark teal hero card (`--hero-bg: #163C4D`) inside a warm cream light-mode page (`--bg: #F3EFE6`), while `.dark` shifts `--hero-bg` only slightly to `#152D38`. In light mode, this creates a heavy dark rectangle rather than cohesive daylight operational hierarchy; in dark mode, `--bg` (`#121615`) and `--hero-bg` (`#152D38`) lack clear surface separation.

---

## 4. Typography & Visual Hierarchy Issues

- **Editorial Serif Friction (`layout.tsx:7–11`, `tailwind.config.ts:9`):** `Fraunces` (`--font-display`) is applied to operational technical headings (`02 / Live Dependency Ledger`, `Locality Polygon Dossier`, `Chandrapur GIS Operations Map`, `Monitoring Station Quality & Provenance` in `SystemStatusPanel.tsx:117`, `GeographyWorkspace.tsx:349, 475, 1010`). In high-density telemetry interfaces, high-contrast literary serifs slow rapid scanning compared to geometric technical sans-serifs (`Geist`).
- **3-Font Load Overhead (`layout.tsx:2`):** Loads `Fraunces`, `Plus Jakarta Sans`, and `IBM Plex Mono`. Consolidating to `Geist` + `Geist Mono` aligns UI text and tabular telemetry metrics onto shared optical proportions.
- **Missing Type & Spacing Tokens (`globals.css`):** `globals.css` defines only color tokens (`--bg` to `--info-fg`) and lacks typography scale, spacing, radius, elevation, and motion duration variables.

---

## 5. Accessibility Defects (WCAG 2.2 AA)

1. **Suppressed Focus Indicator (`BasinConfluenceGraphic.tsx:141, 168, 195`):** Interactive `<g role="button" tabIndex={0}>` SVG nodes explicitly set `className="cursor-pointer focus:outline-none"` without rendering a custom SVG focus ring, hiding keyboard focus completely for Bamni, Pauni, and Confluence nodes.
2. **Screen-Reader Announcement Flood (`ChandrapurMapCanvas.tsx:509–512`):** The coordinate hover pill uses `aria-live="polite"` while updating on every `mousemove` event (`setHoverReadout`), causing assistive tech to queue dozens of rapid lat/lon announcements as the pointer crosses the map.
3. **Sub-Minimum Touch Targets:**
   - `ThemeSwitcher.tsx:34`: `min-h-[30px]` buttons.
   - `GeographyWorkspace.tsx:395`: Layer control labels have `min-h-[28px]` with tiny `h-3.5 w-3.5` (`14px`) native checkboxes.
   - `GeographyWorkspace.tsx:975, 983`: Reconciliation `Confirm` / `Reject` buttons use `px-2.5 py-1` (~`26px` height) with `space-x-2`.
4. **Missing Keyboard Tab Navigation (`GeographyWorkspace.tsx:784–818`):** `role="tablist"` renders `aria-selected` and `aria-controls`, but does not implement `ArrowLeft` / `ArrowRight` / `Home` / `End` roving tabindex navigation.
5. **Tiny Unresponsive SVG Text (`BasinConfluenceGraphic.tsx:116–127, 205`):** Uses `fontSize="8.5"` and `"9.5"` inside `viewBox="0 0 420 205"`, scaling below readable legibility on `360px` mobile screens.
6. **Missing Skip-to-Content Link (`ConsoleShell.tsx`):** Keyboard users must tab through the 112 banner, ThemeSwitcher, and navigation links on every route before reaching `<main>`.

---

## 6. Component Density, Interaction & Layout Weaknesses

### 6.1 `GeographyWorkspace.tsx` Monolith (1,138 Lines)
- Combines 8 API calls, LGD CSV upload, decision confirm/reject mutations, 7 map layer toggles, MapLibre wrapper, locality dossier, elevation visualizer, WorldCover chart, directory search, and 3-tab bottom workbench in a single client component.

### 6.2 Spatial & Directory Interaction Gaps
- **No Pan-to-Selection (`GeographyWorkspace.tsx:143–160`, `ChandrapurMapCanvas.tsx`):** Selecting a village in the searchable directory updates `selectedLocalityId` and highlights the polygon via filter expression, **but never pans/zooms the map** to `centroid_lat`/`centroid_lon`. Users looking at the district view cannot easily see where a small village sits without manual zooming.
- **Silent Directory Truncation (`GeographyWorkspace.tsx:227, 237`):** `filteredLocalities` slices `.slice(0, 60)` out of 1,886 polygons with **zero UI indicator** telling the operator `"Showing first 60 of 1,886 — refine search"`, and offers no quick filter for `"Unnamed (73)"` or `"Unreconciled"`.
- **Cramped Fixed Map Height (`ChandrapurMapCanvas.tsx:502`):** Hardcoded `h-[420px] sm:h-[540px]` wastes vertical space on `1440px` monitors and forces scrolling between the map, layer bar, and bottom workbench.
- **Raw Enum Strings Exposed (`GeographyWorkspace.tsx:538, 543, 872`):** Prints `unreconciled_no_lgd` and `BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED` (`break-all`) directly in primary dossier/ledger slots instead of human-readable status labels paired with secondary machine codes.
- **No Station / River Hover Inspection (`ChandrapurMapCanvas.tsx:339–346`):** `queryRenderedFeatures` only queries `localities-fill`; hovering or clicking verified CWC stations or rivers yields no map tooltip or station jump.

### 6.3 Shell, Navigation & CSS Hygiene
- **Dead CSS Class (`ThemeSwitcher.tsx:34`):** Applies `control-press`, which is undefined in `globals.css` and `tailwind.config.ts`.
- **Cramped Mobile Telemetry (`SystemStatusPanel.tsx:161, 203`):** Uses `grid-cols-3` unconditionally without responsive collapse (`grid-cols-1 sm:grid-cols-3`), truncating `Reported UTC` and `Detail` on `360px`–`390px` screens.
- **Static Roadmap Text in Header (`ConsoleShell.tsx:101–103`):** `Queued roadmap: Flood Labels (1.3) · Ranking / AI Review / Replay (Phase 4)` sits as unstyled monospace text in the nav bar instead of structured Phase-gated navigation.
- **Unstyled Mobile Menu (`ConsoleShell.tsx:64–67`):** Uses abrupt `block` / `hidden` toggle without Escape-key dismissal or focus management.

---

## 7. Missing Design & Resilience States

| Screen / Flow | Current Behavior | Missing State |
|---|---|---|
| **Map & Inspector Loading** (`GeographyWorkspace.tsx:411, 487`) | Plain centered text (`Loading Chandrapur vector layers...`, `Loading locality attributes...`) | Layout-matched skeleton placeholders preventing vertical CLS jump |
| **LGD Upload & Decision Feedback** (`GeographyWorkspace.tsx:938–940`) | Plain `<p>` text; no confirmation before `Reject` | `role="status"` toast/banner, loading spinner on active row, confirmation dialog before rejecting candidate LGD |
| **Offline / Stale Telemetry** (`SystemStatusPanel.tsx`) | Manual `Refresh Status` button only; no `navigator.onLine` listener | Explicit `OFFLINE / STALE` timestamp warning and inline retry CTA |
| **Empty Filter / Zero Data** (`WeatherChart.tsx`, `GeographyWorkspace.tsx:767`) | `WeatherChart` renders empty chart axes; directory shows 1-line text | Actionable empty state (`Clear search` button; explicit `"0 observations"` message) |

---

## 8. Prioritized Remediation Roadmap

1. **Immediate (Before Any New UI Feature):**
   - Fix or replace `WeatherChart.tsx` (remove unbundled `recharts` / missing `fetchApi`, wire valid `/api/v1/hydrometeorology/rainfall` endpoint + types + empty state) and deliver or remove references to `DataAvailabilityDashboard.tsx`.
   - Restore keyboard focus visibility on `BasinConfluenceGraphic.tsx` SVG buttons and remove `aria-live="polite"` from `mousemove` hover coordinates in `ChandrapurMapCanvas.tsx`.
   - Change verified CWC stations (`ChandrapurMapCanvas.tsx`) from red to emerald-teal (`--ok-border`) and `Built-up` landcover (`GeographyWorkspace.tsx`) from red to neutral slate.
2. **Design System Unification (Next Sprint):**
   - Resolve `SentinelAI` vs. `District Flood Action Console` brand naming via `BRAND_CONFIG` and Chief Architect approval.
   - Migrate `globals.css`, `tailwind.config.ts`, and `layout.tsx` to the `design.md` Control-Room Dark + Daylight Light tokens and `Geist` + `Geist Mono` typography.
   - Remove dead `control-press` class, expand touch targets to `>= 36px` (`44px` mobile), and add `ArrowLeft`/`ArrowRight` tab keyboard support.
3. **Workspace Ergonomics:**
   - Split `GeographyWorkspace.tsx` into modular subcomponents (`MapControlDeck`, `LocalityInspector`, `LocalityDirectory`, `LgdReconciliationDesk`, `StationRegister`, `DataSourceRegister`).
   - Add map `flyTo` / pan-to-selected-locality, directory match count (`Showing 60 of N`) + status quick-filters, skeleton loaders, and `360px`-safe telemetry grids.
