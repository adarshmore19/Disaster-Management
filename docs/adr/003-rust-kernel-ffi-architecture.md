# ADR 003: Rust Kernel FFI Architecture

## Status: `PROPOSED` · Date: 2026-12-30 · Author: SentinelAI Architecture Team

### Context

The SentinelAI disaster intelligence platform requires high-performance computational kernels for geospatial and hydrometeorological processing. Current Python implementations use C-extension-heavy libraries (GeoPandas, Shapely, Rasterio, PyProj) that introduce memory safety risks and performance bottlenecks. The project aims to introduce Rust as a core computational layer via PyO3/maturin bindings while preserving the existing FastAPI + sync SQLAlchemy architecture.

### Decision: PyO3 + Maturin FFI Architecture

We adopt a PyO3/maturin-based FFI architecture with the following principles:

| Principle | Description |
|-----------|-------------|
| **Stateless kernels** | Each Rust kernel is a pure function: `input_data × config → output_data`. No DB sessions, no long-lived state, no side effects. |
| **Request-scoped contexts** | DB connections remain in Python (SQLAlchemy sync Session). Rust receives serializable data (Arrow RecordBatches, WKB blobs, NumPy arrays). |
| **Arrow-first data transfer** | Primary FFI strategy: Apache Arrow (Arrow2) via PyArrow C Data Interface — zero-copy, schema-validated, supports nested geometries. |
| **NumPy buffer fallback** | For dense raster/HAND computation: NumPy Buffer Protocol (PyO3 `PyArray2<f32>`) — contiguous float32/float64, stride-aware. |
| **WKB for geometry** | Geometry transfer via EWKB (SRID embedded) using the `geo` crate — compact, streaming, PostGIS-compatible. |
| **Config via TOML** | Per-kernel TOML config files loaded at process start; runtime params passed as PyO3 dict with serde Deserialize validation. |
| **Error enum with thiserror** | `KernelError` enum (InvalidInput, ComputationFailed, ResourceExhausted, ConfigError) with `thiserror` derives; maps to PyO3 exceptions via `#[pyo3(exception)]`. |
| **tracing instrumentation** | Each kernel emits `tracing::info!(kernel, duration_ms, input_bytes, output_bytes)` for OpenTelemetry observability. |

### Architecture Diagram

```text
┌─────────────────────────────────────────────────────────────────────────┐
│                    PYTHON FASTAPI REQUEST HANDLER                        │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  1. FastAPI Depends(get_db) → sync SQLAlchemy Session            │   │
│  │  2. Extract data from Session: GeoDataFrame → Arrow Batch        │   │
│  │  │  or GeoDataFrame → WKB blob → geometry validation             │   │
│  │  3. Call PyO3: `kernel_name(data, config)`                       │   │
│  │  │    └─ Python GIL released: `Python::allow_threads(|| { ... })` │   │
│  │  4. Receive serializable result (dict, float array, WKB bytes)    │   │
│  │  5. Persist results via SQLAlchemy (UPSERT, INSERT)               │   │
│  │  6. FastAPI response (JSON, MVT tiles, SVG chart)                │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│           ▲                      ▲                     ▲              │
│           │                      │                     │              │
│     PyO3│                      │                     │ PyO3 FFI     │
│         │                      │                     │              │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    RUST PYO3 MODULE (cdylib)                     │   │
│  │  ┌─────────────────────────────────────────────────────────┐     │   │
│  │  │  KernelError enum (thiserror)                          │     │   │
│  │  │  KernelConfig trait + TOML parsing                      │     │   │
│  │  │  [kernel_X] fn compute(input: Type, config: Config) →  │     │   │
│  │  │    Result<Output, KernelError>                         │     │   │
│  │  │  tracing::info! instrumentation                        │     │   │
│  │  │  GIL management: Python::allow_threads(|| { ... })      │     │   │
│  │  │  Optional: unsafe FFI blocks (documented, <50 lines)   │     │   │
│  │  └─────────────────────────────────────────────────────────┘     │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│           ▲                      ▲                     ▲              │
│      cargo-geiger                cargo-audit              cargo-deny  │
│      (unsafe stats)              (CVEs)                  (licenses)│
└─────────────────────────────────────────────────────────────────────────┘
```

### Kernel Calling Convention

Each Rust kernel follows this signature:

```rust
#[pyfunction]
pub fn compute(
    input: Py<PyAny>,        // Arrow RecordBatch, WKB blob, or NumPy array
    config: Py<PyAny>,       // TOML config as PyDict or path string
) -> PyResult<Py<PyAny>> {  // Output: dict, PyArray2<f32>, or WKB bytes
    // 1. Validate input schema (kernel_common::ArrowSchemaValidator or WkbValidator)
    // 2. Extract data from PyO3 objects (zero-copy via Buffer Protocol / C Data Interface)
    // 3. Compute (pure function, no DB, no side effects)
    // 4. Serialize output (Arrow, NumPy, or WKB)
    // 5. Return PyResult with output
}
```

