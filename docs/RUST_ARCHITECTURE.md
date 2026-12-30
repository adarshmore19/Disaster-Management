# SentinelAI Rust Computational Architecture

> **Status:** Active (Stage 2 / Phase A verified)  
> **Workspace:** [`apps/api/rust/`](../apps/api/rust/Cargo.toml)  
> **Python Runtime Integration:** PyO3 `0.27` + Maturin `1.13` (`sentinelai_hand_kernel`, `sentinelai_river_network_kernel`)

---

## 1. Role in SentinelAI

SentinelAI preserves a **single-process modular monolith** centered on **FastAPI + SQLAlchemy/PostGIS + scikit-learn**. Rust is integrated selectively as compiled **PyO3 extension modules** inside the Python virtual environment (`apps/api/.venv`)—never as a separate microservice.

- **Python owns:** API validation, PostGIS spatial queries, Alembic migrations, hydrometeorological ETL, scikit-learn/ML training, explainability, and orchestration.
- **Rust owns:** Dense raster terrain routing (`HAND`), zonal statistics over large GeoTIFFs, parallel grid aggregations, and multi-hop river DAG graph traversals where native SIMD/Rayon parallelism delivers measurable speedup.

---

## 2. Cargo Workspace Layout

```text
apps/api/rust/
├── Cargo.toml                         # Workspace manifest (resolver = "2")
├── sentinelai-kernel-common/          # Shared KernelError, KernelResult, #![forbid(unsafe_code)]
├── config/                            # Schema-versioned TOML parameter parser (HandConfigParams)
├── sentinelai-hand-kernel/            # D8/D4 Height Above Nearest Drainage + Zonal Stats (PyO3 + maturin)
├── sentinelai-river-network-kernel/   # petgraph HydroRIVERS DAG upstream/downstream tracing (PyO3 + maturin)
├── sentinelai-aggregation-kernel/     # Rayon-parallel grid-to-polygon rainfall aggregation (GeoJSON / AABB)
└── satellite_kernel/                  # Sentinel-1 dB-scale thresholding & change-detection kernels
```

### Crate Responsibilities

1. **`sentinelai-kernel-common`**
   - Unified error variants (`InvalidDimensions`, `EmptyInput`, `InvalidParameter`, `ConfigError`, `ComputationError`) mapped cleanly to Python `ValueError`/`RuntimeError`.
2. **`config`**
   - Parses versioned TOML kernel configs (`schema_version`, `d8_neighbors`, `nodata`, `output_dtype`, `train_cutoff_timestamp`) using `toml::Table` + `serde`.
3. **`sentinelai-hand-kernel`** (`sentinelai_hand_kernel` Python wheel)
   - `compute_hand_with_mask`: Multi-source BFS over drainage river cells + flat-plateau gradient routing + iterative path-compressed flow propagation using `rayon`.
   - `compute_zonal_hand_stats`: Single-pass pixel accumulation for `min`, `mean`, `max`, `<=2m` fraction, and `<=5m` fraction per locality ID.
   - Python API (`app/modules/geography/raster_utils.py:compute_hand`): Calls `sentinelai_hand_kernel` when built, falling back transparently to `compute_hand_reference` in pure Python/NumPy.
4. **`sentinelai-river-network-kernel`** (`sentinelai_river_network_kernel` Python wheel)
   - Builds a directed `petgraph::DiGraph<RiverSegmentNode, ()>` over HydroRIVERS segments (`HYRIV_ID -> NEXT_DOWN`).
   - Exposes `py_trace_upstream(edges, anchor_ids, max_hops)` and `py_trace_downstream(edges, start_id)` wired via `app/modules/geography/river_attribution.py:trace_upstream_basin`.
5. **`sentinelai-aggregation-kernel` & `satellite_kernel`**
   - Pure Rust computational crates tested via `cargo test --workspace` (`#![forbid(unsafe_code)]`), ready for PyO3 export when GPM gridded rainfall or live Sentinel-1 GeoTIFF pipelines arrive.

---

## 3. Build, Fallback, and Verification

- **Local build into venv:**
  ```bash
  VIRTUAL_ENV=apps/api/.venv maturin develop --release --offline -m apps/api/rust/sentinelai-hand-kernel/Cargo.toml
  VIRTUAL_ENV=apps/api/.venv maturin develop --release --offline -m apps/api/rust/sentinelai-river-network-kernel/Cargo.toml
  ```
- **Quality gates:** `cargo fmt --all -- --check`, `cargo clippy --workspace --all-targets --all-features -- -D warnings`, `cargo test --workspace` (`18 passed, 0 failed`), and Python parity tests (`apps/api/tests/test_rust_kernels.py`).
- **CI integration:** `.github/workflows/rust-kernels.yml` compiles PyO3 wheels, runs Cargo workspace checks/tests, and executes `pytest` against the built kernels.

---

## 4. Measured Benchmarks (Chandrapur Real Data)

Executed on real Chandrapur datasets via `scripts/extract_hand_and_benchmark.py`:

| Workload | Input Scale | Rust Time | Python Reference Time | Speedup | Parity (`max_abs_diff`) |
| --- | --- | ---: | ---: | ---: | ---: |
| **D8 HAND (crop)** | `512 × 512` Copernicus GLO-30 DEM crop | `10.311 ms` | `1,213.12 ms` | **`117.66x`** | `0.0 m` |
| **D8 HAND (full district)** | `4,691 × 4,155` pixels (`19.49M` cells), all `1,886` localities | `1,014.86 ms` | *not run (multi-minute)* | — | Verified on crop |
| **HydroRIVERS Upstream DAG** | `6,160` segments (`Bamni=2,387`, `Pauni=2,316` upstream) | `1.198 ms` | `2.138 ms` | `1.79x` | Exact match |

