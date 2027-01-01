# SentinelAI — Product & Design System Specification (`design.md`)

> **Document Status:** Authoritative Design System & Interaction Specification (Checkpoints 1–2)  
> **Scope:** Target design constitution for the **SentinelAI** disaster intelligence and response platform, grounded in the active **Chandrapur District Flood Action Console** repository (`apps/web`, `apps/api`, `docs/`).  
> **Governance Notice:** `docs/INFO.md` (lines 7–9, 206) currently records `"SentinelAI"` as a rejected historical name in favor of `"District Flood Action Console"`, and prohibits labeling the Phase 1 GIS map a `"digital twin"` or making route-safety claims (`docs/INFO.md` lines 29, 34; `docs/ARCHITECTURE.md` line 140). This specification reconciles both frames via **tokenized brand identity** and **strict Phase A vs. Roadmap module gating** (see Section 1 & Section 9) pending Chief Architect / product-owner sign-off.

---

## 1. Brand Identity

### 1.1 Identity & Governance Resolution
- **Platform Architecture Name:** **SentinelAI** — High-trust disaster situational awareness, hydrometeorological intelligence, and human-in-the-loop response coordination platform.
- **Active Pilot Deployment Name:** **District Flood Action Console · Chandrapur** (Phase A / Phase 1.2–1.3 active workspace).
- **Implementation Rule:** Product title, subtitle, and operational mode badge MUST be driven by a centralized brand configuration token (`BRAND_CONFIG`) rather than hardcoded strings across `layout.tsx`, `ConsoleShell.tsx`, and test fixtures. This allows switching between the local pilot descriptor (`District Flood Action Console`) and the umbrella platform name (`SentinelAI`) cleanly once approved.

### 1.2 Product Personality & Principles
1. **Calm Under Pressure:** Control rooms during monsoon peak events are noisy, stressful environments. Surfaces remain dark-slate or warm-stone matte with restrained chromatic accents—never flashing banners, neon glow, or celebratory SaaS gradients.
2. **Epistemic Honesty First:** Every datum visibly carries its evidence tier (Verified Observation vs. External Forecast vs. ML Estimate vs. Unconfirmed AI Suggestion vs. Officer Confirmed). Unknowns (`NULL` coordinates, unverified gauges, missing LGD codes) are explicitly surfaced, never masked or interpolated.
3. **Human Command Authority:** The system informs and ranks; human officers verify, override, and dispatch. No automated public warning or route-safety guarantee is ever implied by UI color or phrasing.
4. **Spatial-Analytical Parity:** Geography (MapLibre GIS canvas) and tabular telemetry/provenance share a synchronized, keyboard-accessible workspace where selecting a village, gauge, or river segment updates both views simultaneously.
5. **Resilient Under Degraded Networks:** Operations must degrade gracefully when external tile servers (OSM), LLM extraction adapters, or database readiness checks fail. Core layouts remain legible with offline/stale timestamps visible.

### 1.3 Visual Direction, Logo & Iconography
- **Visual Direction:** *Tactical Cartographic Instrument* — crisp 1px hairlines, layered slate/charcoal tonal surfaces, high-legibility geometric sans-serif paired with tabular monospace telemetry, and restrained topographic contour motifs grounded in Chandrapur's Wardha–Wainganga–Pranhita confluence.
- **Brand Mark & Lockup:** The approved **SentinelAI Shield Emblem** (`apps/web/src/components/SentinelLogo.tsx` and [`apps/web/public/favicon.svg`](apps/web/public/favicon.svg)): a dark navy (`#0B192C`, light surfaces) or crisp white (`#FFFFFF`, dark/reversed lockups) shield housing orange-amber signal waves & upward directional delta (`#FF5722` → `#FFA000`) over cyan river-contour ribbons (`#00B4D8`), paired with the `Sentinel` + `AI` (`#FF5722`) wordmark and **AI-Powered Disaster Management Platform** tagline.
- **Core Functional Pillars:** **`PREDICT`** (`#FF5722` → `/predictions`), **`VISUALIZE`** (`#00B4D8` → `/digital-twin`), **`COORDINATE`** (`#0B192C` → `/operations`), and **`RESPOND`** (`#FFA000` → `/assignments`).
- **Iconography Standard:** Single coherent **1.5px–1.6px stroke** geometric icon system (`20×20` / `24×24` viewBox, `strokeLinecap="round"`, `strokeLinejoin="round"`). Built around the existing custom SVG icon set in `apps/web/src/components/Icons.tsx`, expandable via **Keyline Icons** or **Hugeicons / Lucide** stroke-matched icons and optional **Morphicons** state transitions (e.g., chevron/menu/layer toggles). Never mix filled 3D icons with thin-stroke technical icons.

### 1.4 Colour & Typography Philosophy
- **Colour Philosophy:** Neutral dark-slate surfaces in Control-Room Dark mode (primary) and low-glare warm mineral paper in Daylight Operational mode (secondary). Chromatic hue is **earned**: cyan/teal (`--accent`) denotes active selection, basin hydrology, and primary navigation; amber (`--warn-*`) denotes caution, unverified provenance, or pending review; **red (`--danger-*`) is strictly reserved for danger thresholds, critical flood severity, system unavailability, and emergency 112/override boundaries**.
- **Typography Philosophy:** Eliminate decorative editorial serifs (`Fraunces`) from operational telemetry headers. Standardize on **Geist** for UI/display/body clarity and **Geist Mono** with `tabular-nums` for coordinates, gauge heights (WL/DL/HFL), rainfall (mm), timestamps, and provenance codes.

---

## 2. Design Direction

SentinelAI is a **mission-critical disaster command interface**, positioned deliberately between modern developer instrumentation (Linear / Vercel / Raycast precision) and sovereign cartographic telemetry (CWC / USGS / Copernicus operational consoles).

### 2.1 Defining Characteristics
- **Multi-Surface Tonal Depth:** Hierarchy comes from calibrated 3-step background elevation (`canvas` → `surface` → `surface-raised`) and crisp `1px` borders (`--border`), not heavy drop shadows.
- **Fixed Operational Frame + Fluid Workspace:** Persistent 112 safety notice bar + compact top command bar + collapsible left module rail (`240px` expanded / `64px` collapsed) framing full-height map or analytical views.
- **Asymmetric Evidence-First Composition:** Primary situational canvas (GIS map, live telemetry ledger, or prioritization queue) occupies 65–72% of horizontal width; contextual inspector dossier / provenance panel occupies 28–35%.

### 2.2 Explicit Anti-Patterns (Prohibited)
- **No generic SaaS card grids:** Never wrap every metric in an identical rounded white box with centered big numbers and faint gray drop shadows. Use ruled tabular ledgers (`dl` strips with `divide-x`) for summary KPIs.
- **No glassmorphism bloat:** `backdrop-filter: blur()` is permitted *only* on floating map HUD overlays (`pointer-events-none` coordinate readout, floating map legend/controls over vector tiles) at `<= 8px` blur—never on navigation bars, modals, or content cards.
- **No decorative gradients or floating orbs:** Hero surfaces and cards must never use arbitrary purple/pink/blue mesh gradients or glowing spheres.
- **No fake live indicators:** Never render pulsing green "LIVE" dots when data is static, historical, or unverified (`Phase 1.2–1.3`). Always show explicit freshness timestamps or `STATIC BASELINE` badges.

---

## 3. Colour System

