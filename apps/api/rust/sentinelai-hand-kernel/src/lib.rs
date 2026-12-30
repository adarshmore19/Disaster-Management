#![forbid(unsafe_code)]
//! HAND (Height Above Nearest Drainage) and terrain zonal statistics kernel.
//!
//! Pure-function computation over DEM grids with optional drainage mask,
//! flat-area BFS routing, iterative path-compressed drainage elevation propagation,
//! and rayon-parallel HAND extraction.

use std::collections::VecDeque;

use rayon::prelude::*;
use sentinelai_kernel_common::{Dtype, KernelError};
use serde::{Deserialize, Serialize};
use thiserror::Error;
use tracing::info;

mod python;

/// Result of HAND computation for a single DEM cell.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct HandResult {
    /// DEM cell index (flattened row-major position)
    pub cell_idx: usize,
    /// Height above nearest drainage (meters)
    pub hand_meters: f32,
    /// Whether cell is a drainage / outlet cell
    pub is_outlet: bool,
}

/// Per-zone HAND summary statistics.
#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
pub struct ZonalHandStats {
    pub zone_id: i32,
    pub valid_count: usize,
    pub min_m: f32,
    pub mean_m: f32,
    pub max_m: f32,
    pub frac_le_2m: f32,
    pub frac_le_5m: f32,
}

/// Configuration for HAND computation kernel.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HandKernelConfig {
    /// Neighbor connectivity (4 or 8)
    pub d8_neighbors: u8,
    /// No-data value in the DEM
    pub nodata: f32,
    /// Output data type precision
    pub output_dtype: Dtype,
    /// Temporal cutoff metadata
    pub train_cutoff_timestamp: Option<String>,
}

impl Default for HandKernelConfig {
    fn default() -> Self {
        HandKernelConfig {
            d8_neighbors: 8,
            nodata: -9999.0,
            output_dtype: Dtype::F32,
            train_cutoff_timestamp: None,
        }
    }
}

/// Error type for HAND kernel.
#[derive(Debug, Error)]
pub enum HandKernelError {
    #[error("Invalid DEM: {0}")]
    InvalidDem(String),
    #[error("Invalid config: {0}")]
    InvalidConfig(String),
}

impl From<HandKernelError> for KernelError {
    fn from(e: HandKernelError) -> Self {
        KernelError::InvalidInput(e.to_string())
    }
}

#[inline]
fn is_nodata(val: f32, nodata: f32) -> bool {
    !val.is_finite() || val == nodata
}

fn neighbor_offsets(d8_neighbors: u8) -> &'static [(isize, isize, f32)] {
    const D4: [(isize, isize, f32); 4] = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0)];
    const D8: [(isize, isize, f32); 8] = [
        (-1, -1, std::f32::consts::SQRT_2),
        (-1, 0, 1.0),
        (-1, 1, std::f32::consts::SQRT_2),
        (0, -1, 1.0),
        (0, 1, 1.0),
        (1, -1, std::f32::consts::SQRT_2),
        (1, 0, 1.0),
        (1, 1, std::f32::consts::SQRT_2),
    ];
    if d8_neighbors == 4 {
        &D4
    } else {
        &D8
    }
}

