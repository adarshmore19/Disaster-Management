# Data Source Register — Chandrapur Pilot (Phase 1.0)

> **Pilot geography:** Chandrapur District, Maharashtra, India (Godavari Basin; Wardha, Wainganga, and Erai rivers)  
> **Audit date:** 25 December 2026  
> **Rule:** Statuses reflect **actual observed verification** as of the audit date. A dataset is never marked `VERIFIED_ACCESS` merely because a webpage exists.

## Status Definitions

| Status | Meaning |
|---|---|
| `VERIFIED_ACCESS` | Endpoint/API or file listing directly queried and verified accessible in this audit |
| `PUBLIC_DOWNLOAD` | Public portal confirmed reachable (`HTTP 200`); specific Chandrapur files not yet bulk-downloaded/parsed |
| `API_AVAILABLE` | Programmatic API documented and endpoint reachable (`HTTP 200` or official API registration flow) |
| `REQUEST_REQUIRED` | Formal application, waitlist approval, registration, or government request required before access |
| `DISCOVERED_NOT_VERIFIED` | Documented in literature or portals, but Chandrapur coverage, downloadability, or API stability not yet verified |
| `UNAVAILABLE` | Direct endpoint/host unreachable, DNS failure, or TLS/access failure observed |

---

## 1. Administrative Geography, Population & Base Layers

| Dataset | Provider | Geographic coverage | Temporal coverage | Resolution | Access method | License | Status |
|---|---|---|---|---|---|---|---|
| Indian Village Boundaries (`mh.csv`, `mh1.geojson`, `mh2.geojson`) | Data{Meet} Community (`datameet/indian_village_boundaries`) | Maharashtra (`48,108` rows in `mh.csv`; `1,828` CSV rows & `1,886` `mh1.geojson` features for Chandrapur Census `509`) | Census 2011 baseline (with 2001 mapping) | Village polygons (GeoJSON, `EPSG:4326` -> `EPSG:32644`) | GitHub API / Raw HTTPS (`github.com/datameet/indian_village_boundaries/tree/master/mh`); ingested in Phase 1.1 (`sha256:236554cc...`) | ODbL (Open Data Commons Open Database License) | `VERIFIED_ACCESS` |
| SHRUG Village Polygons & 2011 PCA (`shrid`) | Development Data Lab (DDL) | All India (`>500,000` villages; includes Maharashtra / Chandrapur) | 1991, 2001, 2011 harmonized | Village/town polygons (`shrid`) + Census PCA demographics | Portal bulk download (`https://www.devdatalab.org/shrug_download/`) | **CC BY-NC-SA 4.0** (non-commercial + ShareAlike; commercial use requires separate licence) | `PUBLIC_DOWNLOAD` |
| Local Government Directory (LGD) Codes & Directories | Ministry of Panchayati Raj (MoPR), Govt. of India / MAH LGD | All India (Chandrapur LGD district code `473`; `15` talukas; `1,838` LGD villages) | Current / continuously updated | Tabular administrative hierarchy (District/Taluka/GP/Village) | Portal bulk export (`https://lgdirectory.gov.in/downloadDirectory.do`, `https://mahavillages.mahabhumi.gov.in/`) — **CAPTCHA-gated**; requires manual operator download | Government Open Data / Official public directory | `REQUEST_REQUIRED` |
| Survey of India (SoI) Administrative & Village Boundary Database | Survey of India, Dept. of Science & Technology | India / Maharashtra | Official reference | Authoritative administrative & village boundaries | Online Maps Portal (`https://onlinemaps.surveyofindia.gov.in/`) | SoI / National Geospatial Policy terms (registration/portal download) | `DISCOVERED_NOT_VERIFIED` |
| MRSAC Cadastral / Revenue Boundaries | Maharashtra Remote Sensing Application Centre (MRSAC) | Maharashtra / Chandrapur | State revenue records | Cadastral / village revenue boundaries | Formal request / state agency framework (`mrsac.gov.in`) | Government / agency approval | `REQUEST_REQUIRED` |
| Census 2011 Primary Census Abstract (PCA) & DCHB Chandrapur | Office of the Registrar General & Census Commissioner, India | Chandrapur District (`2,204,307` population; `~1,791–1,792` census villages) | 2011 Census | Village / ward / town tabular statistics | Census portal / SHRUG open package | Govt. of India open census tables (via Census portal) / CC BY-NC-SA 4.0 via SHRUG | `PUBLIC_DOWNLOAD` |

