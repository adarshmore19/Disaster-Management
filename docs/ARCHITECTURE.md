# ARCHITECTURE.md — Technical Architecture

> Status: proposed architecture for Phase 1. Confirm choices against the repository and actual data constraints before implementation.

## 1. Architecture goals

- Deliver a usable district control-room decision-support console.
- Keep forecast ingestion, impact estimation, report extraction and officer workflows separable.
- Preserve traceability from every recommendation to source data and model version.
- Keep the core operational workflow available when AI/ML services fail.
- Start as a modular monolith. Avoid distributed infrastructure until justified.
- Keep Phase 2 expansion possible without implementing it prematurely.

## 2. System context

```mermaid
flowchart TD
    CWC[CWC / Flood Hub forecast] --> ING[Data ingestion]
    WX[Rainfall and river-level data] --> ING
    GEO[Terrain, boundaries, land cover] --> ING
    HIST[Historical flood extents] --> ING
    REP[Operator-entered / simulated reports] --> API[FastAPI application]
    ING --> DB[(PostgreSQL + PostGIS)]
    DB --> ML[Impact estimation pipeline]
    API --> AI[LLM report extraction adapter]
    AI --> API
    ML --> DB
    API --> DB
    DB --> WEB[Next.js control-room console]
    WEB --> OFF[Officer review / override / assignment]
    OFF --> API
    API --> AUD[Audit records and status history]
    AUD --> DB
```

## 3. Logical components

### 3.1 Web console — Next.js + TypeScript
Responsibilities:
- Authentication-aware control-room interface.
- GIS operations map.
- Forecast and data-freshness display.
- Ranked village/ward list.
- Report intake and AI extraction review.
- Assignment and status management.
- Model evidence and explanation display.
- Historical event replay interface.

The frontend must not independently calculate authoritative risk or priority. It displays server-produced results and user actions.

### 3.2 API and application layer — FastAPI
Organize the backend as a modular monolith. Suggested modules:
- `auth`: identity, sessions and role checks.
- `geography`: districts, villages/wards, boundaries and map queries.
- `data_sources`: provider metadata and ingestion status.
- `forecasts`: forecast records and issue/valid times.
- `observations`: rainfall and river-level observations.
- `impact`: features, model runs and village impact estimates.
- `reports`: report intake and extracted fields.
- `prioritization`: rubric versions, score breakdowns and ranked lists.
- `assignments`: assignees, resources and status history.
- `audit`: officer overrides and sensitive actions.
- `replay`: historical event replay and evaluation runs.

These are logical modules, not necessarily separate deployable services.

### 3.3 Data layer — PostgreSQL + PostGIS
Use PostgreSQL for transactional records and PostGIS for spatial entities and queries.

Store:
- Administrative boundaries and village/ward identifiers.
- River/road/shelter geometries if verified data is available.
- Forecast and observation metadata.
- Historical flood extents.
- Model runs and village-level estimates.
- Reports and confirmed extracted fields.
- Priority rubric versions and score breakdowns.
- Assignments, resources and status history.
- Audit events.

Large source files or raster imagery may require object storage later. Do not choose a provider until data volume and deployment needs are known.

### 3.4 Geospatial processing — Python / GeoPandas
Responsibilities:
- Validate and normalize coordinate reference systems.
- Join flood extents and environmental layers to village polygons.
- Derive approved features such as elevation summaries and distance-to-river measures.
- Prepare model-ready datasets.
- Preserve source identifiers and temporal metadata.

Use appropriate spatial indexes and avoid expensive geometry work in request-response paths when it can be precomputed. Storage CRS: `EPSG:4326`; metric distance/area preprocessing for Chandrapur (`~78.8°E–80.0°E, 19.5°N–20.8°N`) should use UTM Zone 44N (`EPSG:32644`).

### 3.5 ML pipeline
Primary task: estimate whether a village is likely to be affected by a flood during a defined forecast window.

Candidate models:
- Baseline A: transparent rules.
- Baseline B: logistic regression.
- Candidate: LightGBM or XGBoost.