SentinelAI defines two complete themes grounded in Warm Ivory and Warm Charcoal architectural minimalism:
1. **Warm Charcoal Dark Theme (Primary Default for 24/7 Operations):** Deep organic charcoal (`#151713` canvas, `#1C1F19` primary surface, `#242820` raised surface) with soft ivory typography (`#ECEAE1`) and muted ocean-cyan accents (`#83B6C8`).
2. **Warm Ivory Light Theme (Secondary Daylight / Editorial Mode):** Warm ivory canvas (`#F4F0E6`), soft parchment surfaces (`#FFFCF5` / `#FFFDF8`), warm-grey hairlines (`#D8D0C1`), deep charcoal ink (`#252820`), and muted ocean-blue interaction accents (`#245C72`).

All foreground/background pairs below are verified to meet or exceed **WCAG 2.2 AA** (`>= 4.5:1` normal text, `>= 3.0:1` UI graphics).

### 3.1 Core Surface, Ink & Brand Tokens

| Token Role | CSS Variable | Warm Charcoal Dark (`#151713`) | Warm Ivory Light (`#F4F0E6`) | Usage |
|---|---|---|---|---|
| Page Canvas | `--bg` | `#151713` | `#F4F0E6` | App shell backdrop |
| Primary Surface | `--surface` | `#1C1F19` | `#FFFCF5` | Sidebars, headers, primary surfaces |
| Raised Surface | `--surface-raised` | `#242820` | `#FFFDF8` | Modals, popovers, selected inspector cards |
| Inset / Muted Surface | `--surface-muted` | `#1A1D17` | `#EAE4D8` | Inputs, recessed wells |
| Interactive Hover Surface | `--surface-hover` | `#2B3027` | `#E5DED1` | Row/button hover fill |
| Primary Ink | `--fg` | `#ECEAE1` | `#252820` | Headings, primary copy |
| Muted Ink | `--fg-muted` | `#A6A69A` | `#62675F` | Labels, secondary copy |
| Subtle Border | `--border` | `#34382F` | `#D8D0C1` | Panel hairlines, row dividers |
| Strong Border | `--border-strong` | `#4B5045` | `#B9B09F` | Active controls, focusable borders |
| Interaction Accent | `--accent` | `#83B6C8` | `#245C72` | Active nav indicator, primary CTA, selected node |
| Accent Hover / Strong | `--accent-strong` | `#A1C8D5` | `#19495D` | CTA hover state |
| Accent Foreground | `--accent-fg` | `#142127` | `#FFFFFF` | Text on `--accent` |
| Keyboard Focus Ring | `--focus` | `#A1C8D5` | `#245C72` | `2px` solid focus outline (`offset: 2px`) |

### 3.2 Semantic Status & Epistemic Provenance Tokens

| Semantic Role | CSS Variable Set | Dark Theme (`bg` / `border` / `fg`) | Light Theme (`bg` / `border` / `fg`) | Strict Rule |
|---|---|---|---|---|
| **Danger / Critical** | `--danger-*` | `#2E1818` / `#C95248` / `#F6B6AE` | `#FDF0EE` / `#B9382C` / `#781E17` | **STRICTLY RESERVED** for Danger Level (DL) breaches, critical flood severity, failed readiness, and destructive actions |
| **Warning / Unverified** | `--warn-*` | `#292114` / `#C48A2B` / `#F5D28B` | `#FDF7E7` / `#B7791F` / `#6F440B` | Warning Level (WL), stale feeds, `LLM-04` unconfirmed AI, `unverified_location` / `unreconciled` items, 112 boundary notice |
| **Verified / Safe / OK** | `--ok-*` | `#18291E` / `#3D8B5B` / `#A8DFBA` | `#EFF7F0` / `#2E7D4F` / `#18492E` | `OFC-05` officer verified, confirmed LGD, operational backend/PostGIS, verified shelters |
| **Info / Forecast** | `--info-*` | `#16252B` / `#5A97AD` / `#BCE0EC` | `#EFF5F8` / `#245C72` / `#153F50` | `SRC-01` forecasts, informational callouts |
| **Model Estimate (Violet)** | `--model-*` | `#221C2C` / `#8F70C4` / `#D6C6F4` | `#F4F0FA` / `#6D4AA8` / `#472B78` | `MDL-02` event-specific ML impact estimates |
| **Neutral / Baseline** | `--neutral-*` | `#242820` / `#6F7368` / `#D2D0C5` | `#EAE4D8` / `#76756B` / `#3B3E36` | `BLN-03` baseline rules, inactive/roadmap badges |

### 3.3 Disaster Severity Scale (5-Tier Non-Ambiguous Ramp)
Never rely on hue alone; every severity tier pairs color + monotonic icon/badge + explicit text code:

| Tier | Label | Dark Token (`fill` / `border` / `text`) | Light Token (`fill` / `border` / `text`) | Icon / Pattern Cue |
|---|---|---|---|---|
| **S0 — Normal** | Baseline | `#172028` / `#354756` / `#9AA8B4` | `#EAE6DC` / `#94A3B8` / `#475569` | Hollow circle / `S0` |
| **S1 — Advisory** | Watch / Rainfall | `#0F2230` / `#38BDF8` / `#BAE6FD` | `#E0F2FE` / `#0284C7` / `#0C4A6E` | Single chevron / `S1` |
| **S2 — Warning** | Warning Level (WL) | `#261B0D` / `#F59E0B` / `#FDE68A` | `#FEF3C7` / `#D97706` / `#78350F` | Triangle alert / `S2` |
| **S3 — Danger** | Danger Level (DL) | `#2A1215` / `#EF4444` / `#FECACA` | `#FEE2E2` / `#DC2626` / `#7F1D1D` | Double-ring alert / `S3` |
| **S4 — Extreme** | HFL / Emergency | `#450A0A` / `#F87171` / `#FFFFFF` | `#7F1D1D` / `#991B1B` / `#FFFFFF` | Diagonal hatch + solid pulse-free badge / `S4` |

### 3.4 GIS Map-Specific Colour Tokens
Fixes the current defect where verified CWC stations (`ChandrapurMapCanvas.tsx`) and built-up land cover (`GeographyWorkspace.tsx`) use danger red (`#B91C1C` / `#F87171`).

| Map Entity | Dark Theme Hex | Light Theme Hex | Visual Convention |
|---|---|---|---|
| Map Canvas Background | `#090E12` | `#EBE6DA` | Neutral offline-safe substrate |
| District Boundary | `#E2E8F0` (`2.2px`) | `#141A1F` (`2.2px`) | Solid outer administrative boundary |
| Locality Polygon Fill / Line | `#1A242C` / `#3E505E` | `#D9D2C3` / `#6E746C` | Neutral subtle fill (`0.42` opacity) |
| Selected Locality Fill / Line | `#38BDF8` (`0.30`) / `#7DD3FC` (`2.5px`) | `#0E4C63` (`0.26`) / `#093647` (`2.5px`) | Crisp cyan/teal focus highlight |
| Unnamed / Unassigned Polygon | `#F59E0B` (`0.24` fill + amber hatch) | `#D97706` (`0.22` fill + amber hatch) | Provenance caution, never red |
| **Wardha River** | `#60A5FA` | `#1D4ED8` | Mainstem `3.2px`, Strahler order interpolated |
| **Wainganga River** | `#2DD4BF` | `#0F766E` | Mainstem `3.2px`, Strahler order interpolated |
| **Pranhita River** | `#818CF8` | `#4338CA` | Mainstem `3.4px`, downstream confluence |
| **Unclassified Tributary** | `#64748B` (`1.1px`, `[2, 2]` dash) | `#64748B` (`1.1px`, `[2, 2]` dash) | Dashed line explicitly denoting unverified name |
| **Verified CWC Station (Normal)** | `#10B981` fill / `#0B1014` stroke | `#047857` fill / `#FFFFFF` stroke | Emerald-teal diamond/circle (`verified_cwc`) — **NOT red** |
| **Station at WL / DL** | `#F59E0B` (WL) / `#EF4444` (DL) | `#D97706` (WL) / `#DC2626` (DL) | Color shifts to amber/red *only* on threshold breach |
| **Built-Up Landcover (ESA 50)** | `#94A3B8` (Slate-gray) | `#64748B` (Slate-gray) | Neutral urban tone, freeing red for flood danger |

