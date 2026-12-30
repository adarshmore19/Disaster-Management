1	# INFO.md — Project Memory, Decisions and Change Log
2	
3	> **Purpose:** This is the compact source of truth for project context. Agents should read this file instead of searching the full conversation history. Update it whenever a decision, scope, data source, architecture choice or implementation status changes.
4	
5	## 1. Project identity
6	
7	**Platform name:** SentinelAI (adopted 30 Dec 2026, superseding the 25 Dec rejection)  
8	**Active Phase 1 / Phase A deployment:** Chandrapur Flood Action Console  
9	**Historical note:** Earlier Phase 0/1.2 docs used "District Flood Action Console" exclusively while "SentinelAI" was temporarily rejected; the 30 Dec 2026 Phase A architectural mandate re-established **SentinelAI** as the platform identity for multi-hazard, multi-region growth, starting with Chandrapur riverine flood intelligence.  
10	**Current phase:** Phase A Consolidation (Phases 0–1.2 verified + Phase 1.3 foundation remediated).  
11	**Long-term vision:** Multi-hazard, multi-region SentinelAI disaster intelligence and emergency coordination platform.
12	
13	## 2. One-paragraph project summary
14	
15	A web-based decision-support console for one district control room. It consumes existing flood forecasts and combines them with local geographic, hydrological and historical information to estimate which villages or wards may be affected, rank where attention is needed, and help authorized officers coordinate response actions.
16	
17	## 3. Current approved direction
18	
19	The user explicitly chose to follow the revised plan first and work on the original broader plan afterward.
20	
21	### Phase 1 — do now
22	- One district.
23	- Riverine flood only.
24	- One web operations console.
25	- Use existing forecasts rather than build a forecast model.
26	- Candidate forecast sources: CWC and Google Flood Hub, subject to access, licensing and data-quality checks.
27	- Estimate local impact, starting at village level.
28	- Use historical flood extents for labels/evaluation where reliable.
29	- GIS operations map, not a digital twin.
30	- Simulated or operator-entered reports until an authorized responder agrees to monitor the workflow.
31	- LLM report extraction with officer confirmation.
32	- Transparent priority rubric and human decision.
33	- Simple resource list, manual assignment and status.
34	- Shelter list and verified road closures only; no route-safety claims.
35	- Offline form with later sync if feasible.
36	- Historical event replay and model evaluation.
37	- No public warnings from our models; authorized agencies retain that role.
38	
39	### Phase 2 — long-term vision, not current implementation
40	The original broad disaster management ecosystem remains the long-term goal:
41	- India-wide, multi-region coverage.
42	- Multi-hazard capability, potentially floods, cyclones, landslides and other hazards.
43	- Citizen mobile app.
44	- Government command centre.
45	- NGO coordination experience.
46	- Broader rescue and resource coordination.
47	- Family safety features.
48	- Advanced digital twin/simulation.
49	- Smart evacuation planning.
50	- Offline-first emergency communications.
51	- AI-assisted damage assessment and recovery.
52	
53	Do not build Phase 2 features during Phase 1 unless the user explicitly changes scope.
54	
55	## 4. Why the scope changed
56	
57	Original ambition was an India-wide platform for citizens, government and NGOs that predicts disasters and supports response/recovery. The revised plan narrows the prototype to a concrete operational gap:
58	
59	**Existing forecasts do not automatically become a prioritized local action list.**
60	
61	The revised product asks which villages or wards need attention, in what order and why. This makes the first release more feasible and gives it a measurable research question.
62	
63	## 5. Functional scope
64	
65	| Capability | Phase 1 status |
66	|---|---|
67	| Existing flood forecast ingestion | Planned; provider access not confirmed |
68	| Rainfall and river-level data | **IN PROGRESS** (Phase 1.3) |
69	| Terrain, elevation and river-distance features | Planned; data availability to validate |
70	| Historical flood extents | Required for evaluation; label quality unknown |
71	| Village-level flood impact model | Core research task; not yet built/validated |
72	| Rules baseline | Must build |
73	| Logistic-regression baseline | Must build if data supports it |
74	| LightGBM/XGBoost | Candidate model |
75	| GIS operations map | Planned |
76	| Operator-entered/simulated report intake | Planned |
77	| LLM structured extraction | Must build |
78	| Translation | Should build |
79	| Duplicate report grouping | Should build; human-confirmed |
80	| Situation briefing from verified records | Should build |
81	| Voice transcription | Later |
82	| Photo tagging | Later |
83	| Priority rubric | Human-defined, transparent; officer decides |
84	| Manual resource list and assignment | Planned |
85	| Shelter list / verified road closures | Limited scope |
86	| Offline form and sync | Desired if feasible |
87	| Historical replay | Core evaluation/demo |
88	| AI satellite damage assessment | Deferred |
89	| Public warnings / evacuation orders | Explicitly prohibited for project models |
90	
91	## 6. Model design
92	
93	### ML meaning in this project
94	Models trained on numeric and geospatial data to estimate measurable outcomes.
95	
96	**Primary task:** Flood impact estimation at village level.
97	
98	Candidate:
99	- LightGBM or XGBoost.
100	
101	Inputs:
102	- Forecast.
103	- Rainfall.
104	- River level.
105	- Elevation.
106	- Distance to river.
107	- Land cover.
108	- Past flooding.
109	
110	Output:
111	- Likelihood that each village may be affected during a defined event/time window.
112	
113	Baselines:
114	- Transparent rules.
115	- Logistic regression, where suitable.
116	
117	Evaluation:
118	- Hold out whole flood events, not random map cells.
119	- Report missed villages, false alarms, calibration and lead time.
120	- Compare at the same number of villages flagged.
121	- If ML does not beat the baseline, use the baseline and report the result honestly.
122	
123	Main risk:
124	- Historical labels. Radar passes may miss flood peaks or struggle in built-up areas. Validate label quality before committing to model complexity.
125	
126	### AI meaning in this project
127	Pretrained language/speech models that read and write information, with human review.
128	
129	| Task | Model | Priority |
130	|---|---|---|
131	| Report extraction | LLM extracts location, need, number of people and urgency cues | Must build |
132	| Voice intake | Speech-to-text | Later |
133	| Translation | LLM or translation model | Should build |
134	| Situation summary | LLM drafts shift briefing from verified records, citing record IDs | Should build |
135	| Photo tagging | Vision model suggests tags; never verification | Later |
136	
137	AI safeguards:
138	- Show original text.
139	- Officer confirms extracted fields.
140	- Keep audio if voice notes are later introduced.
141	- Flag low-confidence transcription.
142	- Original language text remains visible alongside translations.
143	- Missing information is `unknown`; never guess location or headcount.
144	- Remove personal details before sending text to an external model provider.
145	- Test extraction on at least 200 synthetic or consented messages; measure each field separately, especially location and urgency.
146	
147	## 7. Technology direction
148	
149	Current proposed stack:
150	- Next.js + TypeScript.
151	- FastAPI + Python.
152	- PostgreSQL + PostGIS.
153	- GeoPandas.
154	- LightGBM / XGBoost; rules and logistic baseline.
155	- LLM provider adapter for report extraction.
156	- MapLibre or Leaflet (not yet selected).
157	- Add a job queue only when needed. Redis/Celery are optional, not a mandatory initial dependency.
158	
159	Explicitly deferred from Phase 1:
160	- Flutter.
161	- Edge infrastructure.
162	- OR-Tools.
163	- BLE.
164	- Microservices.
165	- Full digital twin.
166	- Kubernetes unless a future need is demonstrated.
167	
168	## 8. Operational workflow
169	
170	1. Load official or Flood Hub forecasts and record their age.
171	2. Ingest supporting rainfall, river, terrain and historical flood data.
172	3. Estimate which villages/roads may be affected.
173	4. Receive operator-entered or simulated reports.
174	5. AI extracts report details.
175	6. A visible rubric ranks localities and requests, showing reasons.
176	7. An officer verifies, overrides or assigns.
177	8. The system records status.
178	9. A briefing can be drafted from verified records.
179	
180	Important limitations:
181	- Direct real emergencies to 112 until an authorized responder agrees to monitor the platform.
182	- No public warnings from project models.
183	- No unsupported route-safety claims.
184	- No autonomous rescue-priority decisions.
185	
186	## 9. 90-day delivery plan
187	
188	| Period | Work | Gate |
189	|---|---|---|
190	| Weeks 1–2 | Interview five flood responders, choose district, confirm data access | User contact and usable historical flood data |
191	| Weeks 3–4 | Map layers, pipeline, baseline | Baseline runs on one past flood |
192	| Weeks 5–7 | Impact model and held-out event testing | Clear result against baseline |
193	| Weeks 8–9 | Console, rubric, assignments | Officer/responder completes mock task |
194	| Weeks 10–11 | Extraction, grouping, summaries | Field-by-field error rates measured |
195	| Week 12 | Historical replay and drill | Failures logged |
196	| Week 13 | Fixes and write-up | Limitations documented |
197	
198	Success targets must be agreed with users in week 2, before seeing final test results.
199	
200	## 10. Decision log
201	
202	| Date / period | Decision or change | Status |
203	|---|---|---|
204	| Earlier project discussions | Broad AI-powered disaster management platform; flood-first, India-wide, multiple user groups | Superseded as Phase 1 scope; retained as long-term vision |
205	| Earlier project discussions | Citizen app, government dashboard, NGO portal; broad prediction, rescue, evacuation, family safety, resource and damage-assessment capabilities | Long-term vision, not Phase 1 |
206	| Earlier project discussions | Project was called "SentinelAI" | Superseded (see 30 Dec 2026 entry) |
| 30 Dec 2026 | Phase A Multi-Agent Architecture, Design System & Engineering Consolidation: re-adopted **SentinelAI** platform identity (`Chandrapur Flood Action Console` pilot), created `design.md` + 4 specialist reviews + `PHASE_A_ARCHITECTURE_DECISIONS.md`, switched to `Geist` + `Geist Mono`, Control-Room Dark + Daylight Light themes, `motion/react` single engine, decomposed `GeographyWorkspace` into `features/geography/`, fixed `WeatherChart` without `recharts`, remediated Phase 1.3 models/sync ingestion/read-only API + Alembic `0004_hydromet_foundation`, and corrected `HASE_1_3_ACCEPTANCE_REPORT.md` | `TESTED` |
207	| 25 Dec 2026 | Revised plan proposed a one-district riverine Flood Action Console | Current Phase 1 plan |
208	| 25 Dec 2026 | Consume existing forecasts rather than build a forecast model; estimate local impact | Current direction |
209	| 25 Dec 2026 | Replace "digital twin" with GIS operations map | Current direction |
210	| 25 Dec 2026 | Simulated/operator-entered reports until a responder partner agrees to monitor | Current safety boundary |
211	| 25 Dec 2026 | Remove family safety, BLE, separate NGO portal, AI satellite damage assessment and unsupported route-safety claims from Phase 1 | Current scope boundary |
212	| 25 Dec 2026 | Human officer decides; no public warnings from project models; log every officer override | Current safety requirement |
213	| 25 Dec 2026 | User approved following revised plan first, then returning to the original broader plan | Explicit user decision |
214	| 25 Dec 2026 | Phase 0 foundation implemented (`apps/api`, `apps/web`, `packages/shared-types`, `docker-compose.yml`, Alembic PostGIS migration `0001_enable_postgis`, CI workflows) | `IMPLEMENTED` |
215	| 25 Dec 2026 | Phase 0.1 database integration gate closed: `flood-console-postgis` (`PostgreSQL 16.4`, `PostGIS 3.4`) healthy; `alembic upgrade head` -> `0001_enable_postgis`; full `pytest` (`12 passed`) & live browser `/ready` verification passed | `TESTED` |
216	| 25 Dec 2026 | Phase 1.0 pilot selection confirmed: **Chandrapur District, Maharashtra** (Godavari basin; Wardha, Wainganga, Erai rivers; village/locality granularity; riverine flood impact & decision support). Data availability audit recorded in `docs/DATA_SOURCE_REGISTER.md` | `APPROVED` (audit complete) |
217	| 25 Dec 2026 | Phase 1.1 Chandrapur geography & GIS foundation implemented (`0002_chandrapur_gis_foundation`, `1` district, `15` talukas, `1,886` localities in `EPSG:32644`, `2,261` HydroRIVERS segments, `4` station metadata records, clipped Copernicus DEM 30m & ESA WorldCover 10m rasters, `/api/v1/geography/*` endpoints, and MapLibre `/map` UI) | `TESTED` |
218	| 25 Dec 2026 | Phase 1.2 Geographic Data Quality, River Attribution & Hydrological Features Log (25 Dec 2026) | `TESTED` |
219	
220	## 11. Current unknowns / blockers
221	
222	Do not invent answers to these:
223	1. ~~Which district?~~ **Resolved (25 Dec 2026):** Chandrapur District, Maharashtra (`Census 2011 code: 509`; `LGD code: 473`; `15` talukas; `~1,791–1,838` villages).
224	2. ~~Which river basin and flood type details?~~ **Resolved (25 Dec 2026):** Godavari basin — Wardha, Wainganga, and Erai rivers (riverine flooding only).
225	3. Which five responders or operational users can be interviewed (including Chandrapur DDMA / revenue / SDRF contacts)?
226	4. Which historical flood events have reliable **village-level** labels? *(Note: `IFI v3` confirms 66 district-level Chandrapur records through 2023, and Sentinel-1 GRD covers Aug 2020, Jul–Aug 2022, Jul 2023, and Jul 2024, but village-level inundation polygons or official DDMA village lists must still be derived/verified.)*
227	5. Can CWC (live/archival Bamni, Ghugus, Pauni, Ashti, Erai) and/or Google Flood Hub API data be accessed for Chandrapur via formal request / waitlist approval?
228	6. What are the licence terms, delays, spatial coverage and refresh cadence? *(Partially resolved in `docs/DATA_SOURCE_REGISTER.md`; note `SHRUG` and `IFI v3` carry `CC BY-NC-*` non-commercial restrictions while DataMeet `ODbL`, Copernicus DEM `CC BY 4.0`, ESA WorldCover `CC BY 4.0`, and INDOFLOODS `CC BY 4.0` are permissive.)*
229	7. Are village-level historical flood labels available and trustworthy? *(Open critical blocker — Sentinel-1 12-day revisit post-Dec 2021 may miss short flood peaks; official DDMA village lists require formal request.)*
230	8. What forecast horizon should the model target?
231	9. What success thresholds will users accept?
232	10. ~~Which map library and deployment environment will be selected?~~ **Map library resolved (25 Dec 2026):** **MapLibre GL JS** (`maplibre-gl`, BSD-3-Clause) selected over Leaflet for WebGL handling of 1,886+ Chandrapur polygons and expression-based overlays; deployment environment remains local Docker Compose for dev (`production` target open).
233	11. Is offline sync required for the prototype or only a stretch goal?
234	
235	## 12. Data register template
236	
237	For each dataset, record:
238	- Provider / owner:
239	- Dataset:
240	- Licence / permitted use:
241	- Access method:
242	- Geographic coverage:
243	- Temporal coverage:
244	- Update cadence / publication delay:
245	- Coordinate reference system:
246	- Units:
247	- Quality limitations:
248	- Access status (`unknown`, `requested`, `available`, `restricted`, `unavailable`):
249	- Last verified:
250	- Notes:
251	
252	## 13. Change log maintenance protocol
253	
254	Whenever scope, architecture, data source, model, safety rule or implementation status changes:
255	1. Add a dated entry to the decision log.
256	2. Update the relevant scope/status table.
257	3. Update README and architecture/system design if affected.
258	4. Keep superseded decisions for history; mark them superseded rather than deleting context.
259	5. Distinguish proposed, approved, implemented, tested and deployed states.
260	
261	Recommended status vocabulary:
262	- `PROPOSED`
263	- `APPROVED`
264	- `IN_PROGRESS`
265	- `IMPLEMENTED`
266	- `TESTED`
267	- `DEPLOYED`
268	- `DEFERRED`
269	- `REJECTED`
270	- `BLOCKED`
271	
272	## 14. Source-of-truth rule
273	
274	This file summarizes project decisions from conversations and the revised plan document dated 25 December 2026. It is not proof that software, data integrations, models or partnerships already exist.
275	
276	If a future user decision conflicts with this file, the latest explicit user decision wins. Update this file immediately and retain the old decision in the change log as superseded.
277	
278	---
279	
280	## 15. Phase 0 Implementation Log (25 Dec 2026)
281	
282	### Status Summary
283	- **Phase 0 Foundation:** `IMPLEMENTED` (unit-tested and built locally; live PostgreSQL/PostGIS runtime test `BLOCKED` until Docker daemon is available).
284	- **Phase 1–6 Domain Capabilities:** `NOT_STARTED` (only module boundary packages exist under `apps/api/app/modules/`).
285	
286	### Confirmed Technical Choices
287	- Backend: Python `3.12.14` managed via `uv`, FastAPI (`create_app()`), `pydantic-settings`, SQLAlchemy 2.x, GeoAlchemy2, Alembic, `psycopg[binary]`, Ruff, mypy (`strict = true`), pytest.
288	- Frontend: Next.js `15.5.31` (App Router), React `19.3.1`, TypeScript `5.9.3` (`strict: true`), Tailwind CSS `3.4.19`, Zod `3.25.76`, ESLint `9.39.5`, Vitest `3.2.7` + Testing Library, managed via `pnpm` workspace.
289	- Infrastructure: Modular monolith without Redis, Celery, Kubernetes, or S3/MinIO; GitHub Actions CI workflows for backend and frontend.
290	
291	### Provisional Defaults Recorded
292	- Monorepo layout: `apps/api`, `apps/web`, `packages/shared-types`, `infrastructure/docker`, `data/{raw,processed}`, `docs/INDEX.md`, `scripts/`.
293	- Core 6 Markdown documents preserved in repository root (instead of moving) to keep all relative links and agent read order intact.
294	- PostgreSQL + PostGIS Docker image pinned provisionally to `postgis/postgis:16-3.4` in `docker-compose.yml`.
295	- Default operational mode set to `simulation` with persistent **112** notice in both `/api/v1/health` and UI banner.
296	- Default `CORS_ORIGINS=["http://localhost:3000"]`; `DEBUG=false` enforced in production.
297	
298	### Key Files Created
299	- Root: `.gitignore`, `.env.example`, `docker-compose.yml`, `pnpm-workspace.yaml`, `docs/INDEX.md`, `scripts/smoke_check.py`, `.github/workflows/{backend-ci.yml,frontend-ci.yml}`, `infrastructure/docker/init-postgis.sql`.
300	- Shared contracts: `packages/shared-types/{package.json,src/index.ts}`.
301	- Backend (`apps/api/`): `.python-version`, `pyproject.toml`, `uv.lock`, `alembic.ini`, `migrations/env.py`, `migrations/versions/0001_enable_postgis.py`, `app/{main.py,core/*,db/*,schemas/*,services/*,api/v1/*,models/*,modules/*}`, `tests/{conftest.py,test_config.py,test_errors.py,test_health_and_readiness.py,test_db_integration.py}`.
302	- Frontend (`apps/web/`): `package.json`, `next.config.ts`, `tsconfig.json`, `tailwind.config.ts`, `postcss.config.mjs`, `eslint.config.mjs`, `vitest.config.ts`, `src/{app/*,components/*,lib/*,types/*,__tests__/*}`.
303	
304	### Verification Executed (25 Dec 2026)
305	- `POSTGRES_PASSWORD=validate_only docker compose config`: passed.
306	- `uv run --directory apps/api ruff check .`: passed.
307	- `uv run --directory apps/api mypy app`: passed (`28 source files`).
308	- `uv run --directory apps/api pytest -m "not integration" -v`: `11 passed, 1 deselected` (DB integration test deselected).
309	- `pnpm --filter flood-action-console-web lint`: passed (`eslint .`, 0 errors/warnings).
310	- `pnpm --filter flood-action-console-web typecheck`: passed (`tsc --noEmit`).
311	- `pnpm --filter flood-action-console-web test`: passed (`2 files, 5 tests`).
312	- `pnpm --filter flood-action-console-web build`: passed (`next build` on Node `v26.15.0`).
313	- `uv run --directory apps/api python ../../scripts/smoke_check.py`: passed (`health=ok ready=unavailable web=200`).
314	- `uv run --directory apps/api pytest -m integration -v` and `alembic upgrade head`: **BLOCKED** (local Docker daemon not running; `/var/run/docker.sock` missing).
315	
316	### Known Blockers & Next Milestone
317	- Local Docker daemon must be started (or a PostgreSQL + PostGIS instance provisioned) to run `alembic upgrade head` and `pytest -m integration`.
318	- Domain blockers listed in Section 11 (pilot district, river basin, responder contacts, forecast source licensing, historical flood labels) remain unresolved.
319	- **Next milestone:** Phase 1 — data register, geography boundaries, and GIS foundation (plus verifying live PostGIS connection once Docker is running).
320	
321	---
322	
323	## 16. Phase 1.0 Chandrapur Pilot & Data Availability Audit (25 Dec 2026)
324	
325	- **Confirmed Pilot Scope:** State `Maharashtra`, District `Chandrapur` (Census 2011 code `509`, LGD code `473`, `15` talukas, `1,828` rows in DataMeet `mh.csv`), Basin `Godavari`, Rivers `Wardha`, `Wainganga`, and `Erai`, Granularity `Village/locality`, Objective `Historical flood impact estimation and decision support`. Data availability audit recorded in `docs/DATA_SOURCE_REGISTER.md` | `APPROVED` (audit complete) |
326	- **Verified Immediately Accessible Datasets (`VERIFIED_ACCESS` / `API_AVAILABLE`):**
327	  - Village boundaries: DataMeet `indian_village_boundaries` (`mh.csv` = `1,828` Chandrapur rows, `mh1.geojson`, `mh2.geojson`, `ODbL`).
328	  - Terrain & land cover: Copernicus DEM GLO-30 (`N19_00_E079_00` on AWS S3, `CC BY 4.0`) and ESA WorldCover (`10 m` on AWS S3, `CC BY 4.0`).
329	  - Historical flood metadata & stations: `INDOFLOODS` (`10.5281/zenodo.14584654`, `CC BY 4.0` — includes **Bamni/Balharsha** on Wardha with `35` events up to `2013-08-01` and **Pauni** on Wainganga with `242` events up to `2005-09-15`; **Ghugus** and **Ashti` absent); `India Flood Inventory v3` (`10.5281/zenodo.4742142`, `CC BY-NC-4.0` — `66` district-level Chandrapur records through `2023-09-09`, no village polygons); Copernicus Data Space OData API (`SENTINEL-1` GRD scenes verified for Aug–Sep 2020 [`4`], Jul–Aug 2022 [`6`], Jul 2023 [`2`], Jul 2024 [`2`]).
330	- **Key Feasibility & Gap Conclusions:**
331	  1. **Boundaries, DEM, Land Cover, Rainfall:** Feasible immediately (`DataMeet` / `LGD` / `Copernicus GLO-30` / `ESA WorldCover` / `IMD 0.25°`).
332	  2. **Biggest Gap #1 — Village-level flood labels:** No ready-made, verified village-level historical flood extent dataset for recent Chandrapur floods (2020–2024) is directly downloadable; labels must be derived/cross-checked from Sentinel-1 SAR scenes + Bhuvan flood layers + official DDMA village lists (via `chanda.nic.in` / formal DDMA request).
333	  3. **Biggest Gap #2 — Post-2013/2020 sub-daily river levels & forecasts:** `INDOFLOODS` flood events end in `2005` (Pauni) and `2013` (Bamni); `India-WRIS` failed standard TLS verification (`CERTIFICATE_VERIFY_FAILED`); `CWC FFS` has no documented public historical API; `Google Flood Hub` requires waitlist approval. Formal CWC/NWIC access and Flood Hub waitlist submission are required for 2020–2024 river levels and forecasts.
334	  4. **Whole-event holdout feasibility:** Conditionally feasible across >=3 distinct events (e.g., Aug 2020, Jul–Aug 2022, Jul 2023 / Jul 2024) **only after** village-level flood labels and corresponding river-level/dam-release records are acquired and validated.
335	
336	
337	## 17. Phase 1.1 Geography & GIS Foundation Log (25 Dec 2026)
338	
339	- **Status:** `TESTED` (Alembic migration `0002_chandrapur_gis_foundation`, PostGIS import, API integration tests, MapLibre `/map` UI tests, and live Playwright browser verification passed).
340	- **Map Library Decision:** Selected `maplibre-gl` (`6.23.1`, BSD-3-Clause) with local worker bundling (`public/maplibre-gl-worker.mjs`) and offline-resilient neutral vector canvas + optional OSM tile toggle.
341	- **Imported PostGIS Counts (`EPSG:32644` storage with GiST spatial indexes):**
342	  - `data_sources`: `5` immutable source records with SHA-256 checksums.
343	  - `districts`: `1` (`Chandrapur`, `11,360.2571 km²`).
344	  - `talukas`: `15` (Census 2011 sub-districts `4064`–`4078`).
345	  - `localities`: `1,886` (`4` repaired via `shapely.make_valid` for ring self-intersection; `0` rejected; `73` unnamed polygons typed `unassigned_polygon`; `18` `mh.csv` rows missing geometry in `mh1.geojson`).
346	  - `river_segments`: `2,261` HydroRIVERS v1.0 segments (`name = NULL`, uninvented).
347	  - `monitoring_stations`: `4` (`Bamni (balharsha)` & `Pauni` verified CWC; `Ghugus` & `Ashti` `unverified_location` with `NULL` coords).
348	  - `raster_datasets`: `2` clipped `EPSG:32644` GeoTIFF derivatives (`chandrapur_dem_glo30_32644.tif` 30m, `chandrapur_worldcover_2021_32644.tif` 10m).
349	- **LGD Reconciliation Blocker:** Official `lgdirectory.gov.in` and `mahavillages.mahabhumi.gov.in` bulk downloads are CAPTCHA-gated; localities remain `unreconciled_no_lgd` (`lgd_code = NULL`) until an operator exports `data/raw/lgd_chandrapur_villages.csv`.
350	- **Full Pipeline Documentation:** Recorded in [`GIS_DATA_PIPELINE.md`](GIS_DATA_PIPELINE.md).
351	
352	---
353	
354	## 18. Phase 1.2 Geographic Data Quality, River Attribution & Hydrological Features Log (25 Dec 2026)
355	
356	- **Status:** `TESTED` (Alembic migration `0003_quality_features_attr`, river attribution, upstream catchment import, station quality updates, `locality_features` extraction, unit + live PostGIS integration tests, frontend Vitest + Next.js build, and live API/CORS/web server smoke check all passed).
357	- **Administrative Reconciliation Workflow:** Implemented UTF-8 LGD CSV schema validation (`parse_lgd_csv`), explicit `exact`/`probable`/`ambiguous`/`unmatched` matching rules (`reconcile_villages`), DB run & decision tracking (`lgd_reconciliation_runs`, `lgd_reconciliation_decisions`), manual confirm/reject endpoints preserving original geometry without silent merging, and downloadable JSON/CSV reconciliation reports (`/api/v1/geography/reconciliation/report`). Current live DB snapshot: `BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED` (`1,886` locality polygons, `73` unnamed polygons, `21` rows across `7` duplicate Census codes, `142` rows across `45` duplicate name/taluka groups, `0` LGD codes confirmed). Console labels updated to **"Locality polygons"** while unreconciled.
358	- **River Attribution & Upstream Catchment Scope:** Imported `3,899` HydroRIVERS upstream catchment segments (`hydrological_scope = "upstream_catchment"`) reaching Bamni (`41195109`) and Pauni (`41169277`), bringing `river_segments` to **`6,160` segments**.
359	- **Monitoring Station Quality:** Updated `monitoring_stations` with `admin_district`, `source_crs`, `historical_data_availability`, and `last_verified_at`; `Ghugus` and `Ashti` retain `NULL` coordinates (`unverified_location`).
360	- **Terrain, Proximity & Land-Cover Features:** Extracted and persisted **`33,948` feature rows** (`18` features across `1,886` localities under `processing_version = "phase1_2_v1"`) into `locality_features` with full provenance.
361	- **Verification Executed (25 Dec 2026):**
362	  - `uv run --directory apps/api alembic upgrade head` (`0003_quality_features_attr`): passed.
363	  - `uv run --directory apps/api ruff check .` & `uv run --directory apps/api mypy app` (`41` source files): passed.
364	  - `uv run --directory apps/api pytest -v`: **`27 passed`** (`22` unit + `5` live PostGIS integration tests).
365	  - `pnpm --dir apps/web lint` (`0` errors), `typecheck`, `test -- --run` (`7` passed across `3` files), `build` (Next.js `15.5.31`): all passed.
366	  - Live runtime verification (`uvicorn` + `next start`): `/api/v1/health` `200`, `/api/v1/ready` `200` (PostGIS `3.4`), `/api/v1/geography/reconciliation/summary` `200`, CORS `http://localhost:3000`, `WEB /` `200`, `WEB /map` `200`, `/maplibre-gl-worker.mjs` `200`.
367	- **Full Technical Report:** Created [`GEOGRAPHIC_DATA_QUALITY.md`](GEOGRAPHIC_DATA_QUALITY.md).
368	- **Remaining Blockers & Next Milestone:** Official LGD village CSV remains pending manual CAPTCHA export; `Erai` river naming & `Ghugus`/`Ashti` coordinates remain unverified; village-level historical flood labels and post-2013/2020 hydro-met/rainfall datasets remain open for **Phase 1.3 / Phase 2**.
369	
370	---
371	
372	## 19. DESIGN.md UI Redesign — Visual Direction B ("Duty Officer Control Desk") (25 Dec 2026)
373	
374	- **Status:** `TESTED` (Implemented per approved [`DESIGN.md`](DESIGN.md) proposal and user choices; static checks, unit tests, production build, and live Playwright responsive/theme/cursor audit passed).
375	
376	## 20. CI PostGIS Integration Seeding & Isolation Fix (25 Dec 2026)
377	
378	- **Status:** `TESTED` (Root cause resolved in CI workflow, synthetic fixtures, `conftest.py`, `mypy .` typing, and isolated integration tests).
379	
380	---
381	
382	## 21. Documentation Consolidation into `docs/` (25 Dec 2026)
383	
384	- **Decision:** Consolidated `AGENT.md`, `ARCHITECTURE.md`, `COSTCUT.md`, `DESIGN.md`, `INFO.md`, and `SYSTEMDESIGN.md` from the repository root into `docs/`, retaining only [`../README.md`](../README.md) in the root directory. Updated cross-links across `README.md`, `docs/INDEX.md`, `docs/AGENT.md`, and `docs/INFO.md`.
385	
386	---
387	
388	## 22. Phase 1.3 Status (Remediated in Phase A)
389	
390	**Phase 1.3: Hydrometeorological Data Foundation — `TESTED` (Schema, Sync Adapters & Read-Only APIs Ready; External Datasets Pending)**
391	
392	- **Objective:** Establish provenance-tracked storage, sync ingestion, read-only APIs, and chart UI for rainfall, river observations, historical flood events, and Sentinel-1 metadata without fabricating data.
393	- **Implemented:** Models (`apps/api/app/models/hydrometeorology.py`), Alembic `0004_hydromet_foundation`, sync area-weighted/gauge/event/satellite adapters (`apps/api/app/modules/hydrometeorology/`), read-only `/api/v1/hydrometeorology/*` endpoints, and accessible SVG `WeatherChart.tsx`.
394	- **Blockers:** CWC/NWIC historical data access, NASA GPM credentials, IMD rainfall download, Google Flood Hub waitlist, Chandrapur DDMA village lists, and official LGD CSV export.
395	
396	---
397	
398	## 23. Phase A Multi-Agent Architecture & Design Consolidation (30 Dec 2026)
399	
400	- **Status:** `TESTED` (All 4 specialist reviews, unified decisions, controlled backend/GIS/frontend implementation, PostGIS `0004` migration + `alembic check`, unit + PostGIS integration tests, frontend lint/typecheck/tests/build, and Playwright responsive/theme visual audit passed).
401	- **Authoritative Specs:** Root [`../design.md`](../design.md), [`PHASE_A_ARCHITECTURE_DECISIONS.md`](PHASE_A_ARCHITECTURE_DECISIONS.md), and [`PHASE_A_COMPLETION_REPORT.md`](PHASE_A_COMPLETION_REPORT.md).
402	- **Next Milestone:** Do **not** start Phase 1.4 automatically; await project-owner review of Phase A deliverables and external data access acquisition (LGD CSV, IMD/GPM/CWC, DDMA village flood labels).
403	
404	*This section will be updated as implementation progresses.*