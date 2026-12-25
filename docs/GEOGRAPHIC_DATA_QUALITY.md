# Chandrapur Geographic Data Quality, River Attribution & Hydrological Features (Phase 1.2)

> **Pilot geography:** Chandrapur District, Maharashtra (`EPSG:32644` storage / `EPSG:4326` GeoJSON output)  
> **Processing version:** `phase1_2_v1`  
> **Rule:** Phase 1.2 improves geographic foundation reliability and computes physical terrain/land-cover/proximity features only. **No ML models or flood-risk scores are generated here.**

---

## 1. Administrative Reconciliation Workflow

### Discrepancy Summary (Verified in PostGIS)
| Metric | Verified Count | Notes |
|---|---|---|
| Total imported locality polygons (`localities`) | `1,886` | From DataMeet `mh1.geojson` |
| DataMeet tabular CSV rows (`mh.csv`, district `509`) | `1,828` | `18` CSV rows lack polygons in `mh1.geojson` |
| Official LGD CSV villages | Pending export (`1,838` reported in docs) | Official portal CAPTCHA-gated; never bypassed or fabricated |
| Unnamed / unassigned polygons | `73` | Typed `unassigned_polygon` |
| Rows with duplicate `census_2011_code` | `21` rows (`7` distinct codes) | Preserved separately; never auto-merged |
| Rows sharing duplicate `(taluka, normalized_name)` | `142` rows (`45` pairs/groups) | Preserved separately; never auto-merged |
| Operator-confirmed LGD codes assigned | `0` | `reconciliation_status = unreconciled_no_lgd` / `duplicate_census_code` |

### Operator-Assisted LGD Workflow
Implemented in `apps/api/app/modules/geography/reconciliation.py`, `lgd_service.py`, and `/api/v1/geography/reconciliation/*`:
1. **Validation (`POST /api/v1/geography/reconciliation/lgd-csv`):** Accepts UTF-8 official LGD village CSV exports, checks required columns (`lgd_code` / `Village Code`, `village_name` / `Village Name (In English)`), rejects duplicate LGD codes or non-Chandrapur district rows, and records SHA-256 checksums in `lgd_reconciliation_runs`.
2. **Explicit Categorization:** Matches source polygons into four transparent buckets without silently merging rows:
   - `exact` (`census_2011_exact`, `exact_name_and_taluka`)
   - `probable` (`probable_stripped_suffix_in_taluka`, `probable_unique_district_name_subdistrict_diff`, `name_taluka_match_census_mismatch`)
   - `ambiguous` (`multiple_lgd_rows_share_census_2011_code`, `ambiguous_name_or_duplicate_in_taluka`, `ambiguous_cross_taluka_name_collision`)
   - `unmatched` (`unnamed_polygon`, `duplicate_census_code_in_datameet`, `no_lgd_match`, `lgd_reference_unavailable`)
3. **Provenance & Geometry Preservation (`POST /api/v1/geography/reconciliation/decisions/{id}`):** Records `decided_by`, `decided_at`, and `decision_note` in `lgd_reconciliation_decisions`, enforces `409 Conflict` if an LGD code is already linked to another polygon, and never mutates `localities.geom` or `source_record_id`.
4. **Downloadable Reports:** `/api/v1/geography/reconciliation/report?format=json` and `?format=csv`.
5. **UI Terminology Fix:** Until reconciliation completes, the console displays **"Locality polygons"** rather than "Villages" and highlights the `73` unnamed/unassigned polygons distinctly.

---

## 2. River Network Attribution & Upstream Catchment Scope

Phase 1.1 only clipped HydroRIVERS v1.0 to `[78.54, 19.20, 80.25, 20.99]` (`2,261` local segments), omitting upstream Wardha and Wainganga catchments. Phase 1.2 expanded `river_segments` using verified HydroRIVERS upstream topology from `HydroRIVERS_v10_as.shp` (`3,899` additional upstream segments reaching anchor gauges, total **`6,160` segments**).

### Attribution Method (`river_attribution.py`)
- **Verified CWC Anchors (snapped in `EPSG:32644` with catchment area sanity check):**
  - **Bamni (`INDOFLOODS-gauge-609`, Wardha):** Snapped at `507.4 m` to `HYRIV_ID = 41195109` (`catchment_sq_km = 46,317.4` vs INDOFLOODS `46,020.0 km²`).
  - **Pauni (`INDOFLOODS-gauge-571`, Wainganga):** Snapped at `252.8 m` to `HYRIV_ID = 41169277` (`catchment_sq_km = 35,952.4` vs INDOFLOODS `35,520.0 km²`).
- **Topological Confluence:** Tracing `NEXT_DOWN` from both anchors intersects at exact HydroRIVERS confluence `HYRIV_ID = 41201057` (`catchment_sq_km = 99,615.0`), forming **Pranhita**.
- **Rules Against Guesswork:**
  - `mainstem` segments (`240` total across local + upstream) receive `river_system` + `name` with `attribution_confidence = verified_anchor_topology`.
  - Connected `tributary` segments (`5,813` total) receive basin `river_system` via `NEXT_DOWN` BFS (`attribution_confidence = hydrorivers_connectivity`), but retain **`name = NULL`** because HydroRIVERS lacks river names (for example, Erai River segments cannot yet be uniquely named without an official WRIS/CWC river shapefile).
  - Segments disconnected from attributed mainstems (`107` local segments flowing out of the clipped graph before confluence) remain **`river_system = NULL`, `river_role = unclassified`, `attribution_confidence = unclassified`**.