---

## 2. Hydrological Data (River Levels, Discharge, Forecasts)

| Dataset | Provider | Geographic coverage | Temporal coverage | Resolution | Access method | License | Status |
|---|---|---|---|---|---|---|---|
| INDOFLOODS v1 (`metadata_indofloods.csv`, `floodevents_indofloods.csv`, catchment shapefiles) | HydroSense Lab, IIT Delhi (via Zenodo `10.5281/zenodo.14584654`) | Covers **Bamni (Balharsha)** (`INDOFLOODS-gauge-609`, Wardha, `19.81°N 79.38°E`) and **Pauni** (`INDOFLOODS-gauge-571`, Wainganga, `20.7947°N 79.6478°E`); **Ghugus & Ashti absent** | Station metadata `1964/1965–2020-05-27`; flood events stop at `2005-09-15` (Pauni, `242` events) & `2013-08-01` (Bamni, `35` events) | Event-level peak WL, peak Q, duration, catchment attributes (no post-2020 raw daily series) | Zenodo REST API / direct file download (`https://zenodo.org/records/14584654`) | **CC BY 4.0** | `VERIFIED_ACCESS` |
| CWC Flood Forecasting Portal (`ffs.india-water.gov.in`) | Central Water Commission (CWC), Ministry of Jal Shakti | Godavari / Wardha / Wainganga forecasting stations (e.g., **Bamni/Balharsha** WL `171.50m` / DL `174.00m` / HFL `176.45m`; **Pauni** WL `226.73m` / DL `227.73m` / HFL `237.12m`; **Bhandara**; **Ghugus** & **Ashti** telemetry) | Near-real-time / operational monsoon window | Sub-daily / hourly telemetry & 1–5 day stage forecasts (no public historical archive API) | Web portal (`https://ffs.india-water.gov.in/`) | Govt. of India / CWC public advisory portal (no documented open API licence) | `DISCOVERED_NOT_VERIFIED` |
| India-WRIS Surface Water / River Level & Discharge | CWC & National Water Informatics Centre (NWIC) | Godavari basin & Maharashtra CWC stations | Multi-decade archival (subject to station availability) | Daily manual & hourly telemetry | Portal (`https://indiawris.gov.in/wris/`) — **direct HTTPS probe failed TLS issuer verification (`CERTIFICATE_VERIFY_FAILED`)** | National Water Data Policy (attribution; unclassified non-commercial; restricted data requires clearance) | `DISCOVERED_NOT_VERIFIED` |
| National Water Data Portal (NWIC) APIs | National Water Informatics Centre (NWIC) | All-India surface water & hydromet stations | Historical + telemetry (station-dependent) | Daily / hourly time series | Web portal & API catalog (`https://nwdp.nwic.gov.in/`) | Govt. of India / NWIC data policy | `DISCOVERED_NOT_VERIFIED` |
| CWC Formal Hydro-Met Archival Data Request | Central Water Commission (MCO Nagpur / CWC HQ) | Specific station daily/hourly series (Bamni, Ghugus, Pauni, Ashti, Erai inflow/outflow) | Full multi-year historical record | Daily / hourly gauge & discharge | Hydrological Data Request Form + Secrecy Undertaking to CWC Chief Engineer | Restricted / formal research & govt undertaking | `REQUEST_REQUIRED` |
| Google Flood Forecasting API & GRRR Reanalysis | Google Research (`Flood Hub`) | Global / India (spatial search via `SearchGaugesByArea` over Wardha/Wainganga; gauge confidence varies) | Live 7-day forecast + GRRR reanalysis (`1981–2025`) | Gauge-point daily forecast + return periods | Google Cloud API after **API Waitlist Form approval** | **CC BY 4.0** (once waitlist approved) | `REQUEST_REQUIRED` |

