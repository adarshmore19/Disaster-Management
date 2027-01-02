# Historical Disaster Imagery & Evidence Gallery Architecture

> **Database Table:** `historical_disaster_images` (Migration `0009_historical_disaster_images.py`)  
> **Ingestion & Verification:** `apps/api/app/modules/national/ingestion.py` (`ingest_historical_disaster_images`, `stage_disaster_image`, `verify_disaster_image`)  
> **UI Component:** `apps/web/src/components/national/IncidentImageGallery.tsx`

## 1. Evidence Policy & Integrity Guarantees

1. **Zero Fabricated Imagery:** Only authentic, open-license imagery matching exact historical events in `historical_disasters` is ingested (`10` curated NASA AIRS/MODIS/ASTER, USGS Earthquake Program, Wikimedia Commons, and PIB India GODL-India records across `5` verified historical disasters).
2. **Honest Empty States:** Events without verified images (`2,114` of `2,119`) report `image_count = 0` and display `"No verified incident imagery available."` in the inspector — never generic stock placeholders.
3. **Strict Evidence Classifications:**
   - `EVENT_VERIFIED` — Direct photograph confirmed for the specific event & place
   - `SATELLITE_EVIDENCE` — Earth observation imagery (MODIS, AIRS, ASTER) captured during/immediately after the event
   - `EVENT_ASSOCIATED` — Secondary/associated documentation
   - `REGIONAL_CONTEXT` / `ILLUSTRATIVE_ONLY` / `UNVERIFIED`
4. **Officer Staging Workflow:** Newly staged attachments (`POST /api/v1/national/disasters/{id}/images`) enter as `verification_status="UNVERIFIED"` & `evidence_classification="UNVERIFIED"` and require explicit officer approval (`POST /api/v1/national/disasters/{id}/images/{image_id}/verify`, audit-logged).
5. **Local Asset Caching & Broken-Image Fallback:** Manifest imagery is cached locally in `apps/web/public/incident-media/` with SHA-256 deduplication and thumbnails (`_thumb.jpg`), paired with `is_broken` detection and React `<img onError>` fallback UI + original archive source links.

## 2. Ingested Verified Reference Set

| Event Code | Event Name | Attached Images | Classifications & Licenses |
|---|---|---|---|
| `IND-IBTRACS-2019116N02090` | Cyclone Fani (2019) | `1` (`fani_2019_nasa_airs.jpg`) | `SATELLITE_EVIDENCE` (NASA/JPL, Public Domain) |
| `IND-NGDC-EQ-5589` | 2001 Gujarat Bhuj Earthquake M7.6 | `3` (ASTER + USGS + Bhuj relief camp) | `SATELLITE_EVIDENCE`, `EVENT_VERIFIED` (Public Domain & CC BY-SA 4.0) |
| `IND-IBTRACS-2020136N10088` | Cyclone Amphan (2020) | `1` (`amphan_2020_modis.jpg`) | `SATELLITE_EVIDENCE` (NASA MODIS, Public Domain) |
| `IND-IBTRACS-2021133N10071` | Cyclone Tauktae (2021) | `2` (MODIS + Mumbai damage) | `SATELLITE_EVIDENCE`, `EVENT_VERIFIED` (Public Domain & CC0) |
| `IND-IBTRACS-2013281N12098` | Cyclone Phailin (2013) | `1` (`phailin_2013_modis.jpg`) | `SATELLITE_EVIDENCE` (NASA MODIS, Public Domain) |
| `IND-IBTRACS-2014279N11096` | Cyclone Hudhud (2014) | `2` (PIB India aerial + NASA MODIS) | `EVENT_VERIFIED`, `SATELLITE_EVIDENCE` (GODL-India & Public Domain) |

