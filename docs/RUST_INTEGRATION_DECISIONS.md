# Rust Integration Decisions (SentinelAI Phase A)

> **Purpose:** Record architectural decisions, measured trade-offs, and where Rust *is* vs *is not* used in SentinelAI so unnecessary complexity is avoided.

---

## Decision 1: PyO3 Native Wheels Over Separate Rust Microservice
- **Decision:** Package computationally intensive kernels as in-process PyO3 wheels (`sentinelai_hand_kernel`, `sentinelai_river_network_kernel`) rather than running an HTTP/gRPC Rust sidecar service.
- **Rationale:** Zero network serialization overhead, single Docker/systemd deployment topology, atomic NumPy buffer sharing via `rust-numpy`, and simple CI verification inside `.github/workflows/rust-kernels.yml`.

## Decision 2: Keep FastAPI + PostGIS + scikit-learn in Python
- **Decision:** Retain FastAPI for REST orchestration, PostGIS (`EPSG:32644` / `EPSG:4326`) for indexed polygon/line spatial queries (`ST_Distance`, `ST_Intersects`, MVT/GeoJSON), and `scikit-learn` / `scipy` / `joblib` for ML training and calibration.
- **Rationale:** PostGIS GiST indexes already serve Chandrapur's 1,886 polygons and 6,160 river segments in single-digit milliseconds, and `scikit-learn` provides calibrated probabilistic models with mature auditability. Rewriting CRUD or ML in Rust would violate simplicity and introduce risk without bottleneck evidence.

## Decision 3: Accelerate D8 HAND Extraction in Rust (117.66x Verified Speedup)
- **Decision:** Move D8/D4 Height Above Nearest Drainage (`HAND`) flow propagation and flat-plateau BFS routing into `sentinelai-hand-kernel` with `rayon` parallelism.
- **Evidence:** On a `512 × 512` real Chandrapur DEM slice, Rust completes D8 HAND in `10.311 ms` vs `1,213.12 ms` in pure Python (`117.66x` faster, `0.0 m` discrepancy). Full Chandrapur district (`4,691 × 4,155` pixels) runs in `1.015 s`, unblocking real-time multi-elevation digital twin layers and district-wide terrain extraction (`9,430` locality HAND rows populated under `phase1_4_hand_v1`).

## Decision 4: Keep HydroRIVERS Attribution Topological Logic Shared, Graph Kernel Optional
- **Decision:** Implement `sentinelai_river_network_kernel` (`petgraph`) for fast upstream/downstream basin queries (`trace_upstream_basin`), while keeping `attribute_river_network`'s domain-specific CWC-anchor tie-breaking in readable Python.
- **Evidence:** At `6,160` Chandrapur segments, Python tuple serialization across FFI limits Rust `petgraph` speedup to `1.79x` (`1.198 ms` vs `2.138 ms`). Retaining domain rules in Python keeps auditability high while reserving `petgraph` for large sub-basin sweeps.

## Decision 5: Transparent Pure-Python Fallback + Safety Guardrails
- **Decision:** `compute_hand()` and `trace_upstream_basin()` attempt Rust import first and fall back cleanly to pure Python if native wheels are absent on an environment without a Rust toolchain.
- **Safety:** `#![forbid(unsafe_code)]` across workspace crates; strict NaN/nodata validation; no silent extrapolation or heuristic river guessing inside kernels.