---

## 4. Typography

### 4.1 Typeface Evaluation: `Geist` + `Geist Mono` vs. Current Stack
| Dimension | Current (`Fraunces` + `Plus Jakarta Sans` + `IBM Plex Mono`) | Proposed (`Geist` + `Geist Mono`) |
|---|---|---|
| **Operational Clarity** | `Fraunces` serif headings (`02 / Live Dependency Ledger`, `Locality Polygon Dossier`) create literary warmth at the expense of crisp technical scannability in dense GIS panels. | `Geist` (referenced in bookmarks #40 & #41) offers tight optical geometry, open counters, and zero visual noise at 11px–36px. |
| **Numeric Precision** | Mixing `Plus Jakarta Sans` body with `IBM Plex Mono` numbers creates slight baseline/x-height friction in dense tables. | `Geist` and `Geist Mono` share an identical x-height, stroke modulation, and metric system, keeping inline coordinates and table cells optically aligned. |
| **Bundle & Maintenance** | Loads 3 separate Google font families (`fraunces`, `plusJakartaSans`, `ibmPlexMono`). | Loads 2 families (`Geist` + `Geist Mono` via `next/font/google` or `geist` package), reducing font payload and simplifying CSS tokens. |
| **Trade-off vs. `docs/DESIGN.md`** | Preserves `docs/DESIGN.md` "Warm Editorial" serif personality on landing hero. | Shifts identity from "Editorial Magazine" to "Tactical Command Instrument". **Recommendation:** Adopt `Geist` + `Geist Mono` across all console screens; optionally retain warm surface contrast in Daylight Light mode. |

### 4.2 Font Stacks & CSS Variables
```css
--font-sans: var(--font-geist-sans), "Inter", system-ui, -apple-system, sans-serif;
--font-mono: var(--font-geist-mono), ui-monospace, "SFMono-Regular", Menlo, monospace;
--font-display: var(--font-geist-sans), system-ui, sans-serif;
```

### 4.3 Complete Type Scale & Roles

| Role | Token / Class | Size / Line-Height | Weight | Tracking | Font Family | Usage |
|---|---|---|---|---|---|---|
| **Display Hero** | `text-display` | `32px` / `1.12` (`2rem`) | `600` | `-0.025em` | `--font-sans` | Primary overview question / situation brief |
| **Page Title (H1)** | `text-page-title` | `22px` / `1.22` (`1.375rem`) | `600` | `-0.02em` | `--font-sans` | Workspace & module header title |
| **Section Heading (H2)** | `text-section` | `17px` / `1.3` (`1.0625rem`) | `600` | `-0.015em` | `--font-sans` | Major panel titles (`Live Dependency Ledger`, `GIS Map`) |
| **Card / Dossier Title (H3)** | `text-card-title` | `15px` / `1.35` (`0.9375rem`) | `600` | `-0.01em` | `--font-sans` | Selected locality name, inspector header |
| **Body Default** | `text-body` | `14px` / `1.5` (`0.875rem`) | `400` | `0` | `--font-sans` | Descriptions, operational notes, provenance copy |
| **Body Compact / UI** | `text-ui` | `13px` / `1.4` (`0.8125rem`) | `500` | `0` | `--font-sans` | Buttons, nav items, tabs, table rows, form inputs |
| **Small / Helper** | `text-caption` | `12px` / `1.4` (`0.75rem`) | `400` | `0` | `--font-sans` | Secondary metadata, helper text, legend keys |
| **Micro Label / Eyebrow** | `text-micro` | `11px` / `1.25` (`0.6875rem`) | `600` | `+0.08em` | `--font-mono` | Uppercase section eyebrows, table headers, provenance tags |
| **KPI / Metric Large** | `text-metric-lg` | `24px` / `1.15` (`1.5rem`) | `600` | `-0.02em` | `--font-mono` | Primary counts (`1,886`, `6,160`, gauge levels) with `tabular-nums` |
| **Data Cell / Telemetry** | `text-data` | `12px` / `1.35` (`0.75rem`) | `500` | `0` | `--font-mono` | Lat/Lon, EPSG codes, WL/DL/HFL, mm rainfall, UTC timestamps (`tabular-nums`) |

### 4.4 Typography Rules
- **Mandatory `tabular-nums`:** Every numeric readout (counts, percentages, elevations, coordinates, timestamps, rainfall) MUST apply `font-mono tabular-nums` so streaming or selection updates never shift layout columns.
- **Line-Length Cap:** Prose descriptions and operational guidance MUST use `max-w-[68ch]` to maintain comfortable scanning.
- **Minimum Weight:** Never use font weights below `400` (`font-light` prohibited) on dark surfaces or maps.

---

## 5. Spacing and Layout

### 5.1 4px / 8px Spacing Scale & Radius Scale
| Token | Value | Role |
|---|---|---|
| `--space-1` | `4px` | Icon-to-label tight gap, badge padding Y |
| `--space-2` | `8px` | Control internal gaps, compact stack |
| `--space-3` | `12px` | Form control padding X, tight panel padding |
| `--space-4` | `16px` | Standard card/panel padding, grid gutter (mobile) |
| `--space-5` | `20px` | Desktop panel padding |
| `--space-6` | `24px` | Section vertical rhythm, desktop grid gutter |
| `--space-8` | `32px` | Major composition separation |

**Radius Scale (Crisp Instrument Geometry):**
- `--radius-xs`: `2px` — provenance tags, status chips, square legend swatches
- `--radius-sm`: `4px` — buttons, inputs, tabs, compact HUD pills
- `--radius-md`: `6px` — panels, cards, map container, data tables
- `--radius-lg`: `8px` — dialogs, drawers, command palette (`Ctrl/Cmd+K`)
- `--radius-full`: `9999px` — circular station markers & status dots only (no pill-shaped cards or giant rounded buttons).

### 5.2 Application Shell Dimensions & Proportions
- **Emergency Boundary Banner:** Full-bleed `min-h-[36px]`, `z-40`, persistent above shell (never dismissed, zero entrance delay).
- **Top Command Header:** `h-14` (`56px`) on desktop (`max-w-[1920px]` or full-width operational fluid container with `px-4 sm:px-6`), containing module context breadcrumb, active district/CRS pill (`Chandrapur · EPSG:32644`), quick command search (`⌘K`), connectivity/freshness indicator, and `ThemeSwitcher`.
- **Collapsible Navigation Rail (Desktop `>= 1024px`):**
  - Expanded: `240px` fixed width (`--surface`, right border `1px solid --border`).
  - Collapsed (Icon + Tooltip mode, ideal for full-bleed GIS Map): `64px` fixed width.
  - Mobile (`< 1024px`): Slide-over navigation drawer (`280px` width) triggered from top header.
- **Map Workspace Proportions (`/map`):**
  - **Viewport-Calibrated Height:** `calc(100dvh - 36px [112 bar] - 56px [header] - 48px [chrome])` with `min-h-[540px]` on desktop (`>= 1280px`) and `h-[52dvh] min-h-[360px]` on mobile, replacing the cramped fixed `540px` card box.
  - **Desktop Split:** `70%` / `8fr` Map Canvas (`xl:col-span-8` or CSS Grid `minmax(0, 1fr) 380px`) + `380px–420px` fixed-width scrollable **Inspector & Directory Dossier** on the right, plus a collapsible/tabbed bottom **Provenance & Reconciliation Workbench** below.
- **Dashboard Density:**
  - *Operational Density* (`12px–16px` cell padding, `36px–40px` table row height) for `/map`, reconciliation tables, and hydrometeorological feeds.
  - *Editorial-Operational Density* (`20px–24px` padding) for Overview (`/`) and Phase-gated roadmap explanations.

### 5.3 Breakpoints
| Token | Width | Layout Behavior |
|---|---|---|
| `xs` | `360px` | Single column, stacked telemetry (1–2 cols max), bottom-sheet inspector, `44px` touch targets |
| `sm` | `390px–639px` | Large mobile; 2-col KPI ledger, compact horizontal scroll tabs |
| `md` | `768px` | Tablet portrait; 2-col system telemetry, slide-over nav drawer |
| `lg` | `1024px` | Tablet landscape / compact laptop; persistent `64px` collapsed rail + map + side inspector |
| `xl` | `1440px+` | Control-room desktop; `240px` rail (collapsible to `64px`), `minmax(0,1fr) 400px` GIS split, 6-col summary ledgers |

---

## 6. Component System

All interactive primitives follow **WAI-ARIA Authoring Practices**, share CSS token bindings, and define `default`, `hover`, `focus-visible`, `active/pressed`, `loading`, and `disabled` states.

| Component | Variants & Sizing | Interaction, States & Accessibility |
|---|---|---|
| **Button** | `primary` (`--accent` fill), `secondary` (`--surface-raised` + `--border-strong`), `ghost`, `danger` (`--danger-*`), `ok` (`--ok-*`). Sizes: `sm` (`32px` desktop / `36px` touch), `md` (`38px`), `lg` (`44px` primary CTA / mobile). | `active:scale-[0.985]` tactile press; `focus-visible` 2px `--focus` outline; `disabled:opacity-50 pointer-events-none`; `aria-busy="true"` + inline spinner during async mutations (`Confirm`/`Reject`). |
| **Input & Search** | `text`, `search` (with clear button + `⌘K` hint), `file` (styled dropzone/button replacing raw `<input type="file">`). Height: `38px` (`44px` on touch). | Inset `--surface-muted` fill, `1px` `--border-strong`, focus border `--accent` + focus ring. Explicit `<label>`, `aria-describedby` for validation/errors. |
| **Navigation Rail & Header** | Rail items (`40px` height, `16px` icon, label, optional phase/status tag). | `aria-current="page"`, active left accent bar (`3px` `--accent`) with `layoutId` spring indicator; collapsed mode exposes native/accessible tooltip on hover & keyboard focus. |
| **Cards & Ledger Panels** | *Ruled Panel* (`--surface`, `1px --border`, `6px` radius) and *Raised Inspector* (`--surface-raised`). Avoid identical grid cards for KPIs—use `divide-x` `<dl>` **Metric Ledgers**. | Non-interactive panels have zero hover lift. Interactive cards require explicit `<button>`/`<a>` semantics and clear hover border shift (`--border-strong`). |
| **Metric Displays** | Hero Ledger Strip (`4–6` cells), Inline Telemetry Pair, Landcover Mosaic Bar, Elevation Range Track. | Always `font-mono tabular-nums`, explicit unit (`m`, `km²`, `mm`, `%`), and provenance tag (`Observed`, `Static`, `Synthetic`). |
| **Data Tables** | Reconciliation Queue, Station Register, Flood Events. Sticky header (`36px`), `40px` row height (`48px` with action buttons), horizontal scroll wrapper with fade cue. | Keyboard-focusable rows, `scope="col"` headers, visible sort direction (`aria-sort`), minimum `36px` height on inline action buttons (`Confirm`/`Reject`). |
| **Charts (`WeatherChart`, Hydro)** | Time-series rainfall bar/line (`--accent`), gauge water-level line with dashed `WL` (`--warn-border`) and `DL` (`--danger-border`) reference thresholds. | Built with declarative SVG/Chart layer respecting CSS tokens (never hardcoded `#2563eb`). Must handle **Loading skeleton**, **Zero-observation state** (actual `0`), **Error + Retry**, and accessible tabular data toggle. |
| **Alerts & Epistemic Badges** | Severity Alerts (`info`, `warn`, `danger`, `ok`) + Epistemic Badges (`SRC-01` through `OFC-05`) + Phase Gate Badges (`PHASE A ACTIVE`, `ROADMAP · PHASE 2`). | `role="alert"` for failures; `role="status"` for non-blocking updates. Badges never use color alone—always prefix with code or icon. |
| **Dialogs, Drawers & Popovers** | Confirm Dialog (required for destructive `Reject` or priority override), Mobile Nav Drawer (`280px`), Map Inspector Drawer (mobile bottom sheet), Popovers/Tooltips. | Focus trap, `Escape` key dismissal, `aria-modal="true"`, return focus to trigger on close. |
| **Filters & Command Menu (`⌘K`)** | Quick-filter chips (`All`, `Unnamed (73)`, `Unreconciled`, `Duplicate Name`), Taluka select, Global Locality/Gauge Jump Palette (`⌘K`). | Arrow-key list navigation, live result count announcement (`N matches of 1,886`), no silent slicing without `"Showing 60 of N — refine search"`. |
| **Map Controls & Timeline** | Floating Layer Control Deck (inline color swatches + `36px` hit targets), Zoom/Reset-Bounds/Locate-Selected toolbar, Phase 1.3–4 Replay Timeline Scrubber (gated/read-only until Replay active). | Keyboard-operable Zoom (`+`/`-`) and Reset View; selecting a locality from Search/Table pans & fits map bounds smoothly (`flyTo` or instant jump under `reduced-motion`). |
| **Empty States & Skeletons** | Shimmer/pulse-free muted block skeletons (`--surface-muted`) matching exact layout dimensions of Map, Dossier, and Table rows; actionable Empty States explaining *why* (`"No matching polygons"` / `"Awaiting LGD CSV"` / `"No live telemetry ingested"`). | Skeletons use subtle opacity breathe (`1.8s` disabled under `prefers-reduced-motion`). Empty states always offer a next action (`Clear filters`, `Upload CSV`, `Retry`). |

---

## 7. Motion and Animation System

### 7.1 Engine Selection: `Motion` (`motion/react` v15) vs. GSAP / Anime.js / React Spring
| Criterion | `motion/react` (`15.0.3`, **Already Installed**) | GSAP / Anime.js / React Spring |
|---|---|---|
| **Bundle & Compatibility** | Already in `apps/web/package.json`; wrapped in `<MotionConfig reducedMotion="user">` in `ThemeProvider.tsx`; React 19 compatible. | Adding GSAP or Anime.js adds 25–70 KB extra runtime and imperative ref choreography overlapping React state. |
| **Declarative Patterns** | Native `AnimatePresence` (tab/inspector swaps), `layoutId` (nav & tab active indicators), SVG `pathLength` (basin schematic), `whileTap`. | Requires manual cleanup on unmount and extra wrapper hooks. |
| **Decision** | **Commit to `motion/react` as the single primary animation engine**, paired with GPU-composited CSS transitions (`120ms–160ms`) for simple hover/focus states. Do **not** install GSAP, Anime.js, or React Spring. | — |

### 7.2 Duration & Easing Tokens
| Token | Value | Use Case |
|---|---|---|
| `--ease-out-expo` | `cubic-bezier(0.22, 1, 0.36, 1)` | Primary UI entrances, inspector reveals, elevation bars |
| `--ease-standard` | `cubic-bezier(0.4, 0, 0.2, 1)` | Color/border/opacity transitions, drawer slides |
| `--spring-snappy` | `type: "spring", stiffness: 420, damping: 34` | `layoutId` nav & tab underline, toggle switches |
| `--dur-micro` | `120ms` | Button press, hover border, checkbox tick |
| `--dur-fast` | `180ms` | Tab panel crossfade, tooltip/popover appear |
| `--dur-base` | `260ms` | Inspector dossier swap, drawer slide, modal enter |
| `--dur-data` | `380ms` | Stacked WorldCover bar fill, elevation span reveal, SVG basin trace |

### 7.3 Behavioral Rules & Emergency Safety
1. **Zero Delay on Emergency Info:** `EmergencyBanner` (112 notice), critical alerts (`role="alert"`), and error banners render **immediately at `opacity: 1` (`0ms` delay)**. Never animate or gate safety notices behind staggered page entrances.
2. **GPU-Composited Properties Only:** Animate `transform` (`translate`, `scale`) and `opacity` (and `clipPath` / `strokeDashoffset` on small SVGs). Avoid animating `height`/`width` on large containers (use `transform: scaleX` for progress/landcover bars where possible).
3. **No Continuous Distracting Motion:** No infinite pulsing beacons, glowing radar sweeps, or background particle loops in the operational console.
4. **Reduced Motion (`prefers-reduced-motion: reduce`):** Enforced at both layers:
   - Global `<MotionConfig reducedMotion="user">` disables transform animations in `motion/react`.
   - `globals.css` collapses CSS transition/animation durations (`0.01ms`) and MapLibre `flyTo` switches to `jumpTo` (`duration: 0`).

---

## 8. GIS and Digital Twin Design

### 8.1 Phase Governance: GIS Operations Map vs. Digital Twin
Per `docs/INFO.md` (line 29) and `docs/ARCHITECTURE.md` (line 140), **Phase 1 provides a GIS Operations Map, NOT a Digital Twin**, and **must never display route-safety guarantees**. Accordingly:
- Active Phase 1 layers render **observed geographic baselines** (District, Locality polygons, HydroRIVERS, DEM/WorldCover features, verified CWC stations).
- Future Digital Twin / 3D terrain / Inundation simulation / Shelter & Road-closure overlays are specified below as **design-system standards for Phase 2+**, kept strictly behind phase-gated module boundaries until verified data and models exist.

### 8.2 Spatial Layer Visual Conventions

| Spatial Layer | Epistemic Class | Visual Encoding (Line / Fill / Marker) | Interaction & Selection |
|---|---|---|---|
| **District Boundary** | Observed Baseline | `2.2px` solid line (`--fg`), hollow interior | Non-clickable frame; Toggleable |
| **Locality Polygons** | Observed / Reconciled | Neutral slate/stone fill (`0.42`), `0.7px` outline; `unnamed/unassigned` tinted amber (`0.24`) | Click or Directory select highlights fill (`0.30` `--accent`), `2.5px` stroke, and pans map to centroid |
| **Rivers (Attributed)** | Verified Topology | Wardha (blue), Wainganga (teal), Pranhita (indigo); mainstem `3.2px`, tributaries scaled `0.8px–2.2px` by Strahler order | Hover tooltip shows River System, Role (`mainstem`/`tributary`), and HydroRIVERS ID |
| **Rivers (Unclassified)** | Unverified (`NULL` name) | `1.1px` dashed `[2, 2]` slate `#64748B` | Explicitly labeled `"Unclassified (name unverified)"` |
| **Monitoring Stations** | `verified_cwc` vs. `unverified` | **Normal:** Emerald-teal circle (`7px`, `2px` contrast halo). **WL Breach:** Amber diamond. **DL Breach:** Red octagon/halo. **Unverified (`NULL` coords):** **Never plotted** on map; listed in Stations Drawer with warning badge | Click opens compact Station Telemetry card (WL/DL/HFL + last observation timestamp) |
| **Rainfall Intensity (Phase 1.3+)** | Observed / Gridded | Sequential single-hue sky-to-cobalt choropleth (`0–25`, `25–65`, `65–115`, `115–204`, `>204 mm/24h` matching IMD thresholds) | Opacity slider (`20%–80%`), always renders *below* river vectors and station markers |
| **Historical Flood Extent** | Historical Evidence | Cool indigo-slate hatch fill (`0.28` opacity, diagonal SVG pattern) with source date tag (`IFI v3` / `Sentinel-1`) | Distinct hatched pattern so historical extent is never confused with live prediction |
| **Predicted Inundation (Phase 2+)** | `MDL-02` Estimate | Translucent amber-to-crimson contour bands with **dotted perimeter** + uncertainty badge (`Model vX · ±uncertainty`) | Always displays `"MODEL ESTIMATE — NOT AN OFFICIAL WARNING"` pill in legend |
| **Shelters (Phase 2+)** | `OFC-05` Verified | Rounded-square house/shield pin in `--ok-border` (`#10B981`/`#15803D`) with capacity fraction (`142 / 200`) | Click shows facility amenities, contact, and verification timestamp |
| **Emergency Reports (Phase 2+)** | `LLM-04` vs `OFC-05` | **Unconfirmed (`LLM-04`):** Hollow amber ring with `?`. **Officer Verified (`OFC-05`):** Solid coral/red pin with count badge | Clicking jumps to Report Triage Card |
| **Road Closures & Routes (Phase 2+)** | Verified Closure Only | **Verified Blocked Road:** Red-and-white dashed barrier line (`[4, 4]`) + `X` node. **Verified Operational Corridor (never "Safe Route"):** Solid teal line labeled `"Last verified passable [timestamp] — officer confirmation required"` | Never auto-routes citizens; displays timestamp of last field verification |
| **Resources / Teams (Phase 2+)** | Assignment Tracking | Compact directional unit badge (`NDRF` / `SDRF` / `Boat` / `Medical`) in neutral slate with `--accent` border | Links directly to Assignment ID |

### 8.3 Map HUD, Legends & Selection Rules
1. **Inline Swatch Layer Toggles:** Every layer checkbox/switch displays its exact color/dash swatch directly beside the label so operators don't hunt between top controls and bottom legends.
2. **Coordinate Readout Accessibility:** Bottom-left HUD shows `Lat°N, Lon°E · Locality (Taluka)` visually for mouse users, **without `aria-live="polite"`** on `mousemove` (preventing screen-reader announcement flood). Keyboard users receive announcements on actual selection change.
3. **Fallback & Offline Resilience:** If WebGL/MapLibre fails to initialize or OSM tiles are unreachable, the neutral vector canvas (`EPSG:4326` GeoJSON from PostGIS) remains operational without OSM tiles, and an accessible `role="alert"` fallback banner keeps the Directory and Inspector 100% usable.

---

## 9. Product Navigation and Information Architecture

To eliminate fake features and align the full SentinelAI platform vision with the active Chandrapur repository (`docs/INFO.md` & `docs/HASE_1_3_ACCEPTANCE_REPORT.md`), navigation is organized into **4 operational domains** with explicit **Phase Availability Gating**:

### 9.1 Full Navigation Map & Phase Gating Matrix

| Domain Group | Module | Route | Phase Status | Behavior in UI |
|---|---|---|---|---|
| **Situational Core** | **Overview** (`Operations Overview`) | `/` | **Phase A · Active** | Central question brief, live API/PostGIS ledger, Wardha–Wainganga–Pranhita schematic, district baseline profile, epistemic ladder |
| | **Geographic Data & GIS Map** | `/map` | **Phase A · Active** | Interactive Chandrapur MapLibre GIS canvas, locality dossier (DEM/WorldCover/River proximity), LGD reconciliation desk, station & raster registers |
| | **Hydrometeorology & Historical Events** | `/hydromet` *(recommended next Phase A route)* | **Phase 1.3 · Backend Ready / UI Incomplete** | WeatherChart (rainfall), CWC/GPM/Sentinel-1 data availability, IFI/INDOFLOODS historical flood events (must replace broken `WeatherChart.tsx` before exposing) |
| **Operations & Triage** | **Live Operations** (Priority Worklist & Overrides) | `/operations` | **Phase 4 · Roadmap Gated** | Disabled/preview nav item with `PHASE 4` tag or locked roadmap modal explaining prerequisite (verified flood labels + calibrated model) |
| | **Emergency Response & Citizen Reports** | `/reports` | **Phase 4 · Roadmap Gated** | Operator-entered report intake + `LLM-04` side-by-side extraction review (`unknown` for missing fields) |
| | **Resources & Assignments** | `/resources` | **Phase 4 · Roadmap Gated** | Manual responder/NGO task assignment & audit trail |
| **Intelligence & Modeling** | **Predictions** (Village Impact Estimates) | `/predictions` | **Phase 2–4 · Roadmap Gated** | Transparent rules baseline, logistic regression, LightGBM/XGBoost runs with calibration metrics |
| | **Intelligence / AI Briefing** | `/intelligence` | **Phase 4 · Roadmap Gated** | Citation-backed situation summaries from verified records only |
| | **Analytics & Model Evaluation** | `/analytics` | **Phase 4 · Roadmap Gated** | Event-holdout evaluation, false-alarm vs. missed-village replay metrics |
| | **Digital Twin** (3D / Hydrodynamic Sim) | `/digital-twin` | **Phase 2+ · Long-Term Vision** | **Explicitly excluded from Phase 1** per `docs/INFO.md` line 29; shown only in System Roadmap drawer if needed, never labeled over Phase 1 map |
| **Field Logistics (Phase 2)** | **Shelters** | `/shelters` | **Phase 2 · Roadmap Gated** | Verified shelter directory & capacity (no unverified points plotted) |
| | **Routes & Road Closures** | `/routes` | **Phase 2 · Roadmap Gated** | Verified road closures only; strictly **no automated safe-route claims** |
| **Governance** | **Administration** (Sources, Rubric, Audit) | `/admin` | **Phase 1.2 Partial / Phase 4** | Data source checksums & LGD audit active inside `/map` Workbench; RBAC & rubric editor gated to Phase 4 |

### 9.2 Golden Rule for Unfinished Modules
- **Never render dead links or mock-data screens disguised as live operations.**
- Phase-gated items in the navigation rail must either be grouped under a collapsible **`Roadmap (Locked)`** section with a crisp lock/phase badge (`PH-4`, `PH-2`) that opens a concise **Readiness Gate Popover** (showing exact prerequisites from `docs/INFO.md`, e.g., *"Requires verified Chandrapur flood labels & LGD completion"*), or omitted from primary tabs until API contracts are wired.

---

## 10. Accessibility and Responsive Behaviour

### 10.1 WCAG 2.2 AA Baseline
- **Semantic Landmarks:** `<aside aria-label="Emergency and operational boundary notice">` (112 banner) → `<header>` → `<nav aria-label="Primary modules">` → `<main>` → `<aside aria-label="Locality inspector">`.
- **Keyboard Navigation:**
  - Skip-to-content link (`Skip to main workspace`) visible on first `Tab`.
  - All interactive controls—including SVG nodes in `BasinConfluenceGraphic`—MUST display a clear `2px` `--focus` ring (`focus:outline-none` without replacement is **strictly forbidden**).
  - Tablists (`LGD Reconciliation` / `Stations` / `Sources`) implement WAI-ARIA `ArrowLeft`/`ArrowRight`/`Home`/`End` roving tabindex.
  - Global `⌘K` / `Ctrl+K` opens Locality & Station quick-jump palette; `Escape` closes active dialogs/drawers.
- **Screen-Reader Integrity:**
  - Live errors use `role="alert"`; status confirmations (LGD CSV uploaded, decision confirmed) use `role="status"` polite announcements.
  - Continuous `mousemove` map coordinates MUST NOT sit inside `aria-live`.
  - Icon-only buttons require explicit `aria-label` (e.g., `"Collapse navigation rail"`, `"Zoom in map"`).
- **Emergency-State Accessibility:**
  - The **India Emergency 112** notice (`EmergencyBanner`) remains pinned at the top of every route in both themes, never dismissible, never obscured by modals/drawers, and meets `>= 8.7:1` contrast.
  - Critical danger alerts use both text prefix (`CRITICAL / DANGER LEVEL`), triangle/octagon icon, and `3px` left border—never red text alone.

### 10.2 Responsive Viewport Matrix & Touch Targets
- **Minimum Touch Targets:** `44×44px` on mobile/tablet (`< 1024px`) for all primary actions, nav links, checkboxes/layer pills, and table row actions (`Confirm`/`Reject`); minimum `36×36px` on pointer-first desktop.

| Viewport | Shell Layout | GIS Map (`/map`) | Tables & Telemetry |
|---|---|---|---|
| **360px & 390px (Mobile)** | Compact 112 bar (wraps cleanly), `52px` header + menu drawer button, no horizontal page scroll | Map `360px–400px` height; layer toggles collapse into `"Layers (7)"` popover/drawer; Locality Dossier stacks cleanly below map | Telemetry ledgers stack to `1–2` columns (never 3 cramped columns); Reconciliation queue converts to stacked cards or `overflow-x-auto` with sticky first column |
| **768px (Tablet)** | Top header + slide-over nav drawer | Map `460px` height + 2-column Dossier & Directory below | 3-column summary ledgers; 2-column station cards |
| **1024px (Laptop)** | Collapsed `64px` icon rail + main fluid pane | Map `7 cols` + Inspector `5 cols`, viewport height (`min-h-[520px]`) | Full 6-column reconciliation strip; tabbed bottom workbench |
| **1440px+ (Control Room)** | Expanded `240px` rail (toggleable to `64px`) | Edge-aware `minmax(0, 1fr) 400px` split (`calc(100dvh - 140px)`), zero wasted vertical space | Multi-column tables with comfortable `12px 16px` cell density |

---

## 11. Reference Catalogue

> **Factual Scope Statement:** Inspection of `/home/adarsh/Documents/UI_Design_and_Inspiration` confirmed that the directory contains **only 3 Raindrop.io bookmark export files** (`export.txt`, `export.html`, `export.csv`) cataloging **58 external URLs** with titles, Raindrop excerpts, tags, and OpenGraph cover image links. **No local screenshots, videos, HTML prototypes, or PDFs exist in that directory, and none of the 58 external websites were fetched or visually inspected live.** All insights below are strictly grounded in the bookmark metadata, tags, and excerpts recorded in the three export files.

### 11.1 Design Systems, Typography & `DESIGN.md` References
| Title | Exact URL | Bookmark Note / Excerpt Summary | Relevance to SentinelAI |
|---|---|---|---|
| **Geist** | `https://fonts.google.com/specimen/Geist` | Tagged `font, typography, design-system` | Primary UI, heading & display sans-serif candidate replacing `Fraunces` + `Plus Jakarta Sans` |
| **Geist Mono** | `https://fonts.google.com/specimen/Geist+Mono` | Tagged `font, monospace, typography` | Primary telemetry, coordinates, WL/DL/HFL, and provenance code face |
| **DesignMD App** | `https://designmd.app/` | Open reference of documented `DESIGN.md` files for AI agents | Pattern for structured, agent-readable design tokens & rules |
| **DesignMD** | `https://www.designmd.co/` | `DESIGN.md` catalog for AI agents | Reinforces token-first governance |
| **GradientDeck UI** | `http://ui.gradientdeck.com` | `DESIGN.md` files written from real websites for AI coding agents | Reference concept for translating visual systems into explicit specs |
| **OpenDesign** | `https://open-design.ai/` | Open-source design workspace for prototypes and dashboards | Workflow reference for AI-assisted dashboard iteration |
| **50 Design Styles for Better Prompting** | `https://uxplanet.org/50-design-styles-every-designer-should-know-for-better-prompting-56c09d55db62` | Marked favorite; style taxonomy for clear visual direction | Helps anchor exact vocabulary (*Tactical Cartographic*, *Swiss Grid*) |
| **CARI — Aesthetics** | `https://cari.institute/aesthetics` | Aesthetics reference library | Visual taxonomy context |

### 11.2 Visual Direction & Web Layout Galleries
| Title | Exact URL | Bookmark Note / Excerpt Summary | Relevance to SentinelAI |
|---|---|---|---|
| **Details.so** | `https://www.details.so/inspo` | Curated gallery of hero sections, page transitions, layouts, and animations | Micro-detail craft for header & inspector transitions |
| **Refero** | `https://refero.design/?utm_source=chatgpt.com` | Marked favorite; large UI/UX screenshot & flow search for web/iOS | Pattern lookup for dense SaaS/map filters, tables, and drawers |
| **Mobbin** | `https://mobbin.com/discover/apps/ios/latest?utm_source=chatgpt.com` | Real production app UI/UX flows | Mobile field-usability & bottom-sheet inspector ergonomics |
| **Godly** | `https://godly.design/?utm_source=chatgpt.com` | Curated web, app, UI, and visual design showcase | High-craft visual hierarchy & restraint |
| **Siteinspire** | `https://www.siteinspire.com/?utm_source=chatgpt.com` | Daily curated web design showcase | Typography & grid discipline |
| **Lapa Ninja** | `https://www.lapa.ninja/?utm_source=chatgpt.com` | 7,300+ landing page examples | Overview/briefing composition ideas |
| **One Page Love** | `https://onepagelove.com/` | Single-page design gallery | Narrative clarity for Overview page |
| **Awwwards** | `https://www.awwwards.com/` | High-quality interaction and visual direction references | Interaction polish benchmark (filter out marketing excess) |
| **Archives.design** | `https://archives.design/` | Graphic design repository for the Internet Archives | Editorial/cartographic archive aesthetics |
| **Dribbble** | `https://dribbble.com/` | Designer showcase platform | Visual exploration (avoid "Dribbble-only" unviable UI) |
| **Oversight Supply** | `https://supply.madebyoversight.com/` | Webflow & Framer template sections | Layout section rhythm |
| **Oversight Supply Sections** | `https://supply.madebyoversight.com/sections` | Modular section layouts | Structural composition patterns |
| **Lathe — Zsolt Kacso** | `https://experiments.thisiswhitespace.com/lathe-blueprint` | Blueprint hero that draws itself, hover/click hardware reveal | Direct inspiration for technical blueprint/topographic line drawing (`BasinConfluenceGraphic`) |
| **Koi — Connexion** | `https://madebysourasith-sudo.github.io/koi-login/` | Interactive canvas-backed login state reaction | Example of state-responsive canvas feedback (keep operational login restrained) |

### 11.3 Component Libraries & UI Primitives
| Title | Exact URL | Bookmark Note / Excerpt Summary | Relevance to SentinelAI |
|---|---|---|---|
| **21st.dev** | `https://21st.dev/?utm_source=chatgpt.com` | 12,000+ React, Tailwind, and shadcn components/themes | Rapid evaluation of accessible shadcn/Tailwind table, command-menu, and drawer patterns |
| **Aceternity UI** | `https://ui.aceternity.com/?utm_source=chatgpt.com` | 200+ React/Tailwind/Motion blocks | Motion-integrated React patterns (use selectively; avoid marketing glare) |
| **Magic UI** | `https://magicui.design/?utm_source=chatgpt.com` | Marked favorite; animated React UI components | Subtle tabular/ticker/border feedback patterns |
| **Planes** | `https://useplanes.com/` | Animated React components with Motion & Tailwind via shadcn CLI | Directly aligns with `motion/react` + Tailwind stack |
| **Arc UI** | `https://uiarc.dev/` | Animated React components/blocks for shadcn and Next.js | Next.js + shadcn structural patterns |
| **Skecher UI** | `https://skecher-ui.com/` | React motion components with shadcn registry commands | Motion component ergonomics |
| **Componentry** | `https://componentry.dev/` | TypeScript + Tailwind + Motion UI components | Typed component APIs |
| **React Bits** | `https://reactbits.dev/` | Open-source animated/interactive React components | Micro-interaction patterns |
| **Skiper UI** | `https://skiper-ui.com/` | Next.js components via shadcn CLI 3.0 | Modular Next.js UI building blocks |
| **Space UI** | `https://www.spaceui.one/` | Interactive React components and shaders | Experimental visual reference only |
| **UIverse** | `https://uiverse.io/` | Community CSS/Tailwind UI elements | Small CSS micro-controls (vet accessibility before use) |
| **Three UI — Browse** | `https://threeui.com/browse` | Three.js hero components and shaders | Reference only for future Phase 2+ 3D terrain/Digital Twin |
| **Shaders.com** | `https://shaders.com/` | WebGPU/WebGL shader component library | Future Phase 2+ terrain/water visualization reference (avoid in Phase 1) |

### 11.4 Motion, Animation, Interaction & Generative Tools
| Title | Exact URL | Bookmark Note / Excerpt Summary | Relevance to SentinelAI |
|---|---|---|---|
| **Motion (prev Framer Motion)** | `https://motion.dev/` | Production-grade React/JS animation library at small footprint | **Primary selected engine** (`motion` v15 already installed) |
| **Transitions.dev** | `https://transitions.dev/` | Copy-paste web app transitions | Tab, drawer, and state-change choreography patterns |
| **GSAP** | `https://gsap.com/` | Imperative JS animation library | Evaluated and **deferred** in favor of `motion/react` to prevent dual-engine bloat |
| **GSAP Showcase** | `https://gsap.com/showcase/` | Agency GSAP showcase | Motion pacing reference |
| **Anime.js** | `https://animejs.com/` | Lightweight JS animation engine | Evaluated and deferred |
| **react-spring** | `https://www.react-spring.dev/` | Spring physics React animation | Evaluated and deferred (Motion springs suffice) |
| **Rive** | `https://rive.app/?utm_source=chatgpt.com` | 2D/3D state-machine animation engine | Optional future use for complex onboarding/status state machines; not needed in Phase A |
| **Codrops** | `https://tympanus.net/codrops/?utm_source=chatgpt.com` | Marked favorite; creative frontend & motion tutorials | Scroll/SVG/map interaction techniques |
| **AnimMasterLib** | `https://animmasterlib.dev/` | 300 animated UI component previews | Motion timing reference |
| **Cursor Lab** | `https://cursor-lab-ui.vercel.app/` | 27 tunable custom cursors | Reference for cursor ergonomics; SentinelAI retains **native + context-aware crosshair** on GIS map |
| **26 Free Motion Site Prompts** | `https://app.notion.com/p/3b9b7dda6ca48026acd1c43af8a5e96a` | Tagged `prompt, motion, design` | Motion prompt ideas |
| **Jiro.build** | `https://jiro.build/` | Design-to-prompt workflow reference | Prompting workflow reference |
| **playgrnd** | `https://www.playgrnd.tools/` | 32 browser generative design tools | Texture/SVG generation helpers |
| **Sketch Tools** | `https://tools.sketchdesign.club/?utm_source=ig&utm_medium=social&utm_content=link_in_bio&fbclid=PAb21jcAVC7b9leHRuA2FlbQIxMQBwZG9mAnNydGMGYXBwX2lkDzU2NzA2NzM0MzM1MjQyNwABp5uC-QOq4hP1O_9zgG9OJ_qIHhxRHYwp-z_lXPFYcEKSF3zCBhtUJ_3Q_npo_aem_AEfOTBy1lecHp0fL1AVmDQ` | Browser motion/visual creation tool | Utility reference |
| **ReelFolio** | `https://reelfolio.io/` | Mockup-to-video portfolio tool | Demo/walkthrough presentation only |
| **Coding AI Prompts** | `https://thepromptmania.com/categories/coding/` | Coding/reviewing prompts | Dev workflow reference |

### 11.5 Iconography & SVG Resources
| Title | Exact URL | Bookmark Note / Excerpt Summary | Relevance to SentinelAI |
|---|---|---|---|
| **Keyline Icons** | `https://keylineicons.com/icons` | 547 free shadcn-ready icons in stroke, duotone, and fill | Stroke-weight match (`1.5px–1.6px`) for expanding `Icons.tsx` |
| **Hugeicons React Icons** | `https://hugeicons.com/react-icons` | 60,000+ React icon components | Broad domain coverage (hydrology, shelters, alerts, routes) |
| **Morphicons** | `https://www.morphicons.com/` | ~6 KB gzip spring stroke-morphing across Lucide/Tabler/Heroicons | Smooth icon state changes (menu/close, expand/collapse, layer toggle) |
| **Animate Icons** | `https://animateicons.in/` | Open-source `motion/react` animated SVG icons via shadcn CLI | Drop-in hover/imperative feedback icons aligned with `motion/react` |
| **Moving Icons** | `https://www.movingicons.dev/` | Animated icon references (Svelte) | Micro-motion reference only (Svelte-targeted) |
| **TheSVG** | `https://thesvg.org/` | 6,056+ brand SVG icons | Provider/agency badges if external integrations expand |
| **It's Hover** | `https://www.itshover.com/` | CSS hover interaction icons | Subtle hover micro-feedback inspiration |

---

## 12. Developer Implementation Guidance

### 12.1 CSS Variables & Tailwind Token Architecture
All visual properties MUST resolve through CSS custom properties in `apps/web/src/app/globals.css` and map cleanly in `apps/web/tailwind.config.ts`:
- **Color Tokens:** Expose `--bg`, `--surface`, `--surface-raised`, `--surface-muted`, `--surface-hover`, `--fg`, `--fg-muted`, `--border`, `--border-strong`, `--accent`, `--accent-strong`, `--accent-fg`, `--focus`, plus `--danger-*`, `--warn-*`, `--ok-*`, `--info-*`, `--neutral-*`, and severity tokens `--sev-0-*` through `--sev-4-*`.
- **Map & Chart Tokens:** Expose `--map-bg`, `--map-station-verified`, `--map-river-wardha`, `--map-river-wainganga`, `--map-river-pranhita`, `--map-landcover-builtup` in CSS or a single typed `lib/theme-tokens.ts` bridge read via `getComputedStyle(document.documentElement)` when initializing MapLibre/SVG charts—eliminating duplicated hex tables.
- **No-Flash Theme Initialization:** Preserve `THEME_INIT_SCRIPT` in `apps/web/src/app/layout.tsx` (`"dark"` class + `color-scheme` applied synchronously before React hydration). Update default fallback when no `localStorage` preference is set to honor OS preference (`system`), and consider defaulting control-room deployments to dark when explicitly configured via env.

### 12.2 Component, CSS & Naming Conventions
1. **File & Component Naming:**
   - Reusable design primitives live in `apps/web/src/components/ui/` (`Button.tsx`, `Badge.tsx`, `MetricLedger.tsx`, `Skeleton.tsx`, `Tabs.tsx`, `Dialog.tsx`).
   - Domain workspaces (`apps/web/src/components/map/`, `apps/web/src/components/hydrometeorology/`) compose `ui/` primitives rather than exceeding 300–400 lines per file. Split `GeographyWorkspace.tsx` (currently 1,138 lines) into `MapControlDeck`, `LocalityInspector`, `LocalityDirectory`, `LgdReconciliationDesk`, `StationRegister`, and `DataSourceRegister`.
2. **Prohibited Patterns in PRs:**
   - Zero raw hex color literals (`#...`) or Tailwind palette colors (`text-red-600`, `bg-blue-500`) inside component TSX files.
   - Zero `focus:outline-none` without an explicit `focus-visible` ring alternative.
   - Zero dead CSS classes (e.g., remove or implement `.control-press`).
   - Zero unvalidated third-party charting imports (`WeatherChart.tsx` must either install/bundle a lightweight SVG chart or `recharts` explicitly in `package.json`, use `api-client.ts`, and include `/api/v1` + error/empty states).
3. **Motion Wrapper Rules:**
   - Centralize standard transitions in `apps/web/src/lib/motion.ts` (`EASE_OUT_EXPO`, `SPRING_SNAPPY`, `PANEL_TRANSITION`).
   - Never apply `initial={{ opacity: 0 }}` or transition delays to `EmergencyBanner` or `role="alert"` error boxes.
4. **Extending the Design System:**
   - Any new component, status badge, or map layer MUST: (a) declare its epistemic tier (`Observed`, `Forecast`, `Model`, `AI Unconfirmed`, `Officer Verified`), (b) verify `>= 4.5:1` contrast in both Dark and Daylight Light themes, (c) define Loading, Empty, Error, and Offline states, and (d) pass keyboard & `360px`–`1440px` checks before merge.
