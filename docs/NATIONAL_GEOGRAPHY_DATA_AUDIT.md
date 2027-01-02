# National Administrative Geography & Completeness Audit

## 1. Current Verified PostGIS Counts (`admin_units`, `EPSG:4326`)

| Tier | `admin_units.level` | Verified Row Count | Source & Identifier Coverage |
|---|---|---|---|
| **Country** | `country` | **1** (`IND` / India) | Union boundary derived cleanly in PostGIS from geoBoundaries ADM1 (`ST_MakeValid` + `ST_Union`). |
| **States / UTs** | `state` | **36** (All 28 States + 8 UTs) | `geoBoundaries v6 IND ADM1` (`CC BY 2.5 IN`), ISO 3166-2:IN codes, historical state aliases (e.g. Orissa/Odisha, Uttaranchal/Uttarakhand), geodesic `area_sq_km`. |
| **Districts** | `district` | **736** | `geoBoundaries v6 IND ADM2` (`ODbL 1.0`), parent-linked to 36 States/UTs; Chandrapur reconciled to `pilot_district_id = 4`. |
| **Subdistricts / Talukas** | `subdistrict` | **15** | Chandrapur District Pilot (`pilot_taluka_id`, transformed `EPSG:32644 -> EPSG:4326`). |
| **Villages / Localities** | `village` | **1,886** | Chandrapur District Pilot (`pilot_locality_id`, enriched against `data/raw/datameet/mh.csv` Census 2011 district `507` codes where matched). |

## 2. Boundary Lineage & Reorganization Support

The schema stores explicit temporal metadata (`valid_from`, `valid_to`, `is_current`, `version_tag`) and parent reorganization audit links in `admin_boundary_versions`:
- Documented initial reorganization seeds recorded:
  - **Telangana <- Andhra Pradesh** (`2014-06-02`, Andhra Pradesh Reorganisation Act, 2014).
  - **Ladakh <- Jammu & Kashmir** (`2019-10-31`, J&K Reorganisation Act, 2019).

## 3. Honest Coverage Gaps Beyond Chandrapur Pilot

- **Subdistricts & Villages Outside Chandrapur:** Intentionally **not fabricated**. `geoBoundaries` public API returns HTTP 404 for `IND ADM3`; Local Government Directory (`lgdirectory.gov.in`) uses CAPTCHA/dynamic forms, and DataMeet national pan-India village shapefiles vary by state licensing. On disk, `data/raw/datameet/mh.csv` (`48,108` rows) provides Maharashtra Census tabular code crosswalks without pan-India geometries.
- **Post-2023 New District Splits:** States with recent district reorganizations (e.g., Rajasthan, Madhya Pradesh, Assam) remain represented at their `geoBoundaries v6` 736-district baseline until official updated shapefiles are supplied through the `admin_units` versioning workflow.
- **LGD Official Code Mapping:** Native `lgd_code` column exists across all `admin_units` and populates dynamically as official LGD bulk CSVs are supplied.

