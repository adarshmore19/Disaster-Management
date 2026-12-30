#![allow(clippy::useless_conversion)]
//! PyO3 bindings for HAND and zonal terrain statistics kernel.

use numpy::{PyArray2, PyReadonlyArray2};
use pyo3::prelude::*;
use sentinelai_config::load_kernel_config;
use sentinelai_kernel_common::Dtype;
use tracing::info;

use crate::{compute_hand_with_mask, compute_zonal_hand_stats, HandKernelConfig};

/// Python wrapper for HAND kernel configuration.
#[pyclass]
#[derive(Clone)]
pub struct PyHandConfig {
    inner: HandKernelConfig,
}

#[pymethods]
impl PyHandConfig {
    #[new]
    #[pyo3(signature = (d8_neighbors=8, nodata=-9999.0, output_dtype="f32", train_cutoff_timestamp=None))]
    fn new(
        d8_neighbors: u8,
        nodata: f32,
        output_dtype: &str,
        train_cutoff_timestamp: Option<String>,
    ) -> PyResult<Self> {
        if d8_neighbors != 4 && d8_neighbors != 8 {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "d8_neighbors must be 4 or 8",
            ));
        }
        Ok(PyHandConfig {
            inner: HandKernelConfig {
                d8_neighbors,
                nodata,
                output_dtype: match output_dtype {
                    "f64" => Dtype::F64,
                    _ => Dtype::F32,
                },
                train_cutoff_timestamp,
            },
        })
    }

    #[classmethod]
    fn from_toml(_cls: &Bound<'_, pyo3::types::PyType>, path: &str) -> PyResult<Self> {
        let loaded = load_kernel_config(path)
            .map_err(|e| pyo3::exceptions::PyValueError::new_err(e.to_string()))?;
        let d8_neighbors = loaded
            .params
            .get("d8_neighbors")
            .and_then(|v| v.as_u64())
            .unwrap_or(8) as u8;
        let nodata = loaded
            .params
            .get("nodata")
            .and_then(|v| v.as_f64())
            .unwrap_or(-9999.0) as f32;
        let output_dtype = loaded
            .params
            .get("output_dtype")
            .and_then(|v| v.as_str())
            .unwrap_or("f32");
        let cutoff = loaded
            .params
            .get("train_cutoff_timestamp")
            .and_then(|v| v.as_str())
            .map(String::from);
        Self::new(d8_neighbors, nodata, output_dtype, cutoff)
    }

    #[getter]
    fn inner(&self) -> Self {
        self.clone()
    }

    #[getter]
    fn d8_neighbors(&self) -> u8 {
        self.inner.d8_neighbors
    }

    #[getter]
    fn nodata(&self) -> f32 {
        self.inner.nodata
    }

    #[getter]
    fn output_dtype(&self) -> &'static str {
        match self.inner.output_dtype {
            Dtype::F32 => "f32",
            Dtype::F64 => "f64",
        }
    }
}

/// Python wrapper for HAND result.
#[pyclass]
#[derive(Clone)]
pub struct PyHandResult {
    #[pyo3(get, set)]
    pub cell_idx: usize,
    #[pyo3(get, set)]
    pub hand_meters: f32,
    #[pyo3(get, set)]
    pub is_outlet: bool,
}

#[pymethods]
impl PyHandResult {
    #[new]
    #[pyo3(signature = (cell_idx=0, hand_meters=0.0, is_outlet=false))]
    fn new(cell_idx: usize, hand_meters: f32, is_outlet: bool) -> Self {
        Self {
            cell_idx,
            hand_meters,
            is_outlet,
        }
    }

    fn __repr__(&self) -> String {
        format!(
            "HandResult(cell_idx={}, hand_meters={:.4}, is_outlet={})",
            self.cell_idx, self.hand_meters, self.is_outlet
        )
    }
}

/// Python wrapper for per-zone HAND summary statistics.
#[pyclass]
#[derive(Clone)]
pub struct PyZonalHandStats {
    #[pyo3(get)]
    pub zone_id: i32,
    #[pyo3(get)]
    pub valid_count: usize,
    #[pyo3(get)]
    pub min_m: f32,
    #[pyo3(get)]
    pub mean_m: f32,
    #[pyo3(get)]
    pub max_m: f32,
    #[pyo3(get)]
    pub frac_le_2m: f32,
    #[pyo3(get)]
    pub frac_le_5m: f32,
}

