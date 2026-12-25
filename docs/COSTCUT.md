# COSTCUT.md — Compact Agent Context

Read this first. It is the short version of the project contract.

## Mission
Build a **single-district, riverine Flood Action Console**. It consumes existing flood forecasts and answers: **which villages/wards need attention, in what order, and why?**

## Phase 1 scope
- One district: **not selected yet**.
- Riverine floods only.
- One web console for a district control room.
- Consume existing CWC / Google Flood Hub forecasts only if access, coverage and licence are verified.
- Supporting data: rainfall, river levels, terrain/elevation, distance to river, land cover, administrative boundaries, historical flood extents.
- Village-level impact estimation.
- GIS operations map, not a digital twin.
- Operator-entered/simulated reports.
- LLM extracts report fields; officer confirms.
- Duplicate groups are suggestions, not automatic merges.
- Transparent priority rubric; officer decides.
- Manual resource assignment and status tracking.
- Historical event replay and evaluation.
- Offline form with later sync only if feasible.

## Stack direction
Next.js + TypeScript | FastAPI + Python | PostgreSQL + PostGIS | GeoPandas | LightGBM/XGBoost | rules/logistic baseline | LLM for report extraction | MapLibre or Leaflet.

Add Redis/Celery only when needed. Check repository before adding dependencies.

## Never implement in Phase 1
India-wide rollout, multiple hazards, citizen mobile app, separate NGO portal, family tracking, live unmonitored SOS dispatch, public warnings, evacuation orders, route-safety claims, new sensors, AI damage assessment, BLE, edge compute, Flutter, OR-Tools, microservices, Kubernetes, full digital twin.

Real emergencies: direct to **112** unless an authorized responder partner has agreed to monitor the system.

## Safety invariants
- Human officer makes operational decisions.
- Models do not issue public warnings or evacuation orders.
- Rescue priority uses a visible responder-approved rubric.
- Missing facts = `unknown` / null. Never hallucinate location or headcount.
- Preserve original report; officer confirms extraction.
- Show source, timestamp, forecast age and model version.
- Log every officer override.
- Remove personal details before external LLM calls.
- Manual workflow must survive AI/ML failure.

## ML rules
Primary research contribution: village-level flood impact likelihood.
Compare rules + logistic baseline with LightGBM/XGBoost.
Hold out whole flood events, not random map cells.
Measure missed villages, false alarms, calibration and lead time.
Prevent temporal leakage: only use data available at forecast issue time.
If ML does not beat baseline, report it and use baseline.

## AI rules
LLM extracts location, need, people count and urgency cues from Hindi/English/regional text.
Validate structured output. Show source text. Officer confirms.
Never decide rescue priority. Never guess missing values.
Test fields separately on >=200 synthetic or consented messages.

## 90-day gates
W1–2: five responder interviews, district and data access.
W3–4: data pipeline, map layers, baseline on one past event.
W5–7: impact model and held-out event tests.
W8–9: console, rubric, assignments; mock task completed.
W10–11: extraction, grouping, summaries; field error rates.
W12: historical replay and drill.
W13: fixes and write-up.

## Unknowns — do not invent
District, river basin, responder partner, exact forecast feed, data licences, historical events, label quality, success thresholds, final map library and deployment target.

## Agent protocol
Read `INFO.md` for latest decisions. Read only relevant docs/source. Make smallest change. Test. Update `INFO.md` for any decision/status change. Report changed files, tests, failures and risks.