### Observed Breakdown in PostGIS (`6,160` total)
| Scope | River System | Role | Confidence | Count | Named Rows |
|---|---|---|---|---:|---:|
| `chandrapur_local` | `Wardha` | `mainstem` | `verified_anchor_topology` | `36` | `36` |
| `chandrapur_local` | `Wardha` | `tributary` | `hydrorivers_connectivity` | `777` | `0` |
| `chandrapur_local` | `Wainganga` | `mainstem` | `verified_anchor_topology` | `78` | `78` |
| `chandrapur_local` | `Wainganga` | `tributary` | `hydrorivers_connectivity` | `864` | `0` |
| `chandrapur_local` | `Pranhita` | `mainstem` | `verified_anchor_topology` | `17` | `17` |
| `chandrapur_local` | `Pranhita` | `tributary` | `hydrorivers_connectivity` | `382` | `0` |
| `chandrapur_local` | `NULL` | `unclassified` | `unclassified` | `107` | `0` |
| `upstream_catchment` | `Wainganga` | `mainstem` | `verified_anchor_topology` | `109` | `109` |
| `upstream_catchment` | `Wainganga` | `tributary` | `hydrorivers_connectivity` | `2,093` | `0` |
| `upstream_catchment` | `Wardha` | `tributary` | `hydrorivers_connectivity` | `1,697` | `0` |

---

## 3. Monitoring Station Metadata Quality

| Station | Code | River | Admin District | Source CRS | Coords | Verification Status | Historical Data Availability |
|---|---|---|---|---|---|---|---|
| `Bamni (balharsha)` | `INDOFLOODS-gauge-609` | `Wardha` | `Chandrapur` | `EPSG:4326` | `19.81, 79.38` | `verified_cwc` | INDOFLOODS `1965-12-01..2020-05-27` (`19,554` level, `19,350` streamflow); live CWC telemetry unlinked |
| `Pauni` | `INDOFLOODS-gauge-571` | `Wainganga` | `Bhandara (upstream Wainganga)` | `EPSG:4326` | `20.7947, 79.6478` | `verified_cwc` | INDOFLOODS `1964-09-21..2020-05-27` (`15,744` level, `15,032` streamflow); live CWC telemetry unlinked |
| `Ghugus` | `CWC-UNVERIFIED-GHUGUS` | `Wardha` | `Chandrapur (point location unverified)` | `NULL` | `NULL` | `unverified_location` | Telemetry listing only; public time series & coords unavailable |
| `Ashti` | `CWC-UNVERIFIED-ASHTI` | `Wainganga` | `Gadchiroli border (outside Chandrapur; location unverified)` | `NULL` | `NULL` | `unverified_location` | Telemetry listing only; public time series & coords unavailable |

---

## 4. Terrain, Proximity & Land-Cover Features (`locality_features`)

All features are stored separately from raw geometries in `locality_features` (`33,948` rows = `18` features across `1,886` localities) under `processing_version = "phase1_2_v1"`.

### Raster Specifications & Processing Rules
- **Terrain (`chandrapur_dem_glo30_32644.tif`):** `EPSG:32644`, `30 m × 30 m`, `NoData = -9999.0`, `bilinear` resampling during Phase 1.1 clip, `all_touched=True` padded-window extraction.
  - **Slope (`slope_mean_deg`):** Central/one-sided finite difference masking out any `-9999.0` NoData neighbor prior to `arctan(hypot(dz/dx, dz/dy))`, preventing boundary NoData cliff artifacts (`min = 0.2166°`, `avg = 1.6882°`, `max = 14.1959°`).
  - **Low-elevation band (`low_elevation_fraction`):** Fraction of valid pixels `<= 190.0 m` MSL (`min = 0.0`, `avg = 0.192`, `max = 1.0`). Explicitly documented as a physical elevation band and **NOT** a flood-risk prediction.
  - **DEM Coverage (`dem_valid_pixel_ratio`):** `1,791` localities have full `>= 0.99` valid coverage; `95` district-border localities have `partial_coverage` (`0.9482..0.9899`) due to district-clipped `-9999.0` margins; `0` missing.
- **Hydrological Proximity (PostGIS `EPSG:32644`):**
  - `dist_nearest_classified_river_m`: `0.0 m` to `2,983.6 m` (`avg = 232.16 m`).
  - `dist_nearest_mainstem_river_m`: `0.0 m` to `65,328.84 m` (`avg = 22,148.31 m`).
  - Explicitly documented as planar Euclidean proximity only — **NOT** a flood-risk measure.
- **Land Cover (`chandrapur_worldcover_2021_32644.tif`):** `EPSG:32644`, `10 m × 10 m`, `NoData = 0`, `nearest` resampling during Phase 1.1 clip, classes `{10, 20, 30, 40, 50, 60, 80, 90}`.
  - **Coverage (`worldcover_valid_pixel_ratio`):** `1,878` full `>= 0.99`, `8` partial border localities (`min = 0.9829`), `0` missing.
  - **Proportion Integrity Check:** Sum of `landcover_*` fractions per locality across all `1,886` polygons is **`min = 0.999998`, `avg = 1.000000`, `max = 1.000002`**.

---

## 5. Known Unresolved Issues

1. **Official LGD Village Reconciliation Remains Pending:** Portal CAPTCHA prevents automated download; operator-assisted CSV upload workflow is active and ready.
2. **Erai Tributary Naming Unverified:** HydroRIVERS lacks tributary names; Erai River cannot be labeled independently until an official CWC/WRIS named river vector dataset is verified.
3. **Unverified Station Locations:** `Ghugus` and `Ashti` coordinates remain `NULL`.
4. **Upstream Catchment Scope for Raster Features:** Terrain/WorldCover GeoTIFFs remain clipped to Chandrapur's district boundary (`EPSG:32644`); upstream basin runoff estimation will require broader catchment precipitation/runoff datasets in later phases.