/// Compute HAND and return list of PyHandResult objects.
#[pyfunction]
#[pyo3(signature = (dem, _river_wkb=None, config=None))]
fn py_compute_hand(
    py: Python<'_>,
    dem: PyReadonlyArray2<f32>,
    _river_wkb: Option<Vec<u8>>,
    config: Option<&PyHandConfig>,
) -> PyResult<Vec<PyHandResult>> {
    let dem_array = dem.as_array();
    let (height, width) = dem_array.dim();
    let dem_flat: Vec<f32> = dem_array.iter().copied().collect();
    let cfg = config.map(|c| c.inner.clone()).unwrap_or_default();

    let hand_results = py
        .detach(|| compute_hand_with_mask(&dem_flat, None, width, height, &cfg))
        .map_err(|e| pyo3::exceptions::PyValueError::new_err(e.to_string()))?;

    info!(
        "HAND py_compute_hand: {} cells ({}x{})",
        hand_results.len(),
        height,
        width
    );

    Ok(hand_results
        .into_iter()
        .map(|r| PyHandResult {
            cell_idx: r.cell_idx,
            hand_meters: r.hand_meters,
            is_outlet: r.is_outlet,
        })
        .collect())
}

/// Compute HAND and return as 2D float32 NumPy array (backward-compatible signature).
#[pyfunction]
#[pyo3(signature = (dem, _river_wkb=None, config=None))]
fn py_compute_hand_array(
    py: Python<'_>,
    dem: PyReadonlyArray2<f32>,
    _river_wkb: Option<Vec<u8>>,
    config: Option<&PyHandConfig>,
) -> PyResult<Py<PyArray2<f32>>> {
    py_compute_hand_with_mask(py, dem, None, config)
}

/// Compute HAND from a 2D DEM and optional 2D river mask (1 = river cell, 0 = land).
#[pyfunction]
#[pyo3(signature = (dem, river_mask=None, config=None))]
fn py_compute_hand_with_mask(
    py: Python<'_>,
    dem: PyReadonlyArray2<f32>,
    river_mask: Option<PyReadonlyArray2<u8>>,
    config: Option<&PyHandConfig>,
) -> PyResult<Py<PyArray2<f32>>> {
    let dem_array = dem.as_array();
    let (height, width) = dem_array.dim();
    let dem_flat: Vec<f32> = dem_array.iter().copied().collect();

    let mask_flat: Option<Vec<u8>> = match river_mask {
        Some(m) => {
            let arr = m.as_array();
            if arr.dim() != (height, width) {
                return Err(pyo3::exceptions::PyValueError::new_err(format!(
                    "river_mask shape {:?} != dem shape {:?}",
                    arr.dim(),
                    (height, width)
                )));
            }
            Some(arr.iter().copied().collect())
        }
        None => None,
    };

    let cfg = config.map(|c| c.inner.clone()).unwrap_or_default();
    let hand_results = py
        .detach(|| compute_hand_with_mask(&dem_flat, mask_flat.as_deref(), width, height, &cfg))
        .map_err(|e| pyo3::exceptions::PyValueError::new_err(e.to_string()))?;

    let hand_flat: Vec<f32> = hand_results.iter().map(|r| r.hand_meters).collect();
    let rows: Vec<Vec<f32>> = hand_flat.chunks(width).map(|c| c.to_vec()).collect();
    let hand_array = PyArray2::from_vec2(py, &rows)
        .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
    Ok(hand_array.unbind())
}

/// Compute per-zone HAND summary statistics from 2D HAND and integer zone-ID arrays.
#[pyfunction]
#[pyo3(signature = (hand_array, zone_ids, nodata=-9999.0))]
fn py_zonal_hand_stats(
    py: Python<'_>,
    hand_array: PyReadonlyArray2<f32>,
    zone_ids: PyReadonlyArray2<i32>,
    nodata: f32,
) -> PyResult<Vec<PyZonalHandStats>> {
    let h_arr = hand_array.as_array();
    let z_arr = zone_ids.as_array();
    if h_arr.dim() != z_arr.dim() {
        return Err(pyo3::exceptions::PyValueError::new_err(
            "hand_array and zone_ids must have identical shape",
        ));
    }
    let h_flat: Vec<f32> = h_arr.iter().copied().collect();
    let z_flat: Vec<i32> = z_arr.iter().copied().collect();
    let stats = py
        .detach(|| compute_zonal_hand_stats(&h_flat, &z_flat, nodata))
        .map_err(|e| pyo3::exceptions::PyValueError::new_err(e.to_string()))?;

    Ok(stats
        .into_iter()
        .map(|s| PyZonalHandStats {
            zone_id: s.zone_id,
            valid_count: s.valid_count,
            min_m: s.min_m,
            mean_m: s.mean_m,
            max_m: s.max_m,
            frac_le_2m: s.frac_le_2m,
            frac_le_5m: s.frac_le_5m,
        })
        .collect())
}

/// Python module definition.
#[pymodule]
fn sentinelai_hand_kernel(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<PyHandConfig>()?;
    m.add_class::<PyHandResult>()?;
    m.add_class::<PyZonalHandStats>()?;
    m.add_function(wrap_pyfunction!(py_compute_hand, m)?)?;
    m.add_function(wrap_pyfunction!(py_compute_hand_array, m)?)?;
    m.add_function(wrap_pyfunction!(py_compute_hand_with_mask, m)?)?;
    m.add_function(wrap_pyfunction!(py_zonal_hand_stats, m)?)?;
    Ok(())
}
