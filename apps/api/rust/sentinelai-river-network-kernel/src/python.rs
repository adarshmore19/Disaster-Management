#![allow(clippy::useless_conversion)]
//! PyO3 bindings for HydroRIVERS petgraph DAG traversal kernel.

use pyo3::prelude::*;

use crate::{trace_downstream_path, trace_upstream_dag, RiverSegmentEdge};

#[pyclass]
#[derive(Clone)]
pub struct PyUpstreamTraceResult {
    #[pyo3(get)]
    pub anchor_id: String,
    #[pyo3(get)]
    pub upstream_segment_ids: Vec<String>,
    #[pyo3(get)]
    pub upstream_count: usize,
    #[pyo3(get)]
    pub total_upstream_length_km: f64,
    #[pyo3(get)]
    pub anchor_catchment_sq_km: f64,
    #[pyo3(get)]
    pub is_headwater: bool,
}

type EdgeTuple = (String, Option<String>, f64, f64, i32);

/// Trace upstream river segments for a list of anchor segment IDs.
///
/// `edges`: list of `(segment_id, next_down_id, length_km, catchment_sq_km, river_order)`.
#[pyfunction]
#[pyo3(signature = (edges, anchor_ids, max_hops=None))]
fn py_trace_upstream(
    py: Python<'_>,
    edges: Vec<EdgeTuple>,
    anchor_ids: Vec<String>,
    max_hops: Option<usize>,
) -> PyResult<Vec<PyUpstreamTraceResult>> {
    let parsed: Vec<RiverSegmentEdge> = edges
        .into_iter()
        .map(
            |(segment_id, next_down_id, length_km, catchment_sq_km, river_order)| {
                RiverSegmentEdge {
                    segment_id,
                    next_down_id,
                    length_km,
                    catchment_sq_km,
                    river_order,
                }
            },
        )
        .collect();

    let res = py
        .detach(|| trace_upstream_dag(&parsed, &anchor_ids, max_hops))
        .map_err(|e| pyo3::exceptions::PyValueError::new_err(e.to_string()))?;

    Ok(res
        .into_iter()
        .map(|r| PyUpstreamTraceResult {
            anchor_id: r.anchor_id,
            upstream_segment_ids: r.upstream_segment_ids,
            upstream_count: r.upstream_count,
            total_upstream_length_km: r.total_upstream_length_km,
            anchor_catchment_sq_km: r.anchor_catchment_sq_km,
            is_headwater: r.is_headwater,
        })
        .collect())
}

/// Trace downstream river path from `start_id` until outlet or cycle.
#[pyfunction]
#[pyo3(signature = (edges, start_id))]
fn py_trace_downstream(
    py: Python<'_>,
    edges: Vec<EdgeTuple>,
    start_id: String,
) -> PyResult<Vec<String>> {
    let parsed: Vec<RiverSegmentEdge> = edges
        .into_iter()
        .map(
            |(segment_id, next_down_id, length_km, catchment_sq_km, river_order)| {
                RiverSegmentEdge {
                    segment_id,
                    next_down_id,
                    length_km,
                    catchment_sq_km,
                    river_order,
                }
            },
        )
        .collect();

    py.detach(|| trace_downstream_path(&parsed, &start_id))
        .map_err(|e| pyo3::exceptions::PyValueError::new_err(e.to_string()))
}

#[pymodule]
fn sentinelai_river_network_kernel(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<PyUpstreamTraceResult>()?;
    m.add_function(wrap_pyfunction!(py_trace_upstream, m)?)?;
    m.add_function(wrap_pyfunction!(py_trace_downstream, m)?)?;
    Ok(())
}
