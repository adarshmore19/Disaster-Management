# SentinelAI — Dependency & Architecture Map (Checkpoint 1 Deliverable)

> **Status:** `COMPLETED` — Checkpoint 1 Repository & Roadmap Audit  
> **Generated:** 2026-12-30  
> **Purpose:** Authoritative reference for current tech stack, data flows, module boundaries, and Rust integration vectors before Checkpoint 2 Multi-Agent Architecture Review.

---

## 1. Technology Stack Overview

### 1.1 Backend (apps/api)

| Layer | Technology | Version | Role |
|-------|------------|---------|------|
| **Runtime** | Python | 3.12.14 (uv-managed) | Primary backend language |
| **Web Framework** | FastAPI | 0.115+ | REST API, OpenAPI schema generation |
| **ORM** | SQLAlchemy | 2.0.35+ | Sync ORM with 2.0-style queries |
| **Database Driver** | psycopg | 3.2+ (binary) | PostgreSQL driver, sync only |
| **Database** | PostgreSQL | 16.4 | Primary data store |
| **Spatial Extension** | PostGIS | 3.4 | Geometry types, GiST indexes, spatial queries |
| **Migration** | Alembic | 1.14+ | Schema versioning |
| **Geospatial** | GeoPandas | 1.0.1+ | Vector data processing |
| | Shapely | 2.0+ | Geometry operations |
| | Rasterio | 1.4+ | Raster data processing |
| | PyProj | 3.7+ | CRS transformations |
| **Validation** | Pydantic | 2.9+ | Request/response models |
| **Settings** | Pydantic-Settings | 2.6+ | Configuration management |
| **HTTP Client** | httpx | 0.27+ | External API calls (sync) |
| **Data Processing** | NumPy | 2.0+ | Numerical arrays |
| | Pandas | 2.2+ | DataFrames |
| **Testing** | pytest | 8.3+ | Unit + integration tests |
| **Linting** | Ruff | 0.8+ | Fast Python linter |
| **Type Checking** | mypy | 1.13+ | Strict mode with pydantic plugin |

### 1.2 Frontend (apps/web)

| Layer | Technology | Version | Role |
|-------|------------|---------|------|
| **Framework** | Next.js | 15.3.3 (App Router) | React framework with RSC |
| **React** | React | 19.1.0 | UI library |
| **Language** | TypeScript | 5.8.3 (strict) | Type-safe frontend |
| **Styling** | Tailwind CSS | 3.4.17 | Utility-first CSS |
| **Animation** | motion/react | 15.0.3 | Declarative animations |
| **Mapping** | maplibre-gl | 6.23.1 | WebGL vector map rendering |
| **Validation** | Zod | 3.25.0 | Runtime schema validation |
| **Fonts** | geist | 1.10.0 | Self-hosted Geist + Geist Mono |
| **Testing** | Vitest | 3.1.4 | Unit/component tests |
| | Testing Library | 16.3.0 | React component testing |
| | jsdom | 26.1.0 | DOM simulation |
| **Linting** | ESLint | 9.27.0 | TypeScript/React linting |
| **Build** | pnpm | Workspace | Package manager |

### 1.3 Shared Contracts (packages/shared-types)

| Package | Purpose |
|---------|---------|
| `@flood-console/shared-types` | TypeScript interfaces for API contracts, GeoJSON geometries, hydrometeorology responses |

### 1.4 Infrastructure

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Container** | Docker Compose | Local dev: PostgreSQL + PostGIS |
| **CI/CD** | GitHub Actions | Backend & Frontend workflows |
| **Database Init** | init-postgis.sql | PostGIS extension setup |

---

## 2. Repository Structure Map

