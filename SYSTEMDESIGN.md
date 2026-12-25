# SYSTEMDESIGN.md — System Design

> This document describes intended product behavior and system contracts. It is a design baseline, not proof that the workflows are implemented.

## 1. Product objective

Help a district flood-control room convert existing flood forecasts and local reports into an explainable, reviewable action list.

Primary question:
**Which villages or wards need attention, in what order, and why?**

The console supports officers. It does not replace official warning authorities or emergency responders.

## 2. Roles and permissions

| Role | Read | Create / update | Approve / override |
|---|---|---|---|
| Control-room officer | Forecasts, estimates, reports, assignments and resources within district | Confirm reports, create assignments, update statuses | Review ranking, override recommendations with audit record |
| Administrator | Configuration and operational records as authorized | Manage users, roles, reference data and configuration | Administrative actions |
| Responder / partner assignee | Assigned tasks and necessary details | Update own task status and notes | No model or public-warning authority |
| NGO assignee | Assigned tasks and necessary details | Update assigned work | No separate portal or broad access by default |
| Read-only reviewer | Approved operational views | None | None |

Exact role names and permissions must be confirmed with the pilot organization. Backend authorization is mandatory.

## 3. Core workflows

### 3.1 Forecast ingestion
1. Select an approved provider/source.
2. Retrieve or import forecast data.
3. Validate required fields, geometry, units and timestamps.
4. Record provider, licence/access status, retrieval time, issue time, valid period and spatial coverage.
5. Mark stale or incomplete data clearly.
6. Preserve source reference and ingestion status.

A forecast without a trustworthy timestamp or understood units must not be treated as current operational evidence.

### 3.2 Village impact estimation
1. Select a forecast and supported event/time window.
2. Assemble only features available at the forecast issue time.
3. Join environmental and historical features to village polygons.
4. Run baseline and candidate models.
5. Store model version, feature version, forecast reference and run timestamp.
6. Produce village-level likelihood/score with uncertainty or limitations.
7. Display evidence and data freshness.

Do not describe likelihood as certainty or as an official warning.

### 3.3 Report intake and extraction
1. Operator enters or imports a report.
2. Store original text, reported time, received time and source type.
3. Remove/minimize personal details before external LLM processing.
4. Ask the LLM for structured fields: location, need, people count and urgency cues.
5. Validate schema and field types.
6. Display original text and extracted suggestions side by side.
7. Officer confirms, edits or rejects each field.
8. Preserve extraction model/provider metadata and confirmation history.

Missing facts must be `unknown` / null. The system must not guess.

### 3.4 Duplicate report grouping
1. Candidate reports are compared using location/time proximity and text similarity.
2. A clustering method such as DBSCAN may suggest groups.
3. The console shows why reports were grouped.
4. An officer confirms or rejects the suggested merge.
5. Original reports remain individually traceable.

No automatic destructive merge.

### 3.5 Priority ranking
1. Apply a visible, versioned scoring rubric agreed with responders.
2. Use evidence such as estimated impact, verified needs, time sensitivity and relevant vulnerability/context fields only where reliable and approved.
3. Show each score contribution and missing inputs.
4. Sort the worklist by score while allowing filtering.
5. Officer reviews, overrides or reorders.
6. Store the rubric version, score breakdown and override event.

The final rescue priority is a human decision. Do not let the LLM or ML model decide it.

### 3.6 Assignment and status
1. Officer selects a verified report or locality item.
2. Officer assigns it to a responder, partner organization or NGO assignee.
3. Officer records the task and any necessary resource allocation.
4. Assignee updates status.
5. Console shows current status and history.
6. Every assignment and status change is auditable.

Suggested status vocabulary (confirm with pilot users):
- `open`
- `reviewed`
- `assigned`
- `in_progress`
- `resolved`
- `closed`
- `cancelled`

### 3.7 Historical event replay
1. Select a historical flood event.
2. Reconstruct what data would have been available at each simulated decision time.
3. Run baseline and candidate impact estimation without future-data leakage.
4. Display ranked village outputs over the replay timeline.
5. Compare against historical affected-area labels.
6. Report missed villages, false alarms, calibration and lead time.
7. Record known label limitations and failures.

## 4. Data concepts / proposed entities

These are conceptual entities. Exact schema and identifiers depend on selected district data.