---

## 3. Historical Flood Events & Inundation Labels

| Dataset | Provider | Geographic coverage | Temporal coverage | Resolution | Access method | License | Status |
|---|---|---|---|---|---|---|---|
| Copernicus Sentinel-1 GRD SAR Archive (`SENTINEL-1`) | ESA / EU Copernicus Data Space Ecosystem (CDSE) | Verified scenes over Chandrapur (`79.30°E, 19.95°N`): `4` scenes (Aug–Sep 2020), `6` (Jul–Aug 2022), `2` (Jul 2023), `2` (Jul 2024) | 2014–present (`12`-day revisit after Dec 2021 S1B outage until S1C) | `10 m` IW GRD C-band SAR (requires SAR water classification & validation) | CDSE OData REST API (`https://catalogue.dataspace.copernicus.eu/odata/v1/Products`); download requires free CDSE account | Copernicus Free, Full and Open Data Policy (attribution required) | `API_AVAILABLE` |
| India Flood Inventory v3 (`India_Flood_Inventory_v3.csv`) | HydroSense Lab, IIT Delhi & IMD (via Zenodo `10.5281/zenodo.4742142`) | **66** Chandrapur records (`Districts = Chandrapur`), including `2021-09-20`, `2022-08-09`, `2022-09-11`, `2023-07-18/19/23`, `2023-09-09` | 1967–2023 (version-dependent) | **District-level only** (`Location` blank and `District_Flooded_Area` null on recent Chandrapur rows; no village polygons) | Zenodo REST API / direct file download (`https://zenodo.org/records/4742142`) | **CC BY-NC-4.0** (non-commercial) | `VERIFIED_ACCESS` |
| Chandrapur District Disaster Management Portal (`chanda.nic.in`) | District Collectorate / DDMA Chandrapur (NIC S3WaaS) | Chandrapur District | Current GRs, DDMA structure, 2022–26 assistance rates, June 2023 continuous rain GR | PDF circulars & district plans (`14` PDFs on portal; village-by-village annual flood lists require DDMA/Revenue request) | Web portal (`https://chanda.nic.in/en/disaster-management/`); note `chandrapur.nic.in` failed DNS lookup | Public Govt. of India portal; official village lists via DDMA/RTI | `PUBLIC_DOWNLOAD` (for GRs) / `REQUEST_REQUIRED` (for village lists) |
| Bhuvan NRSC Maharashtra Flood Maps & Bhuvan-NHP | NRSC / ISRO | Maharashtra / Godavari Basin | Annual aggregated flood layers (`2003–2020+`) + NHP early warning | State/basin raster/WMS flood masks (coarse/regional; peak-capture caveats) | Web portal / WMS (`https://bhuvan.nrsc.gov.in/disaster.php`, `https://bhuvan.nrsc.gov.in/nhp`) | GODL (Government Open Data License - India) | `DISCOVERED_NOT_VERIFIED` |
| Copernicus Global Flood Monitoring (GFM) & GloFAS | EU Copernicus Emergency Management Service (CEMS) | Global (includes Wardha/Wainganga) | Near-real-time Sentinel-1 flood product + GloFAS archives | `20 m` GFM flood mask; `0.05°/0.1°` GloFAS runoff | CEMS viewer / CDS / registered API | Copernicus Open Access (free registration) | `DISCOVERED_NOT_VERIFIED` |
| Global Flood Database (Tellman et al., 2021) | Cloud to Street / DFO / Google Earth Engine | Global (`913` MODIS-derived events) | **2000–2018 only** (misses 2020–2024 floods) | `250 m` MODIS (often misses narrow river corridors & short peaks under cloud) | GEE (`GLOBAL_FLOOD_DB/MODIS_EVENTS/V1`) / HDX | CC BY 4.0 / CC BY-NC 4.0 (platform-dependent) | `DISCOVERED_NOT_VERIFIED` |
| Chandrapur Legacy Domain (`chandrapur.nic.in`) | NIC / District Portal | Chandrapur | — | — | DNS resolution failed (`Name or service not known`; canonical site is `chanda.nic.in`) | — | `UNAVAILABLE` |