```
Disaster-Management/
├── design.md                      # Authoritative SentinelAI design system
├── README.md
├── docker-compose.yml
├── pnpm-workspace.yaml
├── .env / .env.example
├── .github/workflows/
│   ├── backend-ci.yml
│   └── frontend-ci.yml
├── apps/
│   ├── api/                       # FastAPI Backend
│   │   ├── pyproject.toml
│   │   ├── uv.lock
│   │   ├── alembic.ini
│   │   ├── migrations/
│   │   │   ├── env.py
│   │   │   └── versions/
│   │   │       ├── 0001_enable_postgis.py
│   │   │       ├── 0002_chandrapur_gis_foundation.py
│   │   │       ├── 0003_quality_features_attribution.py
│   │   │       └── 0004_hydrometeorology_foundation.py
│   │   ├── app/
│   │   │   ├── main.py                    # FastAPI app factory, middleware, lifespan
│   │   │   ├── core/
│   │   │   │   ├── config.py              # Pydantic Settings
│   │   │   │   ├── logging.py
│   │   │   │   └── errors.py
│   │   │   ├── db/
│   │   │   │   ├── base.py                # DeclarativeBase
│   │   │   │   └── session.py             # DatabaseManager, sync Session
│   │   │   ├── models/
│   │   │   │   ├── __init__.py            # Exports all models
│   │   │   │   ├── data_source.py         # DataSource (immutable provenance)
│   │   │   │   ├── geography.py           # District, Taluka, Locality, RiverSegment, Station, Raster
│   │   │   │   └── hydrometeorology.py    # WeatherObs, HydroObs, FloodEvent, SatelliteScene
│   │   │   ├── schemas/
│   │   │   │   ├── system.py
│   │   │   │   ├── geography.py
│   │   │   │   └── hydrometeorology.py
│   │   │   ├── services/
│   │   │   │   └── health.py
│   │   │   ├── api/v1/
│   │   │   │   ├── router.py              # Main API router
│   │   │   │   ├── system.py              # /health, /ready
│   │   │   │   ├── geography.py           # /geography/*
│   │   │   │   └── hydrometeorology.py    # /hydrometeorology/*
│   │   │   └── modules/
│   │   │       ├── geography/             # GIS ingestion, queries, reconciliation
│   │   │       ├── hydrometeorology/      # Rainfall, gauge, flood, satellite ingest
│   │   │       ├── forecasts/             # (stub) Future forecast ingestion
│   │   │       ├── flood_impact/          # (stub) Future impact modeling
│   │   │       ├── priority_assessments/  # (stub) Future prioritization
│   │   │       ├── reports/               # (stub) Future report intake
│   │   │       ├── resources/             # (stub) Future resource mgmt
│   │   │       └── shelters/              # (stub) Future shelters
│   │   ├── tests/                         # 36 tests (31 unit + 5 PostGIS integration)
│   │   └── scripts/seed_integration_db.py
│   │
│   └── web/                           # Next.js Frontend
│       ├── package.json
│       ├── next.config.ts
│       ├── tailwind.config.ts
│       ├── tsconfig.json
│       ├── vitest.config.ts
│       ├── src/
│       │   ├── app/
│       │   │   ├── layout.tsx             # RSC root, theme init, providers
│       │   │   ├── page.tsx               # Overview (RSC + client islands)
│       │   │   ├── globals.css            # Design tokens, CSS variables
│       │   │   ├── error.tsx              # Global error boundary
│       │   │   ├── map/
│       │   │   │   ├── page.tsx           # Map page (client)
│       │   │   │   ├── loading.tsx        # Map loading skeleton
│       │   │   │   └── error.tsx          # Map error boundary
│       │   │   └── hydrometeorology/      # (future) /hydromet page
│       │   ├── components/
│       │   │   ├── ConsoleShell.tsx       # App shell: 112 bar, header, nav
│       │   │   ├── EmergencyBanner.tsx    # Persistent 112 notice
│       │   │   ├── BasinConfluenceGraphic.tsx # Interactive SVG basin schematic
│       │   │   ├── ScopeSummary.tsx       # Phase status badges
│       │   │   ├── SystemStatusPanel.tsx  # API/DB/PostGIS status ledger
│       │   │   ├── ThemeProvider.tsx      # Theme context + MotionConfig
│       │   │   ├── ThemeSwitcher.tsx      # Light/Dark/System toggle
│       │   │   ├── Icons.tsx              # Custom SVG icon set
│       │   │   ├── Hydrometeorology/
│       │   │   │   └── WeatherChart.tsx   # Accessible SVG rainfall chart
│       │   │   └── map/
│       │   │       ├── ChandrapurMapCanvas.tsx # MapLibre GL canvas
│       │   │       ├── GeographyWorkspace.tsx  # Decomposed: now feature modules
│       │   │       └── map-palette.ts     # Map-specific color tokens
│       │   ├── features/
│       │   │   ├── overview/
│       │   │   │   └── OverviewHero.tsx
│       │   │   ├── geography/
│       │   │   │   ├── hooks/
│       │   │   │   │   ├── useGeographyLayers.ts
│       │   │   │   │   ├── useLocalityDetail.ts
│       │   │   │   │   └── useMapSearchParams.ts
│       │   │   │   ├── components/
│       │   │   │   │   ├── LayerControlDeck.tsx
│       │   │   │   │   ├── LocalityDossier.tsx
│       │   │   │   │   ├── LocalityDirectory.tsx
│       │   │   │   │   ├── LgdReconciliationPanel.tsx
│       │   │   │   │   ├── StationsPanel.tsx
│       │   │   │   │   ├── DataSourcesPanel.tsx
│       │   │   │   │   ├── ProvenanceWorkbench.tsx
│       │   │   │   │   └── GeographyWorkspace.tsx (composed)
│       │   │   │   └── constants/landcover.ts
│       │   │   └── hydrometeorology/
│       │   │       └── components/WeatherChart.tsx (feature-local)
│       │   ├── lib/
│       │   │   ├── api-client.ts          # fetchWithTimeout, AbortSignal, Zod
│       │   │   ├── api-schemas.ts         # Zod response validators
│       │   │   ├── brand.ts               # BRAND_CONFIG singleton
│       │   │   ├── env.ts                 # Client env validation
│       │   │   └── motion.ts              # Centralized animation tokens
│       │   ├── types/
│       │   │   └── api.ts                 # TypeScript API types
│       │   └── __tests__/                 # 15 Vitest tests
│       └── public/maplibre-gl-worker.mjs
│
├── packages/
│   └── shared-types/
│       ├── package.json
│       └── src/index.ts                 # Shared TS interfaces
│
├── scripts/
│   ├── smoke_check.py
│   ├── ingest_chandrapur_gis.py
│   └── extract_chandrapur_features.py
│
└── docs/
    ├── INDEX.md
    ├── INFO.md
    ├── ARCHITECTURE.md
    ├── SYSTEMDESIGN.md
    ├── DESIGN.md (legacy)
    ├── DESIGN_AUDIT.md
    ├── BACKEND_ARCHITECTURE_REVIEW.md
    ├── FRONTEND_ARCHITECTURE_REVIEW.md
    GIS_DATA_ARCHITECTURE_REVIEW.md
    PHASE_A_ARCHITECTURE_DECISIONS.md
    PHASE_A_COMPLETION_REPORT.md
    DATA_SOURCE_REGISTER.md
    GIS_DATA_PIPELINE.md
    GEOGRAPHIC_DATA_QUALITY.md
    HYDROMETEOROLOGICAL_DATA_PIPELINE.md
    HASE_1_3_ACCEPTANCE_REPORT.md
    CI_INTEGRATION_TESTING.md
    ARCHITECTURE_MAP.md (this file)
```