/// Compute true D8/D4 Height Above Nearest Drainage (HAND).
///
/// When `river_mask` is `Some(mask)`, any valid cell with `mask[i] != 0` is treated as a
/// drainage channel cell (`HAND = 0.0`). Non-river cells route downslope via steepest descent
/// (with flat-plateau BFS routing toward equal-elevation draining neighbors) until reaching a
/// drainage channel cell or local pit outlet.
pub fn compute_hand_with_mask(
    dem_pixels: &[f32],
    river_mask: Option<&[u8]>,
    width: usize,
    height: usize,
    config: &HandKernelConfig,
) -> Result<Vec<HandResult>, KernelError> {
    if dem_pixels.is_empty() || width == 0 || height == 0 {
        return Err(KernelError::InvalidInput(
            "DEM must have at least one cell".to_string(),
        ));
    }
    let total = width
        .checked_mul(height)
        .ok_or_else(|| KernelError::InvalidInput("DEM dimensions overflow".to_string()))?;
    if dem_pixels.len() != total {
        return Err(KernelError::InvalidInput(format!(
            "DEM size {} doesn't match width={} * height={}",
            dem_pixels.len(),
            width,
            height
        )));
    }
    if let Some(mask) = river_mask {
        if mask.len() != total {
            return Err(KernelError::InvalidInput(format!(
                "River mask size {} doesn't match DEM size {}",
                mask.len(),
                total
            )));
        }
    }
    if config.d8_neighbors != 4 && config.d8_neighbors != 8 {
        return Err(KernelError::InvalidInput(format!(
            "d8_neighbors must be 4 or 8, got {}",
            config.d8_neighbors
        )));
    }

    let offsets = neighbor_offsets(config.d8_neighbors);
    let mut is_river = vec![false; total];
    if let Some(mask) = river_mask {
        for i in 0..total {
            is_river[i] = mask[i] != 0 && !is_nodata(dem_pixels[i], config.nodata);
        }
    }

    // Step 1: Compute steepest-descent downstream pointer in parallel.
    let downstream: Vec<Option<usize>> = (0..total)
        .into_par_iter()
        .map(|idx| {
            let elev = dem_pixels[idx];
            if is_nodata(elev, config.nodata) || is_river[idx] {
                return None;
            }
            let row = (idx / width) as isize;
            let col = (idx % width) as isize;

            let mut best_slope = 0.0_f32;
            let mut best_neighbor: Option<usize> = None;

            for &(dr, dc, dist) in offsets {
                let nr = row + dr;
                let nc = col + dc;
                if nr < 0 || nr >= height as isize || nc < 0 || nc >= width as isize {
                    continue;
                }
                let nidx = (nr as usize) * width + (nc as usize);
                let nelev = dem_pixels[nidx];
                if is_nodata(nelev, config.nodata) {
                    continue;
                }
                let drop = elev - nelev;
                if drop > 0.0 {
                    let slope = drop / dist;
                    if slope > best_slope {
                        best_slope = slope;
                        best_neighbor = Some(nidx);
                    }
                }
            }
            best_neighbor
        })
        .collect();

    let mut resolved_downstream = downstream;

    // Step 2: Resolve flat areas via BFS outward from river/draining cells across equal elevations.
    let mut bfs_queue = VecDeque::new();
    for idx in 0..total {
        if !is_nodata(dem_pixels[idx], config.nodata)
            && (is_river[idx] || resolved_downstream[idx].is_some())
        {
            bfs_queue.push_back(idx);
        }
    }

    while let Some(cur) = bfs_queue.pop_front() {
        let cur_elev = dem_pixels[cur];
        let row = (cur / width) as isize;
        let col = (cur % width) as isize;
        for &(dr, dc, _) in offsets {
            let nr = row + dr;
            let nc = col + dc;
            if nr < 0 || nr >= height as isize || nc < 0 || nc >= width as isize {
                continue;
            }
            let nidx = (nr as usize) * width + (nc as usize);
            if !is_river[nidx]
                && resolved_downstream[nidx].is_none()
                && !is_nodata(dem_pixels[nidx], config.nodata)
                && dem_pixels[nidx] == cur_elev
            {
                resolved_downstream[nidx] = Some(cur);
                bfs_queue.push_back(nidx);
            }
        }
    }

    // Step 3: Iterative path-compressed drainage elevation propagation.
    let mut drain_elev = vec![f32::NAN; total];
    let mut path_buf: Vec<usize> = Vec::with_capacity(64);
    for idx in 0..total {
        let elev = dem_pixels[idx];
        if is_nodata(elev, config.nodata) || !drain_elev[idx].is_nan() {
            continue;
        }
        path_buf.clear();
        let mut cur = idx;
        let sink_elev = loop {
            if !drain_elev[cur].is_nan() {
                break drain_elev[cur];
            }
            path_buf.push(cur);
            if let Some(nxt) = resolved_downstream[cur] {
                if path_buf.len() > total {
                    // Cycle safety fallback: anchor at current elevation
                    break dem_pixels[cur];
                }
                cur = nxt;
            } else {
                // Reached river cell or local outlet pit
                break dem_pixels[cur];
            }
        };
        for &p in &path_buf {
            drain_elev[p] = sink_elev;
        }
    }

    // Step 4: Parallel HAND calculation.
    let results: Vec<HandResult> = (0..total)
        .into_par_iter()
        .map(|idx| {
            let elev = dem_pixels[idx];
            if is_nodata(elev, config.nodata) {
                return HandResult {
                    cell_idx: idx,
                    hand_meters: config.nodata,
                    is_outlet: false,
                };
            }
            let hand = (elev - drain_elev[idx]).max(0.0);
            HandResult {
                cell_idx: idx,
                hand_meters: hand,
                is_outlet: is_river[idx] || resolved_downstream[idx].is_none(),
            }
        })
        .collect();

    info!("HAND computation complete: {} cells", results.len());
    Ok(results)
}

