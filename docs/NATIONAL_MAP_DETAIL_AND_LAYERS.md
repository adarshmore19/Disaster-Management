# National Multi-Hazard Map Detail & Open GIS Layers

> **Frontend:** `apps/web/src/components/national/NationalMapView.tsx`  
> **Backend API:** `GET /api/v1/national/map/layers/{layer_name}` (`apps/api/app/modules/national/queries.py`)  
> **Source datasets:** `data/raw/national/layers/india_*.geojson`

## 1. Integrated Open India Base Layers

| Layer Key | Source & License | Clipped India Feature Count | Min Zoom | Visual Role |
|---|---|---|---|---|
| `rivers` | Natural Earth 10m Rivers & Lake Centerlines (Public Domain) | `102` river centerlines | `z >= 4.0` | National river corridor hydrology |
| `lakes` | Natural Earth 10m Lakes & Reservoirs (Public Domain) | `73` polygons | `z >= 4.0` | Major reservoirs & inland waterbodies |
| `roads` | Natural Earth 10m Roads (Public Domain) | `1,718` segments | `z >= 4.8` | Highway / corridor connectivity context |
| `railroads` | Natural Earth 10m Railroads (Public Domain) | `668` segments | `z >= 5.5` | Dashed rail corridor reference |
| `populated_places` | Natural Earth 10m Populated Places (Public Domain) | `214` settlements | `z >= 4.5` | Major city spatial anchors |
| `dem` (Optional Terrain) | Open Terrarium Elevation Tiles (`raster-dem` `hillshade`) | Streaming external tiles | All zoom | Optional topographic shading (non-blocking) |
| `district` (`ST_AsMVT`) | PostGIS `admin_units` (`736` Districts) | Vector tiles | `z >= 5.0` | Crisp district boundaries |

## 2. Operational & Historical Overlays

- **Historical Events (`nat-events`):** `EPSG:4326` GeoJSON points from `historical_disasters` with MapLibre clustering (`clusterMaxZoom: 6`) and opacity slider control. Events with verified open-license photo/satellite evidence receive gold stroke highlighting.
- **Cyclone Trajectories (`nat-tracks`):** NOAA IBTrACS North Indian Ocean storm track polylines.
- **Public Live Operations Overlays:** Non-sensitive GeoJSON layers from `/api/v1/incidents/geojson`, `/api/v1/shelters/geojson?verified_only=true`, and `/api/v1/road-closures/geojson?verified_only=true` (stockpile locations in `/api/v1/resources/geojson` stay redacted for unauthenticated visitors).
- **Interactive Controls:** State/District quick search fly-to dropdown, **Fly to Chandrapur Pilot**, **Reset India View**, **Fullscreen**, year lower-bound filter (`From Year`), and **With Verified Imagery** toggle.