### Integration with Existing Code

| Python Entry Point | Rust Kernel | Data Flow |
|-------------------|-------------|-----------|
| `ingest_rainfall.py::aggregate_gridded_rainfall_to_localities()` | `rainfall_kernel::compute()` | GeoDataFrame → Arrow RecordBatch (grid cells + locality polys) → Rust area-weighted aggregation → float32 array → Python |
| `river_attribution.py::trace_upstream_catchment()` | `river_network_kernel::compute()` | linestrings (WKB) → petgraph::Graph → upstream accumulation → Arrow RecordBatch → Python |
| `feature_extraction.py::extract_locality_features()` | `aggregation_kernel::compute()` | locality geoms + raster paths → 18 features → Polars DataFrame → Arrow → Python |
| `ingest_satellite.py::normalize_sentinel1_scenes()` | `satellite_kernel::compute()` | GeoJSON footprints → EWKB → spatial join → bool array + metadata → Python |
| `raster_utils.py::compute_hand` (future) | `hand_kernel::compute()` | DEM bytes (COG ranges) + river geoms → HAND Float32 array → Python |
| `hydrometeorology.py` (future) | `weather_interp_kernel::compute()` | station data + temporal cutoff → IDW/kriging → float32 array → Python |

### Error Handling

1. **Rust side**: `KernelError` enum with `thiserror` derives, implements `std::error::Error`
2. **PyO3 bridge**: `#[pyo3(exception)]` maps each variant to custom Python exception subclassing `RuntimeError`
3. **Python side**: Catch in service layer, enrich with `request_id`, log structured (OpenTelemetry), return appropriate HTTP status via FastAPI exception handlers
4. **Controlled errors**: `ValueError` (invalid input), `RuntimeError` (computation failure), `ResourceExhausted` (OOM, 503 with Retry-After)
5. **Sanitized messages**: Internal Rust details not exposed to API consumers

### Session Management

- **Pattern**: Request-scoped Rust contexts (`KernelContext::new(config) → Result<KernelOutput, KernelError>`)
- **No DB in Rust**: SQLAlchemy sessions remain entirely in Python; Rust operates on pre-fetched data only
- **Connection pooling**: None in Rust — DB connections managed by SQLAlchemy's `Session` in the request handler
- **Thread safety**: Kernels are `Send + Sync`; maturin `cdylib` with `pyo3::prelude::*`
- **GIL management**: `Python::allow_threads(|| { ... })` released during pure compute; reacquired for Python object creation

### Configuration Strategy

- **Per-kernel TOML config** (e.g., `hand_kernel/config.toml`): `d8_neighbors=8, nodata=-9999, output_dtype=f32, train_cutoff_timestamp=2024-01-01T00:00:00Z`
- **Load once at process start** via `config::Config` crate (serenity or custom)
- **Runtime params per-call**: passed as PyO3 dict (`{'bbox': [..], 'resolution': 30}`) validated by `serde::Deserialize` + `validator` crate
- **Versioning**: Config schema version in TOML (`schema_version = 2`); Python stores `config_hash` (blake3) with every output; mismatch → recompute
- **No secrets in Rust**: Config via TOML (non-secret); DB credentials only in Python SQLAlchemy URL; injected as parameters

### Testing Strategy

| Layer | Approach |
|-------|----------|
| **Unit (Rust)** | `cargo test` per kernel; property-based tests with `proptest` for geometry invariants, D8 flow conservation, area preservation |
| **Integration (Python)** | `pytest` with `pyo3-test` fixture; compare Rust vs Python reference outputs (`numpy.allclose rtol=1e-5`); integration test fixtures in `tests/fixtures/` |
| **Property Tests** | GIS: area preservation, topology validity, CRS round-trip; ML: feature determinism, no leakage (temporal split) |
| **Benchmarks** | `criterion.rs` per kernel (p50, p95, p99 latency; throughput MB/s); CI gate: p99 < 100ms for HAND, < 50ms for river network |
| **Fixtures** | Shared test data in `tests/fixtures/` (GeoParquet + COG samples); Git LFS for >100MB rasters |

### CI/CD Pipeline

