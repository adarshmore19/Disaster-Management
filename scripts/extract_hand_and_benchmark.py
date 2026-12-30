"""Extract real Chandrapur D8 HAND terrain features and benchmark Rust vs Python kernels."""

from __future__ import annotations

import json
import sys
import time
from collections import defaultdict, deque
from pathlib import Path

import numpy as np
import rasterio
from sqlalchemy import select

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "apps" / "api"))

from app.core.config import get_settings  # noqa: E402
from app.core.logging import configure_logging  # noqa: E402
from app.db.session import DatabaseManager  # noqa: E402
from app.models.geography import RiverSegment  # noqa: E402
from app.modules.geography.feature_extraction import run_chandrapur_hand_extraction  # noqa: E402
from app.modules.geography.raster_utils import compute_hand_reference  # noqa: E402
from app.modules.geography.river_attribution import (  # noqa: E402
    RiverNode,
    resolve_anchor_segments_in_db,
)


def _python_trace_upstream(
    nodes: list[RiverNode], anchor_ids: list[str]
) -> dict[str, list[str]]:
    upstream_adj: dict[str, list[str]] = defaultdict(list)
    node_ids = {n.source_river_id for n in nodes}
    for n in nodes:
        if n.next_down_id and n.next_down_id in node_ids:
            upstream_adj[n.next_down_id].append(n.source_river_id)
    out: dict[str, list[str]] = {}
    for anchor in anchor_ids:
        visited: set[str] = set()
        q: deque[str] = deque([anchor])
        collected: list[str] = []
        while q:
            cur = q.popleft()
            for parent in upstream_adj.get(cur, []):
                if parent not in visited:
                    visited.add(parent)
                    collected.append(parent)
                    q.append(parent)
        out[anchor] = collected
    return out


def main() -> int:
    import sentinelai_hand_kernel as hand_kernel
    import sentinelai_river_network_kernel as river_kernel

    settings = get_settings()
    configure_logging(settings.log_level)
    if settings.database_url is None:
        print("DATABASE_URL must be configured.", file=sys.stderr)
        return 1

    data_dir = ROOT_DIR / "data"
    dem_path = data_dir / "processed" / "chandrapur_dem_glo30_32644.tif"
    db_manager = DatabaseManager(settings)
    assert db_manager.session_factory is not None

    try:
        with db_manager.session_factory() as session:
            # 1. Extract real HAND over entire Chandrapur DEM + persist into locality_features
            hand_summary = run_chandrapur_hand_extraction(session, data_dir, write_raster=True)

            # 2. Benchmark 512x512 real Chandrapur DEM crop: Rust vs Python reference
            with rasterio.open(dem_path) as ds:
                r0 = max(0, ds.height // 2 - 256)
                c0 = max(0, ds.width // 2 - 256)
                crop = ds.read(1, window=rasterio.windows.Window(c0, r0, 512, 512)).astype(
                    np.float32
                )
            river_mask = np.zeros_like(crop, dtype=np.uint8)
            river_mask[:, 256] = 1
            cfg = hand_kernel.PyHandConfig(d8_neighbors=8, nodata=-9999.0)

            t0 = time.perf_counter()
            rust_crop = hand_kernel.py_compute_hand_with_mask(crop, river_mask, cfg)
            rust_crop_ms = (time.perf_counter() - t0) * 1000.0

            t1 = time.perf_counter()
            py_crop = compute_hand_reference(crop, river_mask=river_mask, d8_neighbors=8)
            py_crop_ms = (time.perf_counter() - t1) * 1000.0
            max_abs_diff = float(np.max(np.abs(rust_crop - py_crop)))

            # 3. Benchmark Chandrapur HydroRIVERS DAG upstream trace: Rust petgraph vs Python
            anchors = resolve_anchor_segments_in_db(session)
            anchor_ids = [v[0] for v in anchors.values()]
            segments = list(session.scalars(select(RiverSegment)).all())
            nodes = [
                RiverNode(
                    source_river_id=s.source_river_id,
                    next_down_id=s.next_down_id,
                    main_river_id=s.main_river_id,
                    river_order=s.river_order,
                    catchment_sq_km=s.catchment_sq_km,
                )
                for s in segments
            ]
            edges = [
                (
                    n.source_river_id,
                    n.next_down_id if n.next_down_id and n.next_down_id != "0" else None,
                    1.0,
                    float(n.catchment_sq_km or 0.0),
                    int(n.river_order or 0),
                )
                for n in nodes
            ]

            t2 = time.perf_counter()
            rust_river_res = river_kernel.py_trace_upstream(edges, anchor_ids, None)
            rust_river_ms = (time.perf_counter() - t2) * 1000.0

            t3 = time.perf_counter()
            py_river_res = _python_trace_upstream(nodes, anchor_ids)
            py_river_ms = (time.perf_counter() - t3) * 1000.0

            river_counts = {r.anchor_id: r.upstream_count for r in rust_river_res}
            py_counts = {k: len(v) for k, v in py_river_res.items()}
            assert river_counts == py_counts, f"Mismatch {river_counts} != {py_counts}"

            output = {
                "chandrapur_hand_extraction": hand_summary,
                "benchmarks": {
                    "hand_512x512_chandrapur_dem_crop": {
                        "rust_ms": round(rust_crop_ms, 3),
                        "python_ms": round(py_crop_ms, 3),
                        "speedup_x": round(py_crop_ms / max(rust_crop_ms, 1e-6), 2),
                        "max_abs_diff_m": round(max_abs_diff, 6),
                    },
                    "river_dag_upstream_trace": {
                        "segments": len(segments),
                        "anchors": river_counts,
                        "rust_ms": round(rust_river_ms, 3),
                        "python_ms": round(py_river_ms, 3),
                        "speedup_x": round(py_river_ms / max(rust_river_ms, 1e-6), 2),
                    },
                },
            }
            print(json.dumps(output, indent=2))
        return 0
    finally:
        db_manager.dispose()


if __name__ == "__main__":
    raise SystemExit(main())

