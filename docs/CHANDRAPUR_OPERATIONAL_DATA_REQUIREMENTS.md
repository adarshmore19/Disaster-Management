# Chandrapur District Operational Data Requirements & Import Specification

**Target Pilot Region:** Chandrapur District, Maharashtra (`lon 78.0–81.2`, `lat 18.4–21.3` / `EPSG:32644` `E 200,000–600,000`, `N 2,000,000–2,400,000`)  
**Supported Formats:** UTF-8 CSV (header row required) and GeoJSON `FeatureCollection`  
**Import Pipeline:** Two-stage `POST /api/v1/operations/imports/preview` -> explicit officer `POST /api/v1/operations/imports/{batch_id}/approve` (`/imports` console)

---

## 1. Mandatory Provenance & Integrity Rules

1. **Zero Fabrication Rule:** When official Chandrapur district shelters, inventories, road closures, or phone numbers are absent, leave tables empty (`0` rows) or fields `NULL`. Never populate synthetic placeholder capacities, coordinates, or emergency contacts as live district data.
2. **Test Data Isolation:** Any synthetic drill fixture MUST set `is_test_data=true`; test rows are excluded from default live KPIs, listings, and GeoJSON layers unless `include_test_data=true` is explicitly requested, and cannot be mixed with real resources in assignments.
3. **Timestamped Verification:** Uploaded records remain `unverified` (`shelters.operational_status="unverified"`, `road_closures.status="reported"`) unless both an explicit `last_verified_at` timestamp AND an authorized `incidents:verify` officer approval are recorded.
4. **Coordinate & CRS Safeguard:** Accepts explicit `EPSG:4326` (`lon/lat`) or `EPSG:32644` (`easting/northing` / `x/y`). Coordinates falling outside Chandrapur's spatial envelope (catching common `(lat, lon)` swaps) are rejected during Preview with row-specific error reports.
5. **Duplicate Detection:** Both intra-file duplicates and collisions against existing DB records are flagged in `duplicate_details` during Preview before publishing.

---

## 2. Category Schema Contracts (All 9 Categories)

| # | Category ID | Target DB Model | Required Columns / Properties | Optional Validated Fields | Source / Data Owner |
| --- | --- | --- | --- | --- | --- |
| 1 | `shelters` | `shelters` | `name` (>=2 chars), `address` (>=4 chars), `capacity` (int `0..100000`) | `current_occupancy` (`<= capacity`), `facility_type`, `has_medical`, `has_water`, `has_food`, `has_electricity`, `lon`/`lat` or UTM `x`/`y` | Chandrapur DDMA / Tahsil Office / PWD |
| 2 | `ambulances` | `response_resources` (`boat`/`ambulance`) | `name` (>=2 chars), `responsible_organization` (or import `source_organization`) | `quantity` (`>=0`), `unit`, `location`/`current_location`, `lon`/`lat` | District Health Office / 108 EMS / Red Cross |
| 3 | `rescue_boats` | `response_resources` (`boat`) | `name`, `responsible_organization` | `quantity`, `unit` (`vessel`), `location`, `lon`/`lat` | SDRF / NDRF / District Commandant Home Guards |
| 4 | `fire_rescue_vehicles` | `response_resources` (`rescue_vehicle`) | `name`, `responsible_organization` | `quantity`, `unit`, `location`, `lon`/`lat` | Chandrapur Municipal & MIDC Fire Brigades |
| 5 | `medical_facilities` | `response_resources` (`medical_supplies`) | `name`, `responsible_organization` | `quantity` (beds/kits), `unit`, `location`, `lon`/`lat` | Civil Hospital Chandrapur / Rural PHCs |
| 6 | `rescue_personnel` | `response_resources` (`personnel`) | `name` (team identifier), `responsible_organization` | `quantity` (headcount), `unit` (`responders`), `location`, `lon`/`lat` | SDRF / Police / Revenue / Trained Volunteer Desks |
| 7 | `emergency_supplies` | `response_resources` (`food_supplies` \| `water_supplies` \| `medical_supplies` \| `rescue_equipment`) | `name`, `responsible_organization` | `subcategory`, `quantity`, `unit`, `location`, `lon`/`lat` | District Supply Officer / Civil Supplies Godowns |
| 8 | `road_closures` | `road_closures` | `road_identifier` (>=2 chars), `reason` (>=3 chars) | GeoJSON `Point` / `LineString` (validated `shapely.is_valid`), `lon`/`lat`, `evidence_reference` (`http`/`https`/doc ref only; `javascript:`/`data:` rejected) | PWD Maharashtra / National Highways / Traffic Police |
| 9 | `control_room_contacts` | `control_room_contacts` | `organization`, `role_title` | `contact_name`, `phone_number` (`^[0-9+\-\s()]{5,32}$`), `alternate_phone`, `email`, `taluka_scope` | Chandrapur District Collectorate / EOC |

---

## 3. Verification Procedure Before Publishing

1. Duty Officer or Admin obtains CSV/GeoJSON extract from authoritative Chandrapur agency and records exact `source_organization` and verification timestamp (`last_verified_at`).
2. Upload payload via `/imports` (`POST /api/v1/operations/imports/preview`). Inspect:
   - `file_checksum_sha256` (exact raw text SHA-256)
   - `validation_errors` (half-coordinates, negative capacity, invalid topology, Chandrapur bounding-box violations)
   - `duplicate_details` (`intra_file` or `existing_db` conflicts)
3. Correct upstream file errors if `invalid_rows > 0`, or review preview sample.
4. Authorized Officer (`ddma_officer` / `control_room_operator` / `admin`) triggers explicit approval (`POST /api/v1/operations/imports/{batch_id}/approve`) with `approval_note`, writing an append-only `operations.import_published` event to `audit_events`.

---

## 4. Current Chandrapur Missing-Data Register

Verified empty operational tables in Chandrapur live PostGIS (`is_test_data = false`, excluding test fixtures):
- **`shelters`:** `0` verified district emergency shelters (awaiting official Collectorate/Revenue taluka shelter list).
- **`response_resources`:** `0` registered ambulances, boats, fire vehicles, medical stocks, personnel rosters, or supply caches.
- **`road_closures`:** `0` active closure reports (reminder: absence of closure records **never** implies any road or bridge is safe).
- **`control_room_contacts`:** `0` published district officer contacts (persistent **India Emergency 112** notice remains visible across all routes).

