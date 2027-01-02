# National Branding & Geographic Scope (`India -> State -> District -> Pilot`)

> **Primary identity:** SentinelAI — National Disaster Intelligence Platform  
> **Regional pilot:** Chandrapur District, Maharashtra (Godavari Basin · `EPSG:32644` + `EPSG:4326`)

## 1. Platform vs. Regional Pilot Hierarchy

SentinelAI positions **India** as the primary geographic and operational identity across `BRAND_CONFIG` (`apps/web/src/lib/brand.ts`), navigation (`apps/web/src/components/ConsoleShell.tsx`), hero (`apps/web/src/features/overview/components/OverviewHero.tsx`), and Operations Command (`apps/web/src/features/operations/OperationsOverviewView.tsx`).

**Chandrapur** is explicitly preserved as the verified high-resolution **Regional Flood Digital Twin & Hydrological Pilot**, rather than the platform-wide title:

| Administrative Tier | Geographic Coverage Verified in PostGIS (`admin_units`) | Storage / Display |
|---|---|---|
| Country | `1` (`India`) | `EPSG:4326` |
| States & Union Territories | `36` (`28` States + `8` UTs) | `EPSG:4326` + GeoJSON / MVT |
| Districts | `736` District polygons | `EPSG:4326` + `ST_AsMVT` |
| Subdistricts / Talukas | `15` (Chandrapur district only) | `EPSG:4326` + `EPSG:32644` |
| Villages / Localities | `1,886` (Chandrapur district only) | `EPSG:4326` + `EPSG:32644` |

## 2. Explicit Coverage Honesty

- Neither APIs nor frontend views claim nationwide village boundaries outside Chandrapur.
- `GET /api/v1/operations/overview` accepts `state_code` filtering and returns `geographic_scope.village_coverage_note` stating exact national state/district counts alongside Chandrapur pilot village counts.
- `NationalMapView` displays zoom-tier notices clarifying when zoom enters local inspection bands (`z >= 9.5`) that village boundaries exist solely for Chandrapur until LGD/Census national village polygons are supplied.

