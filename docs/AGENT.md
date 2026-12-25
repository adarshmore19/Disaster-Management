# AGENT.md — Instructions for All Coding Agents

## 0. Read order

Before making changes, read only these files first:
1. `docs/COSTCUT.md` — compact project context and hard constraints.
2. `docs/INFO.md` — current decisions, status and change history.
3. The relevant section of `docs/ARCHITECTURE.md`, `docs/SYSTEMDESIGN.md`, or `docs/DESIGN.md` for the task.
4. The relevant source files.

Do not scan the entire repository by default. Search narrowly for the symbol, route, schema or component needed.

## 1. Mission

Build **Phase 1: a district-level riverine Flood Action Console**. The system consumes existing forecasts and local data to estimate village-level flood impact, extract information from operator-entered reports, explain priority rankings and support officer-reviewed assignments.

The central question is:

> Which villages or wards need attention, in what order, and why?

The full India-wide multi-hazard disaster ecosystem is a later vision. Do not implement it in Phase 1.

## 2. Hard scope boundaries

### Build now
- One district, once selected.
- Riverine flood use case only.
- One web-based control-room console.
- Forecast ingestion from an accessible, permitted source.
- Rainfall, river-level, terrain, administrative-boundary and historical flood data where available.
- Village-level impact estimation.
- Rules/logistic-regression baseline and LightGBM/XGBoost candidate.
- GIS operations map.
- Transparent priority rubric.
- Simulated or operator-entered reports.
- LLM structured report extraction with human confirmation.
- Candidate duplicate grouping for human review.
- Manual assignments, resource list and status tracking.
- Historical event replay and evaluation.
- Audit log for officer overrides.

### Do not build now
- Citizen mobile app or separate NGO portal.
- India-wide rollout or multi-hazard models.
- Cyclone, landslide or wildfire functionality.
- Independent weather forecasting.
- Public warnings or evacuation orders.
- Live SOS dispatch unless a qualified responder partner explicitly agrees to monitor it.
- Family tracking.
- Route-safety recommendations. Shelter lists and verified road closures only.
- New sensor hardware/deployments.
- AI satellite damage assessment.
- Full digital twin/simulation engine.
- BLE relay, edge compute, Flutter, OR-Tools, microservices or Kubernetes.
- Background job infrastructure until an actual need is demonstrated.

For real emergencies, direct users to India's emergency number 112. The prototype must not imply that an unmonitored report is being acted upon.

## 3. Technical direction

Proposed baseline:
- Frontend: Next.js + TypeScript.
- Backend: FastAPI + Python.
- Data: PostgreSQL + PostGIS.
- Geospatial processing: GeoPandas.
- ML: LightGBM or XGBoost, compared with rules and logistic regression.
- AI: LLM for report extraction; later translation and verified-record summaries.
- Mapping: MapLibre or Leaflet, selected after a small implementation spike.

Do not assume every item has been installed or selected. Check the existing repository before adding dependencies. Prefer the simplest maintainable implementation.

## 4. Safety rules

1. AI/ML output is advisory. An authorized officer makes operational decisions.
2. Models must never issue public warnings or evacuation orders.
3. Rescue priority must come from a visible rubric agreed with responders, not an opaque model score.
4. LLM extraction must return `unknown` / null for missing facts. Never guess a location, person count or urgency.
5. Preserve original report text. Display extracted values as suggestions until confirmed.
6. Keep manual entry and forecast display functional when AI/ML services fail.
7. Display data source, timestamp, forecast age and model version.
8. Log every officer override with actor, time, previous value, new value and reason where available.
9. Remove personal details before sending text to an external LLM.
10. Do not expose personal or precise location data to users who do not need it.

## 5. ML rules

- The primary research task is village-level flood impact estimation.
- Candidate inputs: forecast, rainfall, river level, elevation, distance to river, land cover and historical flooding.
- Establish a simple rules baseline and a logistic-regression baseline where appropriate.
- Compare against LightGBM or XGBoost.
- Split evaluation by whole flood events. Do not randomly split neighbouring map cells from the same event across train and test.
- Report false alarms, missed affected villages, calibration and lead time.
- Avoid target leakage and features unavailable at the forecast issue time.
- Validate historical flood labels before selecting model complexity.
- If ML does not beat the baseline, ship the baseline and document the result. Never fabricate performance.

## 6. AI / LLM rules

- Primary task: convert unstructured Hindi, English or regional-language report text into structured fields such as location, need, number of people and urgency cues.
- Return schema-constrained JSON validated by the backend.
- Include confidence/uncertainty where supported.
- Show original text next to extracted output.
- Require an officer to confirm or edit extracted fields.
- Do not let the LLM assign final rescue priority.
- Duplicate grouping is a suggestion; an officer confirms merges.
- Situation summaries must cite source record IDs and be editable before sharing.
- Test each extracted field separately, especially location and urgency, on at least 200 synthetic or consented messages.
- Keep audio if voice transcription is later added; flag low-confidence transcription.

## 7. Engineering practices

- Inspect existing patterns before coding. Do not rewrite unrelated modules.
- Keep modules small and interfaces explicit.
- Validate all external input at API boundaries.
- Use migrations for database schema changes.
- Add tests for business logic, API validation, permissions and failure cases.
- Add tests for unknown/missing AI fields and malformed model output.
- Use typed interfaces and consistent naming.
- Never hardcode secrets, credentials, personal data or provider tokens.
- Add configuration through environment variables and document required variables in `.env.example`.
- Avoid adding dependencies for functionality already provided by the stack.
- Do not add a queue, cache, microservice or abstraction without a concrete requirement.
- Do not silently change product scope or data semantics.

## 8. Task workflow

For every task:
1. Identify the exact user-visible or system behavior being changed.
2. Read the relevant documentation and source files only.
3. State assumptions if any required product detail is unknown. Do not invent a district, provider, dataset or partner.
4. Propose the smallest coherent change.
5. Implement with tests.
6. Run relevant tests, linting and type checks available in the repository.
7. Report files changed, behavior changed, checks run, failures and remaining risks.
8. Update `INFO.md` when a decision, scope, dependency, data source, workflow or implementation status changes. Update other docs only where their content becomes stale.

## 9. Documentation update rules

- `README.md`: user-facing project overview, scope, setup and status.
- `AGENT.md`: persistent instructions and constraints for agents.
- `COSTCUT.md`: compact context only; keep it short and actionable.
- `ARCHITECTURE.md`: components, boundaries, stack and data flow.
- `SYSTEMDESIGN.md`: user workflows, data concepts, APIs, permissions and non-functional requirements.
- `INFO.md`: authoritative project memory, decisions, open questions and chronological change log.

When facts conflict, use this precedence:
1. Latest explicit user decision.
2. Latest dated entry in `INFO.md`.
3. `README.md` for current public scope.
4. `ARCHITECTURE.md` / `SYSTEMDESIGN.md` for technical detail.
5. Older notes and comments.

If a conflict cannot be resolved from these sources, stop and ask rather than guessing.

## 10. Definition of done

A task is not done merely because code compiles. Include:
- Tests or a clear reason tests could not be added.
- Validation and error handling.
- Permission and privacy implications.
- Documentation updates if behavior or decisions changed.
- A concise handoff with known limitations.

## 11. Current blockers

The district, river basin, responder contact, forecast-provider access, historical flood events and label availability are not yet confirmed. Do not build district-specific assumptions until these are resolved.