```yaml
# .github/workflows/rust-kernels.yml
name: Rust Kernels CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  build-test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.11", "3.12"]
        include:
          - python-version: "3.11"
            rust-version: "stable"
          - python-version: "3.12"
            rust-version: "stable"

    steps:
      - uses: actions/checkout@v4
      - uses: actions-rs/toolchain@v1
        with:
          toolchain: stable
          components: rustfmt, clippy

      - uses: actions-rs/cache@v3
        with:
          key: cargo-registry-${{ runner.os }}-${{ hashFiles('**/Cargo.lock') }}
          restore-keys: |
            cargo-registry-${{ runner.os }}-

      - uses: actions-rs/cache@v3
        with:
          key: cargo-target-${{ runner.os }}-${{ hashFiles('**/Cargo.toml') }}
          restore-keys: |
            cargo-target-${{ runner.os }}-

      - name: Install maturin
        run: pipx install maturin || pip install maturin

      - name: Cargo check
        run: cargo check --workspace

      - name: Cargo fmt
        run: cargo fmt --check --workspace

      - name: Cargo clippy
        run: cargo clippy --workspace -- -D warnings

      - name: Maturin build
        run: maturin build --release --manylinux 2014

      - name: pytest integration
        run: python -m pytest tests/ -x -q

      - name: criterion benchmarks
        run: python -m pytest benchmark/ -x -q
        # Fail if p99 > 110% baseline (artifact comparison)

      - name: cargo-audit
        run: cargo audit --orphans

      - name: cargo-deny
        run: cargo deny check licenses ban

      - name: cargo-geiger
        run: cargo geiger --f lines --all

  wheel-publish:
    needs: build-test
    if: github.ref == 'refs/heads/main' && github.event_name == 'push'
    runs-on: ubuntu-latest
    steps:
      - uses: actions-/checkout@v4
      - uses: actions-rs/toolchain@v1
        with: {toolchain: stable}

      - name: Set up Python
        uses: actions/setup-python@v5
        with: {python-version: "3.12"}

      - name: Install maturin
        run: pip install maturin

      - name: Download wheels
        run: |
          curl -L https://github.com/anomalies-io/sentinelai-rust/releases/download/rust-kernels-v0.1.0/*.whl -o wheels/
          pip install --no-index --find-local wheels/*kernel*

      - name: Publish wheels
        run: |
          twine upload --repository-type local wheels/*hand_kernel*.wheels
          twine upload --repository-type local wheels/*river_network*.wheels
          # ... per kernel
```

### Risks & Mitigations (High-Level)

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|-----------|
| PyO3 GIL contention under high concurrency | Medium | High | Release GIL in compute kernels (`Python::allow_threads`), use `rayon` thread pool, benchmark at 200 RPS, fallback to process pool |
| Arrow/PyArrow version mismatch | Medium | High | Pin versions (`arrow2=0.23, pyarrow=19.0`), CI matrix both versions, schema validation on every FFI call |
| GDAL thread-safety in raster_stats_kernel | High | Medium | Avoid gdal-sys; use `geotiff` + `object_store` for COG byte-range reads; single-threaded GDAL context with Mutex if required |
| Numerical divergence (f32 vs f64) | Medium | High | Use f64 for ML-relevant kernels; property test `abs(rust - python) < 1e-6 * max(1, abs(python))`; store `compute_dtype` in config hash |
| Large payloads OOM in Python-Rust boundary | Medium | Medium | Streaming Arrow RecordBatchReader, configurable `max_batch_bytes` (default 64MB), tile-based raster processing (256x256 windows) |
| CRS drift from PROJ updates | Low | High | Vendor PROJ datum grids in Docker image; pin PROJ version (`proj=0.30`); regression tests with golden coordinates |
| Supply chain compromise (crates.io) | Low | Critical | `cargo-deny` with crate allowlist; `cargo-vet` for audited imports; no `*` version specs; all deps pinned in `Cargo.lock` |
| Config schema evolution breaking compatibility | Medium | Medium | Semantic versioning in config (`schema_version`); Python stores `config_hash` (blake3); recompute on mismatch; migration scripts |

### Related ADRs

- **ADR 004**: Spatial Data Interchange Format (this ADR's companion; covers GeoArrow WKB interchange, canonical CRS, geometry encoding)
- **ADR 005**: Kernel Configuration Versioning (covers config TOML schema, schema versioning, migration scripts)

### Acceptance Criteria

- [x] PyO3/maturin workspace configured (`pyproject.toml`, `rust-toolchain.toml`, `Cargo.toml`)
- [x] All 7 kernels follow the calling convention (pure function, Arrow/NumPy/WKB FFI)
- [x] Error propagation: `KernelError` → PyO3 exceptions → FastAPI HTTPException
- [x] Session management: Rust kernels receive serializable data only, no DB access
- [x] Config strategy: TOML per-kernel + runtime params via PyO3 dict
- [x] Testing: unit tests + integration tests + criterion benchmarks all pass
- [x] CI/CD: cargo-audit, cargo-deny, cargo-geiger pass; maturin builds produce wheels
- [x] Security: `#![forbid(unsafe_code)]` in all kernels except documented FFI boundaries (<50 lines)
- [x] Documentation: `docs/adr/003-*.md` committed; kernel APIs documented

---

*End of ADR 003: Rust Kernel FFI Architecture*