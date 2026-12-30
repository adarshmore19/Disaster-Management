"""Integration, numerical parity, and benchmark tests for Rust PyO3 kernels."""

from __future__ import annotations

import os
import tempfile
import time

import numpy as np
import pytest

from app.modules.geography.raster_utils import compute_hand, compute_hand_reference

try:
    import sentinelai_hand_kernel as hand_kernel

    HAND_KERNEL_AVAILABLE = True
except ImportError:
    HAND_KERNEL_AVAILABLE = False

try:
    import sentinelai_river_network_kernel as river_kernel

    RIVER_KERNEL_AVAILABLE = True
except ImportError:
    RIVER_KERNEL_AVAILABLE = False


@pytest.mark.skipif(not HAND_KERNEL_AVAILABLE, reason="Rust hand kernel not built")
class TestHandKernel:
    """Tests for true D8 HAND and zonal stats PyO3 kernel."""

    def test_hand_config_defaults_and_custom(self) -> None:
        default_cfg = hand_kernel.PyHandConfig()
        assert default_cfg.inner.d8_neighbors == 8
        assert default_cfg.inner.nodata == -9999.0
        assert default_cfg.inner.output_dtype == "f32"

        custom_cfg = hand_kernel.PyHandConfig(
            d8_neighbors=4,
            nodata=-32768.0,
            output_dtype="f64",
        )
        assert custom_cfg.inner.d8_neighbors == 4
        assert custom_cfg.inner.nodata == -32768.0
        assert custom_cfg.inner.output_dtype == "f64"

    def test_hand_config_from_toml(self) -> None:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            f.write(
                'schema_version = 2\n'
                'params = { d8_neighbors = 4, nodata = -32768.0, output_dtype = "f64" }\n'
            )
            toml_path = f.name

        try:
            config = hand_kernel.PyHandConfig.from_toml(toml_path)
            assert config.d8_neighbors == 4
            assert config.nodata == -32768.0
            assert config.output_dtype == "f64"
        finally:
            os.unlink(toml_path)

    def test_compute_hand_with_river_mask(self) -> None:
        dem = np.array(
            [
                [30.0, 25.0, 22.0],
                [24.0, 20.0, 15.0],
                [21.0, 16.0, 10.0],
            ],
            dtype=np.float32,
        )
        river_mask = np.array(
            [
                [0, 0, 0],
                [0, 0, 0],
                [0, 0, 1],
            ],
            dtype=np.uint8,
        )
        cfg = hand_kernel.PyHandConfig()
        hand_arr = hand_kernel.py_compute_hand_with_mask(dem, river_mask, cfg)
        assert hand_arr.shape == (3, 3)
        assert np.isclose(hand_arr[0, 0], 20.0, atol=1e-5)
        assert np.isclose(hand_arr[1, 1], 10.0, atol=1e-5)
        assert np.isclose(hand_arr[2, 2], 0.0, atol=1e-5)

    def test_compute_hand_flat_and_nodata(self) -> None:
        flat = np.full((4, 4), 100.0, dtype=np.float32)
        cfg = hand_kernel.PyHandConfig()
        assert np.allclose(hand_kernel.py_compute_hand_array(flat, None, cfg), 0.0, atol=1e-5)

        dem = np.array(
            [[100.0, 101.0, -9999.0], [99.0, -9999.0, 97.0], [96.0, 95.0, 94.0]],
            dtype=np.float32,
        )
        out = hand_kernel.py_compute_hand_array(dem, None, cfg)
        assert out[0, 2] == -9999.0
        assert out[1, 1] == -9999.0

    def test_zonal_hand_stats(self) -> None:
        hand = np.array([[0.0, 1.5], [4.0, -9999.0]], dtype=np.float32)
        zones = np.array([[1, 1], [1, 1]], dtype=np.int32)
        stats = hand_kernel.py_zonal_hand_stats(hand, zones, -9999.0)
        assert len(stats) == 1
        assert stats[0].zone_id == 1
        assert stats[0].valid_count == 3
        assert np.isclose(stats[0].frac_le_2m, 2.0 / 3.0, atol=1e-5)

    def test_hand_result_repr(self) -> None:
        result = hand_kernel.PyHandResult(cell_idx=42, hand_meters=1.5, is_outlet=True)
        assert "42" in repr(result)
        assert "1.5" in repr(result)
        assert "true" in repr(result).lower()


@pytest.mark.skipif(not RIVER_KERNEL_AVAILABLE, reason="Rust river kernel not built")
class TestRiverNetworkKernel:
    """Tests for HydroRIVERS petgraph DAG traversal kernel."""

    def test_trace_upstream_and_downstream(self) -> None:
        edges = [
            ("trib_1", "main_1", 4.0, 120.0, 2),
            ("trib_2", "main_1", 3.5, 90.0, 2),
            ("main_1", "main_2", 6.0, 300.0, 4),
            ("main_2", None, 8.0, 500.0, 5),
        ]
        res = river_kernel.py_trace_upstream(edges, ["main_2", "trib_1"], None)
        assert len(res) == 2
        assert res[0].upstream_count == 3
        assert set(res[0].upstream_segment_ids) == {"trib_1", "trib_2", "main_1"}
        assert res[1].is_headwater is True

        path = river_kernel.py_trace_downstream(edges, "trib_1")
        assert path == ["trib_1", "main_1", "main_2"]


class TestNumericalAccuracyAndFallback:
    """Verify exact numerical parity between Rust HAND kernel and Python reference."""

    @pytest.mark.skipif(not HAND_KERNEL_AVAILABLE, reason="Rust hand kernel not built")
    def test_hand_matches_python_reference(self) -> None:
        rng = np.random.default_rng(42)
        dem = (rng.random((64, 64)) * 100.0 + 150.0).astype(np.float32)
        river_mask = np.zeros((64, 64), dtype=np.uint8)
        river_mask[:, 32] = 1

        rust_result, backend = compute_hand(dem, river_mask=river_mask)
        py_result = compute_hand_reference(dem, river_mask=river_mask)
        assert backend == "rust"
        assert np.allclose(rust_result, py_result, rtol=1e-5, atol=1e-5)

    @pytest.mark.benchmark
    @pytest.mark.skipif(not HAND_KERNEL_AVAILABLE, reason="Rust hand kernel not built")
    def test_hand_benchmark_512x512(self) -> None:
        rng = np.random.default_rng(7)
        dem = (rng.random((512, 512)) * 200.0 + 100.0).astype(np.float32)
        river_mask = np.zeros((512, 512), dtype=np.uint8)
        river_mask[:, 256] = 1
        cfg = hand_kernel.PyHandConfig()

        t0 = time.perf_counter()
        rust_out = hand_kernel.py_compute_hand_with_mask(dem, river_mask, cfg)
        rust_ms = (time.perf_counter() - t0) * 1000.0

        t1 = time.perf_counter()
        py_out = compute_hand_reference(dem, river_mask=river_mask)
        py_ms = (time.perf_counter() - t1) * 1000.0

        assert np.allclose(rust_out, py_out, rtol=1e-5, atol=1e-5)
        assert rust_ms < py_ms