Candidate features:
- Forecast values and forecast issue/valid times.
- Rainfall history/forecast.
- River-level observations/forecast where available.
- Elevation summaries.
- Distance to river.
- Land-cover characteristics.
- Historical flood exposure.

The target definition, time horizon, label source and feature availability must be specified before training. No model performance is assumed.

### 3.6 AI service adapter
The LLM is used for language tasks, not numeric flood prediction or final emergency decisions.

Initial task:
- Extract location, need, people count and urgency cues from unstructured report text.

Later, if validated:
- Translation.
- Situation briefing from verified records, citing record IDs.

The adapter should:
- Accept a bounded input.
- Return schema-constrained output.
- Validate output server-side.
- Preserve raw input.
- Return `unknown` / null for unsupported fields.
- Record model/provider metadata without logging secrets.
- Support provider failure and manual fallback.

### 3.7 Mapping
Selected **MapLibre GL JS** (`maplibre-gl`, BSD-3-Clause) in Phase 1.1 after evaluating GeoJSON performance across ~1,886 Chandrapur village polygons, declarative styling, React compatibility, and offline-resilient neutral canvas rendering. Required capabilities:
- Administrative boundaries.
- Forecast/risk overlays.
- Village impact markers or choropleth.
- Reports and assignments.
- Verified shelter and road-closure layers where available.
- Click-through evidence and freshness metadata.

Do not label the map a digital twin. Do not show route safety claims.

## 4. Main data flow

1. Source adapter retrieves or imports a forecast.
2. Ingestion validates schema, timestamps, spatial coverage and provenance.
3. Data is stored with provider, licence/access status, issue time, valid time, retrieval time and freshness.
4. Geospatial preprocessing aligns data with village boundaries.
5. Model pipeline generates an immutable model run and village-level estimates.
6. Report intake stores the original message.
7. AI adapter proposes structured fields; backend validates them.
8. Officer confirms or edits extracted fields.
9. Prioritization service applies a versioned, visible rubric.
10. Officer reviews, overrides and assigns.
11. Assignment status and override events are stored in an audit trail.
12. Console displays the latest verified operational picture.

## 5. Reliability and failure behavior

| Failure | Required behavior |
|---|---|
| Forecast provider unavailable | Show last successful forecast with age; clearly mark stale; allow manual import if supported |
| Missing river-level data | Mark missing; do not silently impute as observed truth |
| ML service unavailable | Show baseline or no estimate with explicit status |
| LLM unavailable | Manual report entry and review remain available |
| Malformed LLM output | Reject, log safe error metadata and request manual review |
| Map layer unavailable | Keep list/table workflow usable |
| Offline client | Queue permitted report form data locally and sync later, if this capability is implemented |
| Assignment update conflict | Detect and resolve server-side; preserve audit history |

## 6. Security boundaries

- Authentication required for control-room functions.
- Role-based authorization enforced by the backend, not only the frontend.
- Least-privilege access to report details and precise locations.
- Audit all officer overrides and assignment changes.
- Secrets only in environment/secret management; never commit them.
- Minimize personal data sent to external AI services.
- Separate raw report content from derived extraction.
- Define retention and deletion policies before real personal data is used.

## 7. Deployment direction

Initial development can use a simple local environment:
- Next.js frontend.
- FastAPI backend.
- PostgreSQL with PostGIS.
- Optional model runtime and optional LLM provider adapter.

Add Redis/Celery only if ingestion, replay or model runs need durable asynchronous execution. Add object storage only if file/raster handling requires it. No cloud provider or production topology has been selected.

## 8. Architecture decisions still open

- District and river basin: **Resolved (25 Dec 2026) — Chandrapur District, Maharashtra (Godavari basin: Wardha, Wainganga, Erai).**
- Forecast source and access method.
- Data licensing and refresh cadence.
- Map library: **Resolved (25 Dec 2026) — MapLibre GL JS.**
- Authentication provider.
- Raster/object storage strategy.
- Deployment target.
- Job queue requirement.
- Model serving approach.
- Offline sync implementation.
