# Data Quality, Deduplication & Verification Report

## 1. Epistemic Verification Principles Enforced in Code

1. **Missing Metrics Never Coerced to Zero:** `deaths`, `injuries`, `missing_persons`, `displaced_population`, `affected_households`, `affected_villages`, `agricultural_damage_ha`, `livestock_losses`, and `economic_loss_usd_thousands` remain nullable (`NULL` in SQL -> `Not reported` in UI). Across the `2,119` ingested events, **all meteorological (`1,432`) and wildfire (`134`) rows keep `deaths = NULL`** because IBTrACS and EONET do not report fatality counts.
2. **Geographic Containment Without Fabrication:** Event attribution uses PostGIS `ST_Contains(admin_units.geom, point)`. Events inside ADM2 map to `district_verified` (`1,438`); offshore/border events remain `approximate_location` (`673`). District events are **never** stamped onto all 1,886 villages.
3. **Deduplication With Conflict Preservation:** Merging USGS M>=5.0 against NOAA NGDC merged `344` overlapping earthquake records into single `HistoricalDisaster` events while preserving both agency payloads in `historical_disaster_sources` and setting `conflicting_reports_flag = true` on `16` divergent records.
4. **Human-Supervised Publish & Rollback:** CSV/GeoJSON uploads validate against `hazard_taxonomy` and `admin_units` in `EVIDENCE_REVIEW` stage before officer RBAC approval (`incidents:verify`) publishes records, with single-click exclusive-record rollback + `audit_events` logging.