---

## 3. Data Flow Architecture

### 3.1 GIS Data Pipeline (Phases 1.1–1.2 — COMPLETE)

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        EXTERNAL DATA SOURCES                            │
├─────────────┬─────────────┬─────────────┬─────────────┬─────────────────┤
│ DataMeet    │ Copernicus  │ ESA         │ HydroRIVERS │ INDOFLOODS      │
│ Village     │ DEM GLO-30  │ WorldCover  │ v1.0        │ Historical Gauge│
│ Boundaries  │ (30m)       │ 10m (2021)  │ River Net   │ Events          │
│ (ODbL)      │ (CC BY 4.0) │ (CC BY 4.0) │ (CC BY 4.0) │ (CC BY 4.0)     │
└──────┬──────┴──────┬──────┴──────┬──────┴──────┬──────┴────────┬───────┘
       │             │             │             │             │
       ▼             ▼             ▼             ▼             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      INGESTION SCRIPTS (Sync, Batch)                    │
│  scripts/ingest_chandrapur_gis.py  →  scripts/extract_chandrapur_features.py  │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    POSTGRESQL + POSTGIS (EPSG:32644)                    │
│  ┌────────────┐ ┌─────────┐ ┌───────────┐ ┌────────────┐ ┌───────────┐ │
│  │ districts  │ │ talukas │ │ localities│ │ river_seg- │ │ monitoring│ │
│  │ (1)        │ │ (15)    │ │ (1,886)   │ │ ments      │ │ _stations │ │
│  │            │ │         │ │ 4 repaired│ │ (6,160)    │ │ (4)       │ │
│  └────────────┘ └─────────┘ └───────────┘ └────────────┘ └───────────┘ │
│  ┌────────────┐ ┌──────────────────┐ ┌──────────────────────────────┐  │
│  │ data_srcs  │ │ raster_datasets  │ │ locality_features (33,948)   │  │
│  │ (5)        │ │ (2: DEM+WorldCvr)│ │ 18 features × 1,886 locs    │  │
│  └────────────┘ └──────────────────┘ └──────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ LGD Reconciliation: lgd_reconciliation_runs + decisions (pending)│  │
│  └──────────────────────────────────────────────────────────────────┘  │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              ▼                  ▼                  ▼
┌─────────────────────┐ ┌─────────────────┐ ┌─────────────────────────┐
│  READ-ONLY API      │  MAPLIBRE GL      │  FEATURE EXTRACTION       │
│  /api/v1/geography/*│  Vector Tiles     │  (Area-weighted,          │
│  (District, Taluka, │  (GeoJSON from    │   proximity, landcover)   │
│   Locality, River,  │   PostGIS)        │                           │
│   Station, Raster)  │                   │                           │
└─────────────────────┘ └─────────────────┘ └─────────────────────────┘
```

### 3.2 Hydrometeorological Data Pipeline (Phase 1.3 — SCHEMA READY, DATA PENDING)

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    EXTERNAL DATA SOURCES (PENDING)                      │
├────────────────┬────────────────┬────────────────┬──────────────────────┤
│ IMD 0.25°      │ NASA GPM       │ CWC/NWIC       │ Chandrapur DDMA      │
│ Daily Rainfall │ IMERG V07      │ Gauge Series   │ Village Flood Lists  │
│ (Public)       │ (Earthdata)    │ (Formal Req)   │ (Formal Req)         │
│                │                │ INDOFLOODS     │ Sentinel-1 (CDSE)    │
└───────┬────────┴───────┬────────┴───────┬────────┴────────┬────────────┘
        │                │                │                 │
        ▼                ▼                ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│              SYNCHRONOUS INGESTION ADAPTERS (apps/api/app/modules/      │
│                              hydrometeorology/)                         │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌───────────────┐  │
│  │ ingest_      │ │ ingest_gpm_  │ │ ingest_      │ │ ingest_       │  │
│  │ rainfall.py  │ │ imerg.py     │ │ hydrology.py │ │ satellite.py  │  │
│  │              │ │              │ │              │ │               │  │
│  │ Area-weighted│ │ HDF5/NetCDF  │ │ CWC gauge CSV│ │ Sentinel-1    │  │
│  │ grid→polygon │ │ → area-wt    │ │ + INDOFLOODS │ │ metadata +    │  │
│  │ intersection │ │ polygon join │ │ events       │ │ footprint     │  │
│  └──────────────┘ └──────────────┘ └──────────────┘ └───────────────┘  │
│  All adapters: Sync Session, register_data_source(), data_ingestion_runs│
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                  POSTGIS TABLES (0004_hydromet_foundation)              │
│  ┌────────────────────┐ ┌─────────────────────┐ ┌────────────────────┐ │
│  │ weather_           │ │ hydrological_       │ │ flood_events +     │ │
│  │ observations       │ │ observations        │ │ flood_event_       │ │
│  │ (rainfall)         │ │ (water_level,       │ │ evidence           │ │
│  │ locality_id FK     │ │  discharge)         │ │ district_id FK     │ │
│  └────────────────────┘ └─────────────────────┘ └────────────────────┘ │
│  ┌────────────────────┐ ┌────────────────────┐                         │
│  │ satellite_scenes   │ │ data_ingestion_    │                         │
│  │ (footprint geom)   │ │ runs (provenance)  │                         │
│  └────────────────────┘ └────────────────────┘                         │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              ▼                  ▼                  ▼
┌─────────────────────┐ ┌─────────────────┐ ┌─────────────────────────┐
│  READ-ONLY API      │  WEATHER CHART    │  FUTURE: ML FEATURES      │
│  /api/v1/hydro-     │  (SVG, accessible)│  (HAND, upstream agg,     │
│  meteorology/*      │                   │   leakage-safe labels)    │
└─────────────────────┘ └─────────────────┘ └─────────────────────────┘
```

### 3.3 Frontend Data Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        NEXT.JS APP ROUTER                               │
├─────────────────────────────────────────────────────────────────────────┤
│  RSC: app/layout.tsx → app/page.tsx (Overview)                          │
│       app/map/page.tsx (Client) → ChandrapurMapCanvas + Features        │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              ▼                  ▼                  ▼
┌─────────────────────┐ ┌─────────────────┐ ┌─────────────────────────┐
│  api-client.ts      │  Zod Validation   │  React Query (Future)     │
│  fetchWithTimeout   │  api-schemas.ts   │  TanStack Query (Phase 4) │
│  AbortController    │  Runtime checks   │                           │
└─────────────────────┘ └─────────────────┘ └─────────────────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              ▼                  ▼                  ▼
┌─────────────────────┐ ┌─────────────────┐ ┌─────────────────────────┐
│  /api/v1/system     │  /api/v1/         │  /api/v1/                 │
│  (health, ready)    │  geography/*      │  hydrometeorology/*       │
└─────────────────────┘ └─────────────────┘ └─────────────────────────┘
```

---

## 4. Module Boundaries & Ownership

### 4.1 Backend Modules (apps/api/app/modules/)

| Module | Status | Responsibility | Key Files |
|--------|--------|----------------|-----------|
| **geography** | `TESTED` | GIS ingestion, queries, LGD reconciliation, river attribution, feature extraction | `ingest.py`, `queries.py`, `reconciliation.py`, `river_attribution.py`, `feature_extraction.py`, `geometry_utils.py`, `raster_utils.py`, `lgd_service.py`, `data_source_registry.py` |
| **hydrometeorology** | `SCHEMA READY` | Rainfall (IMD/GPM), gauge (CWC/INDOFLOODS), flood events (IFI/INDOFLOODS), satellite (Sentinel-1) ingestion + read-only API | `ingest_rainfall.py`, `ingest_gpm_imerg.py`, `ingest_hydrology.py`, `ingest_satellite.py` |
| **forecasts** | `STUB` | Future: Forecast ingestion (CWC, Google Flood Hub) | `__init__.py` only |
| **flood_impact** | `STUB` | Future: Village-level impact modeling (rules, LR, LightGBM) | `__init__.py` only |
| **priority_assessments** | `STUB` | Future: Priority rubric, officer overrides | `__init__.py` only |
| **reports** | `STUB` | Future: Citizen/operator report intake, LLM extraction | `__init__.py` only |
| **resources** | `STUB` | Future: Resource tracking, assignments | `__init__.py` only |
| **shelters** | `STUB` | Future: Verified shelter directory | `__init__.py` only |

### 4.2 Frontend Feature Modules (apps/web/src/features/)

| Feature | Status | Components | Hooks |
|---------|--------|------------|-------|
| **overview** | `TESTED` | `OverviewHero.tsx` | — |
| **geography** | `TESTED` | `LayerControlDeck`, `LocalityDossier`, `LocalityDirectory`, `LgdReconciliationPanel`, `StationsPanel`, `DataSourcesPanel`, `ProvenanceWorkbench`, `GeographyWorkspace` (composed) | `useGeographyLayers`, `useLocalityDetail`, `useMapSearchParams` |
| **hydrometeorology** | `UI READY` | `WeatherChart.tsx` (feature + component mirror) | — |

### 4.3 Shared Contracts (packages/shared-types/src/index.ts)

| Category | Interfaces |
|----------|------------|
| **System** | `HealthResponse`, `ReadyResponse` |
| **Geography** | `District`, `Taluka`, `Locality`, `RiverSegment`, `MonitoringStation`, `RasterDataset`, `LocalityFeature`, `GeoJsonGeometry` (discriminated unions: Point, Polygon, MultiPolygon), `GeographyListResponse`, `ReconciliationSummary`, `ReconciliationDecision` |
| **Hydrometeorology** | `WeatherObservation`, `HydrologicalObservation`, `FloodEvent`, `FloodEventEvidence`, `SatelliteScene`, `DataAvailabilityResponse`, `HydrometeorologyListResponse` |
| **Pagination** | `PaginationParams`, `PaginationResponse` |

---

## 5. Database Schema Map

### 5.1 Core Geography (Migrations 0001–0003)

| Table | Key Columns | Indexes | Row Count (Phase 1.2) |
|-------|-------------|---------|----------------------|
| `data_sources` | `id` (UUID), `name`, `description`, `source_url`, `checksum_sha256`, `license`, `accessed_at` | PK, `uq_data_source_name` | 5 |
| `districts` | `id` (Integer), `name`, `state`, `census_code`, `lgd_code`, `geom` (MultiPolygon, 32644), `area_km2` | PK, GiST(`geom`), `uq_district_census` | 1 |
| `talukas` | `id` (Integer), `district_id` (FK), `name`, `census_code`, `lgd_code`, `geom` (MultiPolygon, 32644) | PK, FK, GiST(`geom`), `uq_taluka_census` | 15 |
| `localities` | `id` (Integer), `taluka_id` (FK), `name`, `census_code`, `lgd_code`, `locality_type`, `geom` (MultiPolygon, 32644), `area_km2`, `lgd_reconciliation_status` | PK, FK, GiST(`geom`), `uq_locality_census` | 1,886 |
| `river_segments` | `id` (Integer), `hybas_id`, `name`, `mainstem`, `strahler_order`, `geom` (LineString, 32644), `hydrological_scope` | PK, GiST(`geom`), `idx_river_mainstem`, `idx_river_strahler` | 6,160 |
| `monitoring_stations` | `id` (Integer), `station_code`, `name`, `river_name`, `latitude`, `longitude`, `geom` (Point, 32644), `admin_district`, `verification_status`, `historical_data_availability`, `last_verified_at` | PK, GiST(`geom`), `uq_station_code` | 4 |
| `raster_datasets` | `id` (Integer), `data_source_id` (FK UUID), `name`, `description`, `band_count`, `crs`, `resolution_m`, `geom` (Polygon, 32644), `file_path`, `checksum_sha256` | PK, FK, GiST(`geom`) | 2 |
| `locality_features` | `id` (Integer), `locality_id` (FK), `feature_name`, `feature_value`, `unit`, `processing_version`, `source_data`, `computed_at` | PK, FK, `idx_locality_feature_lookup` | 33,948 |
| `lgd_reconciliation_runs` | `id` (UUID), `csv_filename`, `csv_checksum`, `total_rows`, `status`, `started_at`, `completed_at` | PK | 0 (pending) |
| `lgd_reconciliation_decisions` | `id` (UUID), `run_id` (FK), `locality_id` (FK), `matched_lgd_code`, `match_type`, `operator_id`, `decided_at` | PK, FK | 0 (pending) |

### 5.2 Hydrometeorology (Migration 0004)

| Table | Key Columns | Indexes |
|-------|-------------|---------|
| `data_ingestion_runs` | `id` (UUID), `run_name`, `started_at`, `completed_at`, `status`, `records_processed`, `records_failed`, `error_summary`, `configuration` (JSONB) | PK, `uq_ingestion_run_name_time` |
| `weather_observations` | `id` (UUID), `data_source_id` (FK UUID), `observation_date`, `locality_id` (FK Integer), `raw_value_mm`, `value_mm`, `source_dataset`, `grid_coverage_fraction`, `quality_flag`, `validation_status`, `processing_version`, `ingestion_run_id` (FK UUID) | PK, FKs, `uq_weather_observation_source_date_locality` (nulls_not_distinct), `idx_weather_locality_date` |
| `hydrological_observations` | `id` (UUID), `data_source_id` (FK UUID), `monitoring_station_id` (FK Integer), `observation_time`, `measurement_type` (water_level/discharge), `raw_value`, `value`, `unit`, `normalized_unit`, `verification_status`, `quality_flag`, `processing_version`, `ingestion_run_id` (FK UUID) | PK, FKs, `uq_hydro_observation_source_station_time_type` (nulls_not_distinct), `idx_hydro_station_type_time` |
| `flood_events` | `id` (UUID), `event_name`, `event_type`, `start_date`, `end_date`, `district_id` (FK Integer), `source_record_id`, `source_references` (JSONB), `evidence_confidence`, `verification_status`, `ingestion_run_id` (FK UUID) | PK, FK, `uq_flood_event_name_source_record` (nulls_not_distinct) |
| `flood_event_evidence` | `id` (UUID), `flood_event_id` (FK UUID), `source_id` (FK UUID), `evidence_type`, `description`, `ingestion_run_id` (FK UUID) | PK, FKs, `uq_event_evidence_source` (nulls_not_distinct) |
| `satellite_scenes` | `id` (UUID), `data_source_id` (FK UUID), `scene_id`, `acquisition_date`, `orbit`, `footprint` (MultiPolygon, 32644), `polarization`, `product_type`, `processing_status`, `flood_extent_available`, `processing_version`, `ingestion_run_id` (FK UUID) | PK, FK, GiST(`footprint`), `uq_satellite_scene_source_id` |

---

## 6. API Surface Map

### 6.1 System Endpoints (`/api/v1/system.py`)

| Method | Path | Response | Purpose |
|--------|------|----------|---------|
| GET | `/health` | `HealthResponse` | Liveness probe (always 200) |
| GET | `/ready` | `ReadyResponse` | Readiness: DB + PostGIS version check |

### 6.2 Geography Endpoints (`/api/v1/geography.py`)

| Method | Path | Query Params | Response |
|--------|------|--------------|----------|
| GET | `/districts` | — | `List[District]` |
| GET | `/talukas` | `district_id` | `List[Taluka]` |
| GET | `/localities` | `taluka_id`, `limit`, `offset`, `search`, `unnamed_only`, `unreconciled_only`, `duplicate_only` | `GeographyListResponse<Locality>` |
| GET | `/localities/{id}` | — | `Locality` + features |
| GET | `/river-segments` | `bbox`, `mainstem_only`, `limit`, `offset` | `List[RiverSegment]` |
| GET | `/monitoring-stations` | `verified_only`, `river_name` | `List[MonitoringStation]` |
| GET | `/rasters` | — | `List[RasterDataset]` |
| GET | `/locality-features` | `locality_id`, `version` | `List[LocalityFeature]` |
| GET | `/reconciliation/summary` | — | `ReconciliationSummary` |
| POST | `/reconciliation/lgd-csv` | multipart/form-data | `LgdCsvUploadResponse` |
| GET | `/reconciliation/report` | `format=json|csv` | Report download |
| POST | `/reconciliation/decisions/{id}` | `decision: confirm|reject` | `ReconciliationDecision` |

### 6.3 Hydrometeorology Endpoints (`/api/v1/hydrometeorology.py`)

| Method | Path | Query Params | Response |
|--------|------|--------------|----------|
| GET | `/rainfall` | `locality_id`, `start_date`, `end_date`, `limit`, `offset` | `HydrometeorologyListResponse<WeatherObservation>` |
| GET | `/hydrology` | `station_id`, `start_date`, `end_date`, `measurement_type`, `limit`, `offset` | `HydrometeorologyListResponse<HydrologicalObservation>` |
| GET | `/flood-events` | `district_id`, `limit`, `offset` | `HydrometeorologyListResponse<FloodEvent>` |
| GET | `/satellite-scenes` | `start_date`, `end_date`, `limit`, `offset` | `HydrometeorologyListResponse<SatelliteScene>` |
| GET | `/data-availability` | — | `DataAvailabilityResponse` |

---

## 7. Current Verification Status

| Check | Backend (apps/api) | Frontend (apps/web) |
|-------|-------------------|---------------------|
| **Lint** | ✅ `ruff check .` — All checks passed | ✅ `pnpm lint` — 0 errors, 0 warnings |
| **Type Check** | ✅ `mypy .` — Success (65 files) | ✅ `pnpm typecheck` — `tsc --noEmit` exit 0 |
| **Unit Tests** | ✅ 31 passed | ✅ 15 passed (5 test files) |
| **Integration Tests** | ✅ 5 PostGIS tests passed | N/A |
| **Migrations** | ✅ `alembic upgrade head` → 0004 | N/A |
| **Alembic Check** | ✅ No new upgrades detected | N/A |
| **Build** | N/A | ✅ `next build` — 5/5 pages, `/` 170kB, `/map` 177kB |
| **Smoke Check** | ✅ `health=ok ready=unavailable web=200` | ✅ `/` 200, `/map` 200 |
| **Playwright Visual** | Live API verified | ✅ Dark/Light themes, mobile 390px, reduced-motion |

---

## 8. Rust Integration Vectors (Checkpoint 4+)

### 8.1 Computational Kernels Identified for Rust Acceleration

| Kernel | Current Implementation | Rust Opportunity | Priority |
|--------|------------------------|------------------|----------|
| **Area-Weighted Rainfall Aggregation** | `ingest_rainfall.py`: GeoPandas `sjoin` + polygon intersection + area-weighted mean | Pure Rust: `geo` + `geozero` + `polars` for 10-100x speedup on 1,886 localities × daily grids | **HIGH** — Core Phase 1.3 ingestion bottleneck |
| **HydroRIVERS Network Traversal** | `river_attribution.py`: NetworkX upstream/downstream tracing on 6,160 segments | Rust: `petgraph` + custom DAG for instant basin queries, Strahler computation | **HIGH** — Used in map, features, future routing |
| **HAND (Height Above Nearest Drainage)** | Not yet implemented (Phase 1.4) | Rust: `raster` + `ndarray` parallel DEM processing for flood depth estimation | **HIGH** — Core ML feature |
| **Sentinel-1 Footprint Intersection** | `ingest_satellite.py`: Shapely `intersects` on MultiPolygon | Rust: `geo` + `geozero` for fast spatial joins | **MEDIUM** — Batch metadata ingestion |
| **Locality Feature Extraction** | `feature_extraction.py`: 18 features × 1,886 = 33,948 rows via Python loops | Rust: `polars` vectorized computation, parallel across localities | **MEDIUM** — One-time batch, but reusable |
| **Gauge Time-Series Resampling** | Not yet implemented | Rust: `polars` time-series ops for CWC/GPM alignment | **MEDIUM** — Future hydrology pipeline |
| **Priority Scoring / Rubric** | Not yet implemented (Phase 4) | Rust: Transparent rule engine, auditable, fast for 1,886 localities | **LOW** — Later phase |

### 8.2 Integration Architecture: PyO3 + Maturin

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         PYTHON BACKEND (FastAPI)                        │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Python Module: sentinelai_core (PyO3/maturin)                  │   │
│  │  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐             │   │
│  │  │ rainfall_agg │ │ river_network│ │ hand_compute │  ...        │   │
│  │  │ (area-wt)    │ │ (DAG/basin)  │ │ (DEM→HAND)   │             │   │
│  │  └──────────────┘ └──────────────┘ └──────────────┘             │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│           │                    │                    │                  │
│           ▼                    ▼                    ▼                  │
│  apps/api/app/modules/hydrometeorology/ingest_rainfall.py             │
│  apps/api/app/modules/geography/river_attribution.py                  │
│  apps/api/app/modules/flood_impact/hand_features.py (future)          │
└─────────────────────────────────────────────────────────────────────────┘
```

### 8.3 Rust Workspace Structure (Proposed)

```
sentinelai-rust/
├── Cargo.toml                    # Workspace root
├── sentinelai-core/              # Main PyO3 extension module
│   ├── Cargo.toml
│   ├── src/
│   │   ├── lib.rs                # #[pymodule] exports
│   │   ├── rainfall.rs           # Area-weighted aggregation
│   │   ├── river_network.rs      # HydroRIVERS DAG, basin queries
│   │   ├── hand.rs               # Height Above Nearest Drainage
│   │   ├── satellite.rs          # Footprint intersection
│   │   ├── features.rs           # Locality feature extraction
│   │   ├── timeseries.rs         # Gauge resampling, alignment
│   │   └── priority.rs           # Rubric scoring (future)
│   └── tests/
├── sentinelai-geo/               # Pure Rust geo algorithms (no Python)
│   ├── Cargo.toml
│   └── src/
└── benchmarks/                   # criterion.rs benchmarks vs Python
```

### 8.4 PyO3 Binding Strategy

| Python Call | Rust Function | Data Transfer |
|-------------|---------------|---------------|
| `aggregate_rainfall(grid_gdf, localities_gdf)` | `rainfall::area_weighted_agg(grid_cells, localities)` | Arrow/Parquet via `pyo3-arrow` or JSON-serialized GeoJSON |
| `trace_upstream(station_hybas_id)` | `river_network::upstream_basin(hybas_id)` | Integer ID → List[Integer] |
| `compute_hand(dem_path, rivers_gdf)` | `hand::compute(dem_bytes, river_geoms)` | Raw bytes + geometries → Float32 array |
| `extract_features(locality_geoms, rasters)` | `features::extract(localities, raster_paths)` | Geometries + paths → Polars DataFrame |

---

## 9. External Data Dependencies & Blockers

| Data Source | Status | Blocker | Required For |
|-------------|--------|---------|--------------|
| **LGD Village CSV** | `BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED` | CAPTCHA on lgdirectory.gov.in | Locality reconciliation, official names |
| **IMD 0.25° Rainfall** | Public download pending | Manual acquisition needed | Rainfall observations, model features |
| **NASA GPM IMERG** | Pending Earthdata credentials | Authentication setup | High-res rainfall, validation |
| **CWC Gauge Series** | Pending formal approval | CWC/NWIC data request | Hydrological observations, calibration |
| **Google Flood Hub** | Waitlist pending | Access approval | Forecast ingestion (Phase 1.4+) |
| **DDMA Village Flood Lists** | Pending formal request | Chandrapur DDMA contact | Historical labels, model training |
| **Sentinel-1 GRD Scenes** | CDSE access verified | Bulk download scripting | Satellite scenes, flood extent evidence |

---

## 10. Phase Gate Summary

| Phase | Scope | Status | Gate to Next |
|-------|-------|--------|--------------|
| **Phase 0** | Foundation: API, DB, CI, Docker | ✅ `TESTED` | Docker daemon for integration tests |
| **Phase 1.0** | Chandrapur Pilot Selection | ✅ `APPROVED` | — |
| **Phase 1.1** | GIS Foundation (boundaries, DEM, rivers, map) | ✅ `TESTED` | — |
| **Phase 1.2** | Data Quality, River Attribution, Features, LGD Reconciliation | ✅ `TESTED` | LGD CSV export |
| **Phase 1.3** | Hydrometeorology Schema, Sync Adapters, Read-Only API, WeatherChart | ✅ `TESTED_FOUNDATION_PENDING_EXTERNAL_DATA` | External data acquisition |
| **Phase 1.4** | Auth/RBAC, Unit-of-Work, HAND, Forecast Tables, Leakage-Safe Labels, Baseline Models | 🔒 `ROADMAP_GATED` | Project-owner review + data access |
| **Phase 2+** | Multi-region, Digital Twin, Predictions, Shelters, Routes, Citizen App | 🔒 `LONG_TERM_VISION` | Phase 1.4 completion |

---

## 11. Key Files for Rust Integration (Reference)

### Backend Entry Points
- `apps/api/app/modules/hydrometeorology/ingest_rainfall.py` — `aggregate_gridded_rainfall_to_localities()`
- `apps/api/app/modules/geography/river_attribution.py` — `trace_upstream_catchment()`, `build_river_dag()`
- `apps/api/app/modules/geography/feature_extraction.py` — `extract_locality_features()`
- `apps/api/app/modules/hydrometeorology/ingest_satellite.py` — `normalize_sentinel1_scenes()`

### Shared Types (for PyO3 boundary definition)
- `packages/shared-types/src/index.ts` — TypeScript interfaces
- `apps/api/app/schemas/hydrometeorology.py` — Pydantic request/response models
- `apps/api/app/models/hydrometeorology.py` — SQLAlchemy ORM models

### Configuration
- `apps/api/pyproject.toml` — Add `maturin` + `pyo3` to dev dependencies
- `.github/workflows/backend-ci.yml` — Add Rust toolchain + `maturin build` step

---

## 12. Next Steps (Checkpoint 2 → 3 → 4)

1. **Checkpoint 2**: Spawn 6 specialist agents (Rust Engineer, Backend Architect, GIS/Data Architect, Frontend Architect, ML Engineer, Security Engineer) for architecture review
2. **Checkpoint 3**: Produce three ADRs — `RUST_ARCHITECTURE.md`, `REMAINING_PROJECT_ROADMAP.md`, `RUST_INTEGRATION_DECISIONS.md`
3. **Checkpoint 4**: Rust Foundation — toolchain, workspace, PyO3 bindings, CI, tests, benchmarks
4. **Checkpoint 5**: First Rust Computational Module (area-weighted rainfall aggregation)
4. **Checkpoint 6**: Integration & Verification — end-to-end tests, performance benchmarks
5. **Checkpoint 7**: Final Review & Completion Report

---

*End of Architecture Map — Checkpoint 1 Deliverable Complete*