| Entity | Purpose | Important fields |
|---|---|---|
| `District` | Pilot administrative area | id, name, source |
| `Locality` | Village/ward unit | id, district_id, name, boundary geometry, source_id |
| `DataSource` | Data provider register | provider, dataset, licence, delay, coverage, access_status |
| `Forecast` | Forecast snapshot | source_id, issued_at, retrieved_at, valid_from, valid_to, geometry/value reference |
| `Observation` | Rainfall/river-level measurement | source_id, observed_at, location, value, unit, quality |
| `FloodEvent` | Historical event | id, event window, geography, evidence references |
| `FloodExtent` | Historical affected area | event_id, geometry/raster reference, label provenance |
| `ModelRun` | Reproducible inference/training run | model, version, feature_version, input_refs, created_at |
| `ImpactEstimate` | Locality prediction | model_run_id, locality_id, likelihood, uncertainty/status, explanation |
| `Report` | Original operator-entered report | id, original_text, reported_at, received_at, source_type, location |
| `ReportExtraction` | AI-proposed fields | report_id, provider/model, structured_fields, confidence, review_status |
| `ReportGroup` | Suggested duplicate cluster | id, method, member_report_ids, review_status |
| `PriorityRubric` | Versioned ranking rules | version, factors, weights/points, approver |
| `PriorityAssessment` | Locality/report ranking | rubric_version, score, breakdown, evidence_refs |
| `Resource` | Manually managed resource | type, availability/status, location if appropriate |
| `Assignment` | Work assigned to a person/org | target, assignee, assigned_by, status, timestamps |
| `AuditEvent` | Sensitive action history | actor, action, entity, before/after, reason, timestamp |

Do not persist derived fields without preserving their provenance and version.

## 5. API surface — conceptual

Final route names and payload schemas are to be defined during implementation. Suggested API groups:

| Area | Example operations |
|---|---|
| Geography | List districts/localities; retrieve boundaries |
| Data sources | Register source; inspect access status and freshness |
| Forecasts | Import/list forecast snapshots; inspect metadata |
| Observations | Import/list rainfall and river-level records |
| Impact | Start/retrieve model run; list locality estimates |
| Reports | Create/list report; retrieve original and extracted fields |
| Extraction review | Confirm, edit or reject proposed fields |
| Grouping | List suggested groups; confirm/reject group |
| Prioritization | Retrieve ranked list and score breakdown; retrieve rubric version |
| Assignments | Create assignment; update status; view history |
| Resources | List and manually update resource availability |
| Replay | Start replay; retrieve timeline and evaluation results |
| Audit | Retrieve authorized audit events |

All write operations require authentication, authorization, validation and audit handling where appropriate.

## 6. Data register requirements

For every dataset/provider, record:
- Provider and dataset name.
- Data type and format.
- Licence and permitted use.
- Access method and credentials requirement (never store secrets in the register).
- Geographic coverage.
- Temporal coverage and update cadence.
- Typical publication delay.
- Coordinate reference system and units.
- Quality limitations.
- Current access status: `unknown`, `requested`, `available`, `restricted`, `unavailable`.
- Last verified date and responsible owner.

Do not build a critical pipeline around a source until access and terms are confirmed.

## 7. Non-functional requirements

### Explainability
Every ranked item should expose its score breakdown, evidence references, data freshness and relevant model/rubric version.

### Reliability
Manual workflows must remain available if model or AI providers fail. Stale data must be clearly marked.

### Security and privacy
Enforce role permissions server-side. Minimize personal data. Protect precise locations and emergency reports. Log overrides and assignments.

### Auditability
Record who changed a report, confirmed extraction, changed a ranking, assigned a task or overrode a recommendation, and when.

### Performance
Set measurable response-time and map-rendering targets with pilot users after data volume is known. Do not invent targets prematurely.

### Accessibility and language
The AI intake should be evaluated on Hindi, English and relevant regional-language messages. Preserve original language text. UI language scope is not yet finalized.

### Resilience
Offline form entry and later synchronization are desired if feasible. Define conflict handling and data protection before implementation.

## 8. Safety and limitations

- This is a prototype decision-support tool.
- It is not an official warning source.
- Public warnings and evacuation orders remain with authorized agencies.
- The platform does not claim that any route is safe.
- A report entered into an unmonitored prototype is not a confirmed rescue request. Direct real emergencies to 112.
- The system must display missing data and uncertainty.
- AI-generated fields are suggestions until confirmed.
- Historical replay results do not establish operational readiness.

## 9. Acceptance criteria for a credible prototype

- One selected district is represented with validated locality boundaries.
- At least one historical flood event can be replayed with documented source data.
- A baseline model runs reproducibly on that event.
- Candidate ML model is evaluated using held-out events if sufficient labels exist.
- Forecast issue time and data availability are respected to prevent leakage.
- A control-room user can inspect a ranked list and explain its ordering.
- Reports can be entered manually and AI extraction can be confirmed/rejected.
- Assignments and status changes are recorded.
- Officer overrides are auditable.
- AI/ML failures do not disable manual workflows.
- Limitations and unsupported capabilities are visible in the product and documentation.
