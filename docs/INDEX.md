# Project Documentation Index

`README.md` and `design.md` live at the repository root; architecture reviews, governance, data, and QA Markdown files live inside `docs/`:

- [`../README.md`](../README.md) — User-facing overview, Phase 1 scope, setup, and status
- [`../design.md`](../design.md) — Authoritative SentinelAI product & design system specification
- [`COSTCUT.md`](COSTCUT.md) — Compact agent context and hard constraints
- [`INFO.md`](INFO.md) — Project memory, decisions, open blockers, and change log
- [`AGENT.md`](AGENT.md) — Persistent engineering rules and safety boundaries
- [`ARCHITECTURE.md`](ARCHITECTURE.md) — Modular monolith architecture and data flow
- [`SYSTEMDESIGN.md`](SYSTEMDESIGN.md) — Workflows, entities, API surface, and non-functional requirements
- [`DESIGN.md`](DESIGN.md) — Earlier Phase 0/1 visual system template (superseded by [`../design.md`](../design.md))
- [`DESIGN_AUDIT.md`](DESIGN_AUDIT.md) — Phase A frontend UI & accessibility audit
- [`BACKEND_ARCHITECTURE_REVIEW.md`](BACKEND_ARCHITECTURE_REVIEW.md) — Phase A backend architecture review (`apps/api`)
- [`FRONTEND_ARCHITECTURE_REVIEW.md`](FRONTEND_ARCHITECTURE_REVIEW.md) — Phase A frontend architecture review (`apps/web`)
- [`GIS_DATA_ARCHITECTURE_REVIEW.md`](GIS_DATA_ARCHITECTURE_REVIEW.md) — Phase A GIS, remote sensing & data quality review
- [`PHASE_A_ARCHITECTURE_DECISIONS.md`](PHASE_A_ARCHITECTURE_DECISIONS.md) — Unified Checkpoints 3–4 decisions and restructuring plan
- [`PHASE_A_COMPLETION_REPORT.md`](PHASE_A_COMPLETION_REPORT.md) — Phase A verification, Rust foundation addendum, and handoff
- [`PHASE_B_COMPLETION_REPORT.md`](PHASE_B_COMPLETION_REPORT.md) — Phase B event-specific ML dataset, training, explainability & UI report
- [`PHASE_C_COMPLETION_REPORT.md`](PHASE_C_COMPLETION_REPORT.md) — Phase C Chandrapur Flood Digital Twin & Playwright audit report
- [`PHASE_D_IMPLEMENTATION_PLAN.md`](PHASE_D_IMPLEMENTATION_PLAN.md) — Phase D Emergency Operations, RBAC & Coordination blueprint
- [`PHASE_D_COMPLETION_REPORT.md`](PHASE_D_COMPLETION_REPORT.md) — Phase D Emergency Operations, RBAC, GIS integration & Playwright E2E report
- [`PHASE_D1_OPERATIONAL_READINESS_AUDIT.md`](PHASE_D1_OPERATIONAL_READINESS_AUDIT.md) — Phase D.1 audit of auth, locking, observability, GIS, and data readiness
- [`PHASE_D1_SECURITY_REVIEW.md`](PHASE_D1_SECURITY_REVIEW.md) — Phase D.1 password rotation, session fixation, RBAC matrix & XSS/SQLi review
- [`PHASE_D1_E2E_DRILL_REPORT.md`](PHASE_D1_E2E_DRILL_REPORT.md) — Phase D.1 14-step Chandrapur flood drill & Playwright E2E workflow report
- [`CHANDRAPUR_OPERATIONAL_DATA_REQUIREMENTS.md`](CHANDRAPUR_OPERATIONAL_DATA_REQUIREMENTS.md) — 9-category CSV/GeoJSON operational import contract & missing-data register
- [`PHASE_D1_COMPLETION_REPORT.md`](PHASE_D1_COMPLETION_REPORT.md) — Phase D.1 final status, verification matrix, files & production blockers
- [`PHASE_E_WEBSITE_COMPLETION_REPORT.md`](PHASE_E_WEBSITE_COMPLETION_REPORT.md) — Final website release completion, UI consistency pass, browser QA, and ML/mobile handoff baseline
- [`SYSTEM_ARCHITECTURE.md`](SYSTEM_ARCHITECTURE.md) — Hybrid Python + Rust + PostGIS + Next.js system architecture
- [`DATA_PROVENANCE.md`](DATA_PROVENANCE.md) — Chandrapur PostGIS persisted datasets vs verified external blockers
- [`RUST_ARCHITECTURE.md`](RUST_ARCHITECTURE.md) — Cargo workspace crates, PyO3 bindings & measured Chandrapur benchmarks
- [`RUST_INTEGRATION_DECISIONS.md`](RUST_INTEGRATION_DECISIONS.md) — Architectural rationale for Python/PostGIS vs Rust kernels
- [`REMAINING_PROJECT_ROADMAP.md`](REMAINING_PROJECT_ROADMAP.md) — Post Phase C data ingestion & Phase 2+ response milestones
- [`DATA_SOURCE_REGISTER.md`](DATA_SOURCE_REGISTER.md) — Chandrapur pilot data availability register and verification statuses
- [`GIS_DATA_PIPELINE.md`](GIS_DATA_PIPELINE.md) — Phase 1.1 Chandrapur GIS ingestion, checksums, and geometry repairs
- [`GEOGRAPHIC_DATA_QUALITY.md`](GEOGRAPHIC_DATA_QUALITY.md) — Phase 1.2 reconciliation workflow, river attribution, and extracted features
- [`HYDROMETEOROLOGICAL_DATA_PIPELINE.md`](HYDROMETEOROLOGICAL_DATA_PIPELINE.md) — Phase 1.3 hydrometeorological schema, sync adapters, and API endpoints
- [`HASE_1_3_ACCEPTANCE_REPORT.md`](HASE_1_3_ACCEPTANCE_REPORT.md) — Phase 1.3 remediated foundation status and external data blockers
- [`CI_INTEGRATION_TESTING.md`](CI_INTEGRATION_TESTING.md) — Reproducible PostGIS CI fixture seeding and isolation
