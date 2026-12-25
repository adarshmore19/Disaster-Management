# CI Integration Testing & Reproducible PostGIS Seeding

## 1. Root Cause Summary

In `.github/workflows/backend-ci.yml`, the `postgis-integration` job boots a clean `postgis/postgis:16-3.4` container (`flood_console_test`), applies Alembic migrations (`0001`–`0003`), and runs `uv run --directory apps/api pytest -m integration -v`. Previously:

1. No step seeded geographic or Phase 1.2 feature records into the empty CI database (because raw Chandrapur datasets in `data/raw/*` and `data/processed/*` are `.gitignore`d and not committed to Git).
2. `apps/api/tests/test_geography_api_integration.py` previously depended on the already-ingested local Chandrapur development database (`1,886` localities, `73` unnamed polygons, `Chandrapur` district, `INDOFLOODS-gauge-609`, etc.).
3. Consequently, CI failed `test_postgis_gis_tables_spatial_indexes_and_crs`, `test_geography_api_endpoints_pagination_bbox_and_geojson`, and `test_phase1_2_features_river_attribution_stations_and_reconciliation_apis` (`count(*) == 0`).

---

## 2. Reproducible Setup & Isolation Architecture

To keep integration tests fast, self-contained, and completely isolated from the real Chandrapur development database (`flood_console`):

- **Deterministic Synthetic Fixture Module ([`apps/api/tests/integration_fixtures.py`](../apps/api/tests/integration_fixtures.py)):**
  - Seeds valid PostGIS geometries in **`EPSG:32644`** (preserving all spatial GiST indexes and migration checks) within a synthetic `24 km × 16 km` UTM corridor:
    - `4` immutable `DataSource` records (`sha256:ci-synthetic-*`).
    - `1` district (`"Synthetic Test District"`), `2` talukas, and `120` grid locality `MultiPolygon` records (`114` named including one intra-taluka duplicate pair + `6` unnamed `unassigned_polygon` records).
    - `110` `RiverSegment` `MultiLineString` records (`15` `Wardha` `mainstem`, `45` `Wardha` unnamed `tributary`, `20` `Wainganga` `mainstem`, `15` `Pranhita` unnamed `tributary`, `15` `unclassified` segments).
    - `4` `MonitoringStation` records (`2` verified with `EPSG:4326` coordinates + `source_crs`; `2` `unverified_location` with `geom = NULL` and `source_crs = NULL`).
    - `2` `RasterDataset` metadata rows (`dem_copernicus_glo30`, `landcover_esa_worldcover`) without downloading large GeoTIFF rasters.
    - `1,560` `LocalityFeature` rows (`13` Phase 1.2 DEM/proximity/WorldCover features across `120` localities, `processing_version = "phase1_2_v1"`, `landcover_*` fractions summing to `1.0000`).
    - `1` pending `LgdReconciliationRun` (`BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED`) + `120` `LgdReconciliationDecision` rows.
  - Refuses to execute against any database containing non-synthetic districts (`Refusing to seed synthetic fixtures into non-test database...`) so real development data can never be overwritten.
- **Explicit CI Seeding Entrypoint ([`apps/api/scripts/seed_integration_db.py`](../apps/api/scripts/seed_integration_db.py)):**
  - Invoked explicitly by `.github/workflows/backend-ci.yml` right after `alembic upgrade head` using the same `DATABASE_URL`.
  - Also invoked idempotently by the session-scoped `integration_env` fixture in [`apps/api/tests/conftest.py`](../apps/api/tests/conftest.py).
- **Local Development Safety Guard ([`apps/api/tests/conftest.py`](../apps/api/tests/conftest.py)):**
  - In CI (empty `flood_console_test`), tests run directly against the configured `DATABASE_URL`.
  - On a developer machine whose `.env` points to the populated `flood_console` Chandrapur DB, `integration_env` automatically provisions/migrates sibling database `flood_console_test`, updates `DATABASE_URL` cleanly for the pytest session, and seeds synthetic fixtures there — leaving `flood_console` 100% untouched.

---

## 3. GitHub Actions Integration Sequence (`.github/workflows/backend-ci.yml`)

```yaml
- name: Run Alembic migrations
  run: uv run --directory apps/api alembic upgrade head

- name: Seed synthetic PostGIS integration fixtures
  run: uv run --directory apps/api python scripts/seed_integration_db.py

- name: Run PostgreSQL/PostGIS integration tests
  run: uv run --directory apps/api pytest -m integration -v
```

*(Note: Real-dataset ingestion of Chandrapur [`scripts/ingest_chandrapur_gis.py`](../scripts/ingest_chandrapur_gis.py) and [`scripts/extract_chandrapur_features.py`](../scripts/extract_chandrapur_features.py) remains a separate operator/data pipeline command requiring external downloads.)*

---

## 4. Local Validation Commands

```bash
uv run --directory apps/api ruff check .
uv run --directory apps/api mypy .
uv run --directory apps/api pytest -m integration -v
uv run --directory apps/api pytest -v
```

