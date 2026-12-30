#![forbid(unsafe_code)]
//! HydroRIVERS DAG traversal kernel powered by `petgraph`.
//!
//! Replaces recursive Python graph loops for upstream catchment tracing and
//! downstream confluence path resolution over directed river segment graphs.

use std::collections::{HashMap, HashSet, VecDeque};

use petgraph::graph::{DiGraph, NodeIndex};
use petgraph::Direction;
use sentinelai_kernel_common::KernelError;
use serde::{Deserialize, Serialize};
use tracing::info;

mod python;

/// Directed river segment edge/node descriptor.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RiverSegmentEdge {
    pub segment_id: String,
    pub next_down_id: Option<String>,
    pub length_km: f64,
    pub catchment_sq_km: f64,
    pub river_order: i32,
}

/// Upstream catchment trace result for one anchor segment.
#[derive(Debug, Clone, Serialize)]
pub struct UpstreamTraceResult {
    pub anchor_id: String,
    pub upstream_segment_ids: Vec<String>,
    pub upstream_count: usize,
    pub total_upstream_length_km: f64,
    pub anchor_catchment_sq_km: f64,
    pub is_headwater: bool,
}

/// Build directed HydroRIVERS DAG (`segment -> next_down_id`) and trace upstream
/// segments from each requested anchor ID within `max_hops`.
pub fn trace_upstream_dag(
    segments: &[RiverSegmentEdge],
    anchor_ids: &[String],
    max_hops: Option<usize>,
) -> Result<Vec<UpstreamTraceResult>, KernelError> {
    if anchor_ids.is_empty() {
        return Ok(vec![]);
    }

    let mut graph: DiGraph<usize, ()> = DiGraph::with_capacity(segments.len(), segments.len());
    let mut id_to_node: HashMap<&str, NodeIndex> = HashMap::with_capacity(segments.len());

    for (idx, seg) in segments.iter().enumerate() {
        let node = graph.add_node(idx);
        id_to_node.insert(seg.segment_id.as_str(), node);
    }

    for seg in segments {
        if let Some(ref down_id) = seg.next_down_id {
            if down_id != "0" {
                if let (Some(&u), Some(&v)) = (
                    id_to_node.get(seg.segment_id.as_str()),
                    id_to_node.get(down_id.as_str()),
                ) {
                    if u != v {
                        graph.add_edge(u, v, ());
                    }
                }
            }
        }
    }

    let mut results = Vec::with_capacity(anchor_ids.len());
    let hop_limit = max_hops.unwrap_or(usize::MAX);

    for anchor_id in anchor_ids {
        let Some(&anchor_node) = id_to_node.get(anchor_id.as_str()) else {
            return Err(KernelError::InvalidInput(format!(
                "Anchor segment not found in DAG: {anchor_id}"
            )));
        };

        let anchor_seg = &segments[graph[anchor_node]];
        let mut visited: HashSet<NodeIndex> = HashSet::new();
        let mut queue: VecDeque<(NodeIndex, usize)> = VecDeque::new();
        visited.insert(anchor_node);
        queue.push_back((anchor_node, 0));

        let mut upstream_ids = Vec::new();
        let mut total_length_km = 0.0_f64;

        while let Some((cur, depth)) = queue.pop_front() {
            if depth >= hop_limit {
                continue;
            }
            for pred in graph.neighbors_directed(cur, Direction::Incoming) {
                if visited.insert(pred) {
                    let pred_seg = &segments[graph[pred]];
                    upstream_ids.push(pred_seg.segment_id.clone());
                    total_length_km += pred_seg.length_km.max(0.0);
                    queue.push_back((pred, depth + 1));
                }
            }
        }

        let upstream_count = upstream_ids.len();
        results.push(UpstreamTraceResult {
            anchor_id: anchor_id.clone(),
            upstream_segment_ids: upstream_ids,
            upstream_count,
            total_upstream_length_km: total_length_km,
            anchor_catchment_sq_km: anchor_seg.catchment_sq_km,
            is_headwater: upstream_count == 0,
        });
    }

    info!(
        "River DAG upstream trace complete for {} anchors over {} segments",
        anchor_ids.len(),
        segments.len()
    );
    Ok(results)
}

/// Walk downstream along `next_down_id` links from `start_id` with cycle protection.
pub fn trace_downstream_path(
    segments: &[RiverSegmentEdge],
    start_id: &str,
) -> Result<Vec<String>, KernelError> {
    let by_id: HashMap<&str, &RiverSegmentEdge> = segments
        .iter()
        .map(|s| (s.segment_id.as_str(), s))
        .collect();

    if !by_id.contains_key(start_id) {
        return Err(KernelError::InvalidInput(format!(
            "Start segment not found: {start_id}"
        )));
    }

    let mut path = Vec::new();
    let mut seen = HashSet::new();
    let mut cur: Option<&str> = Some(start_id);

    while let Some(cid) = cur {
        if !seen.insert(cid) {
            break;
        }
        let Some(seg) = by_id.get(cid) else {
            break;
        };
        path.push(seg.segment_id.clone());
        cur = seg
            .next_down_id
            .as_deref()
            .filter(|d| *d != "0" && by_id.contains_key(*d));
    }

    Ok(path)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_edges() -> Vec<RiverSegmentEdge> {
        vec![
            RiverSegmentEdge {
                segment_id: "trib_a".to_string(),
                next_down_id: Some("main_1".to_string()),
                length_km: 4.5,
                catchment_sq_km: 120.0,
                river_order: 2,
            },
            RiverSegmentEdge {
                segment_id: "trib_b".to_string(),
                next_down_id: Some("main_1".to_string()),
                length_km: 3.0,
                catchment_sq_km: 80.0,
                river_order: 2,
            },
            RiverSegmentEdge {
                segment_id: "main_1".to_string(),
                next_down_id: Some("main_2".to_string()),
                length_km: 6.0,
                catchment_sq_km: 300.0,
                river_order: 4,
            },
            RiverSegmentEdge {
                segment_id: "main_2".to_string(),
                next_down_id: None,
                length_km: 8.0,
                catchment_sq_km: 500.0,
                river_order: 5,
            },
        ]
    }

    #[test]
    fn test_trace_upstream_dag() {
        let edges = sample_edges();
        let res = trace_upstream_dag(&edges, &["main_2".to_string()], None).unwrap();
        assert_eq!(res.len(), 1);
        assert_eq!(res[0].upstream_count, 3);
        assert!((res[0].total_upstream_length_km - 13.5).abs() < 1e-6);
        assert!(!res[0].is_headwater);
    }

    #[test]
    fn test_trace_upstream_headwater() {
        let edges = sample_edges();
        let res = trace_upstream_dag(&edges, &["trib_a".to_string()], None).unwrap();
        assert_eq!(res[0].upstream_count, 0);
        assert!(res[0].is_headwater);
    }

    #[test]
    fn test_trace_downstream_path() {
        let edges = sample_edges();
        let path = trace_downstream_path(&edges, "trib_a").unwrap();
        assert_eq!(path, vec!["trib_a", "main_1", "main_2"]);
    }
}