---

## 4. Rainfall, Terrain, Land Cover & River Networks

| Dataset | Provider | Geographic coverage | Temporal coverage | Resolution | Access method | License | Status |
|---|---|---|---|---|---|---|---|
| Copernicus DEM GLO-30 (`copernicus-dem-30m`) | ESA / EU Copernicus (via AWS Open Data S3) | Downloaded & clipped `4` tiles (`N19E078`, `N19E079`, `N20E078`, `N20E079`) to Chandrapur (`EPSG:32644`) | Static (TanDEM-X 2010–2015 acquisition) | `~30 m` (1 arc-second COG; `sha256:1116a3de...` mosaic) | Public AWS S3 (`https://copernicus-dem-30m.s3.amazonaws.com/`) | **CC BY 4.0** | `VERIFIED_ACCESS` |
| ESA WorldCover v100 / v200 | ESA (via AWS Open Data S3) | Downloaded & clipped `N18E078` 2021 v200 tile to Chandrapur (`EPSG:32644`) | 2020 (`v100`), 2021 (`v200`) | `10 m` (11 land-cover classes, GeoTIFF; `sha256:7afa1d12...` clip) | Public AWS S3 (`https://esa-worldcover.s3.eu-central-1.amazonaws.com/`) | **CC BY 4.0** | `VERIFIED_ACCESS` |
| IMD `0.25° × 0.25°` Daily Gridded Rainfall | India Meteorological Department (CRS Pune) | All India (covers Chandrapur) | 1901–present (daily) | `0.25°` (~25 km) NetCDF / binary | IMD Pune portal (`https://www.imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html`) | Free for academic, research & non-commercial use with attribution (Pai et al., 2014) | `PUBLIC_DOWNLOAD` |
| NASA/JAXA GPM IMERG (V07) | NASA GES DISC / JAXA | Global (`60°N–60°S`) | 2000–present (half-hourly / daily) | `0.1°` (~10 km) | NASA Earthdata Login (`disc.gsfc.nasa.gov`) or GEE | NASA Open Data Policy (attribution; free registration) | `REQUEST_REQUIRED` (free account) |
| HydroSHEDS / HydroRIVERS | WWF / HydroSHEDS | Imported **`6,160`** segments (`2,261` Chandrapur + `0.25°` bbox; `3,899` upstream Wardha/Wainganga catchment segments anchored at Bamni/Pauni; `EPSG:32644`) | Static (derived from SRTM) | Vector river network (15 arc-sec conditioning) | Downloaded `HydroRIVERS_v10_as_shp.zip` (`90.51 MB`, `sha256:29780b0a...`) & DAG-attributed (`Wardha`/`Wainganga`/`Pranhita`; `107` unclassified) | Free for scientific, educational & commercial use per HydroSHEDS License Agreement | `VERIFIED_ACCESS` |
| Bhuvan LULC 50k / 10k | NRSC / ISRO | Maharashtra / Chandrapur | 2005–06, 2011–12, 2015–16 (50k); SIS-DP (10k) | `1:50,000` / `1:10,000` | Bhuvan Thematic Services (`https://bhuvan-app1.nrsc.gov.in/thematic/thematic/index.php`, login/clip-and-ship or WMS) | GODL | `REQUEST_REQUIRED` (portal login) |
| NASA SRTMGL1 (30 m) / NASADEM | NASA LP DAAC / OpenTopography | Global (covers Chandrapur) | Static (2000) | `30 m` (1 arc-second) | NASA Earthdata Login / OpenTopography API | NASA Open Data Policy | `REQUEST_REQUIRED` (free account) |