/// Backward-compatible wrapper computing topographic D8 HAND without an external river mask.
pub fn compute_hand(
    dem_pixels: &[f32],
    width: usize,
    height: usize,
    config: &HandKernelConfig,
) -> Result<Vec<HandResult>, KernelError> {
    compute_hand_with_mask(dem_pixels, None, width, height, config)
}

/// Compute per-zone HAND summary statistics (zone_id 1..=num_zones; 0 = outside zones).
pub fn compute_zonal_hand_stats(
    hand_pixels: &[f32],
    zone_ids: &[i32],
    nodata: f32,
) -> Result<Vec<ZonalHandStats>, KernelError> {
    if hand_pixels.len() != zone_ids.len() {
        return Err(KernelError::InvalidInput(format!(
            "hand_pixels len {} != zone_ids len {}",
            hand_pixels.len(),
            zone_ids.len()
        )));
    }
    let mut acc: std::collections::BTreeMap<i32, (usize, f32, f64, f32, usize, usize)> =
        std::collections::BTreeMap::new();

    for (&val, &zid) in hand_pixels.iter().zip(zone_ids.iter()) {
        if zid <= 0 || is_nodata(val, nodata) {
            continue;
        }
        let entry = acc
            .entry(zid)
            .or_insert((0, f32::INFINITY, 0.0_f64, f32::NEG_INFINITY, 0, 0));
        entry.0 += 1;
        entry.1 = entry.1.min(val);
        entry.2 += val as f64;
        entry.3 = entry.3.max(val);
        if val <= 2.0 {
            entry.4 += 1;
        }
        if val <= 5.0 {
            entry.5 += 1;
        }
    }

    Ok(acc
        .into_iter()
        .map(|(zone_id, (cnt, min_m, sum_m, max_m, le2, le5))| {
            let denom = cnt as f32;
            ZonalHandStats {
                zone_id,
                valid_count: cnt,
                min_m,
                mean_m: (sum_m / cnt as f64) as f32,
                max_m,
                frac_le_2m: le2 as f32 / denom,
                frac_le_5m: le5 as f32 / denom,
            }
        })
        .collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_hand_config_default() {
        let config = HandKernelConfig::default();
        assert_eq!(config.d8_neighbors, 8);
        assert_eq!(config.nodata, -9999.0);
        assert!(matches!(config.output_dtype, Dtype::F32));
    }

    #[test]
    fn test_compute_hand_with_river_mask_multi_step_drainage() {
        // 3x3 slope draining to bottom-right river cell (2, 2) at elevation 10m:
        // 30 25 22
        // 24 20 15
        // 21 16 10 (river)
        let dem = vec![30.0, 25.0, 22.0, 24.0, 20.0, 15.0, 21.0, 16.0, 10.0];
        let mask = vec![0, 0, 0, 0, 0, 0, 0, 0, 1];
        let config = HandKernelConfig::default();
        let res = compute_hand_with_mask(&dem, Some(&mask), 3, 3, &config).unwrap();

        // Top-left (30m) flows diagonally through (20m) to river (10m) -> HAND = 20.0m!
        assert!((res[0].hand_meters - 20.0).abs() < 1e-5);
        assert!((res[4].hand_meters - 10.0).abs() < 1e-5);
        assert!((res[8].hand_meters - 0.0).abs() < 1e-5);
        assert!(res[8].is_outlet);
    }

    #[test]
    fn test_compute_hand_with_flat_dem() {
        let dem: Vec<f32> = vec![100.0; 16];
        let config = HandKernelConfig::default();
        let results = compute_hand(&dem, 4, 4, &config).unwrap();
        assert_eq!(results.len(), 16);
        for r in &results {
            assert_eq!(r.hand_meters, 0.0);
        }
    }

    #[test]
    fn test_compute_hand_nodata_preserved() {
        let dem = vec![100.0, 95.0, -9999.0, 90.0];
        let config = HandKernelConfig::default();
        let results = compute_hand(&dem, 2, 2, &config).unwrap();
        assert_eq!(results[2].hand_meters, -9999.0);
        assert!((results[0].hand_meters - 10.0).abs() < 1e-5);
    }

    #[test]
    fn test_zonal_hand_stats() {
        let hand = vec![0.0, 1.5, 4.0, 8.0, -9999.0];
        let zones = vec![1, 1, 1, 2, 1];
        let stats = compute_zonal_hand_stats(&hand, &zones, -9999.0).unwrap();
        assert_eq!(stats.len(), 2);
        assert_eq!(stats[0].zone_id, 1);
        assert_eq!(stats[0].valid_count, 3);
        assert!((stats[0].frac_le_2m - (2.0 / 3.0)).abs() < 1e-5);
        assert!((stats[0].frac_le_5m - 1.0).abs() < 1e-5);
    }
}
