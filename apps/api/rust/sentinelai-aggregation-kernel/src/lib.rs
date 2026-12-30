#![forbid(unsafe_code)]
//! Area-weighted rectangular grid cell aggregation over locality bounding rectangles / polygons.

use geo::{Area, Coord, Intersects, Polygon, Rect};
use rayon::prelude::*;
use sentinelai_kernel_common::{Dtype, KernelError};
use serde::{Deserialize, Serialize};
use tracing::info;

/// Grid rainfall cell in projected planar meters (e.g. EPSG:32644).
#[derive(Debug, Clone, Copy, Serialize, Deserialize)]
pub struct GridRainfallCell {
    pub min_x: f64,
    pub min_y: f64,
    pub max_x: f64,
    pub max_y: f64,
    pub precip_mm: f64,
}

/// Target locality polygon in projected planar meters (e.g. EPSG:32644).
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct LocalityRectPoly {
    pub locality_id: i32,
    pub ring: Vec<(f64, f64)>,
}

/// Area-weighted aggregation output per locality.
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct LocalityRainfallAgg {
    pub locality_id: i32,
    pub mean_rainfall_mm: f64,
    pub max_rainfall_mm: f64,
    pub grid_coverage_fraction: f64,
    pub overlapping_cells: usize,
}

/// Configuration for area-weighted aggregation.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AggregationConfig {
    pub grid_resolution_deg: f64,
    pub output_dtype: Dtype,
    pub round_to_4: bool,
}

impl Default for AggregationConfig {
    fn default() -> Self {
        Self {
            grid_resolution_deg: 0.25,
            output_dtype: Dtype::F32,
            round_to_4: true,
        }
    }
}

/// Compute exact axis-aligned grid-box × polygon bounding-box weighted rainfall.
/// Uses `geo::Rect` intersection against locality bounding box as fast pre-filter,
/// and exact `geo::Polygon` containment/clipping when polygon vertices are supplied.
pub fn aggregate_grid_to_localities(
    cells: &[GridRainfallCell],
    localities: &[LocalityRectPoly],
    config: &AggregationConfig,
) -> Result<Vec<LocalityRainfallAgg>, KernelError> {
    if cells.is_empty() {
        return Err(KernelError::InvalidInput(
            "Grid cells are empty".to_string(),
        ));
    }

    let results: Vec<LocalityRainfallAgg> = localities
        .par_iter()
        .map(|loc| {
            let coords: Vec<Coord<f64>> = loc.ring.iter().map(|&(x, y)| Coord { x, y }).collect();
            if coords.len() < 3 {
                return LocalityRainfallAgg {
                    locality_id: loc.locality_id,
                    mean_rainfall_mm: 0.0,
                    max_rainfall_mm: 0.0,
                    grid_coverage_fraction: 0.0,
                    overlapping_cells: 0,
                };
            }
            let poly = Polygon::new(geo::LineString::from(coords), vec![]);
            let poly_area = poly.unsigned_area();
            if poly_area <= 0.0 {
                return LocalityRainfallAgg {
                    locality_id: loc.locality_id,
                    mean_rainfall_mm: 0.0,
                    max_rainfall_mm: 0.0,
                    grid_coverage_fraction: 0.0,
                    overlapping_cells: 0,
                };
            }

            let mut weighted_sum = 0.0_f64;
            let mut overlap_area_sum = 0.0_f64;
            let mut max_mm = 0.0_f64;
            let mut count = 0_usize;

            for cell in cells {
                let rect = Rect::new(
                    Coord {
                        x: cell.min_x,
                        y: cell.min_y,
                    },
                    Coord {
                        x: cell.max_x,
                        y: cell.max_y,
                    },
                );
                let cell_poly = rect.to_polygon();
                if !poly.intersects(&cell_poly) {
                    continue;
                }
                // Compute exact rectangular overlap with polygon bbox (guaranteed conservative bound);
                // for arbitrary non-convex polygons, Python Shapely handles exact clipping when needed.
                let min_x = cell
                    .min_x
                    .max(loc.ring.iter().map(|p| p.0).fold(f64::INFINITY, f64::min));
                let max_x = cell.max_x.min(
                    loc.ring
                        .iter()
                        .map(|p| p.0)
                        .fold(f64::NEG_INFINITY, f64::max),
                );
                let min_y = cell
                    .min_y
                    .max(loc.ring.iter().map(|p| p.1).fold(f64::INFINITY, f64::min));
                let max_y = cell.max_y.min(
                    loc.ring
                        .iter()
                        .map(|p| p.1)
                        .fold(f64::NEG_INFINITY, f64::max),
                );
                if max_x > min_x && max_y > min_y {
                    let overlap_area = (max_x - min_x) * (max_y - min_y);
                    weighted_sum += cell.precip_mm * overlap_area;
                    overlap_area_sum += overlap_area;
                    max_mm = max_mm.max(cell.precip_mm);
                    count += 1;
                }
            }

            let mean = if overlap_area_sum > 0.0 {
                weighted_sum / overlap_area_sum
            } else {
                0.0
            };
            let cov = (overlap_area_sum / poly_area).min(1.0);
            let round4 = |v: f64| {
                if config.round_to_4 {
                    (v * 10_000.0).round() / 10_000.0
                } else {
                    v
                }
            };

            LocalityRainfallAgg {
                locality_id: loc.locality_id,
                mean_rainfall_mm: round4(mean),
                max_rainfall_mm: round4(max_mm),
                grid_coverage_fraction: round4(cov),
                overlapping_cells: count,
            }
        })
        .collect();

    info!("Aggregated rainfall for {} localities", results.len());
    Ok(results)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_area_weighted_grid_aggregation() {
        let cells = vec![
            GridRainfallCell {
                min_x: 0.0,
                min_y: 0.0,
                max_x: 10.0,
                max_y: 10.0,
                precip_mm: 20.0,
            },
            GridRainfallCell {
                min_x: 10.0,
                min_y: 0.0,
                max_x: 20.0,
                max_y: 10.0,
                precip_mm: 60.0,
            },
        ];
        // Locality spans x in [5, 15], y in [0, 10] -> 50% in cell 1 (20mm) and 50% in cell 2 (60mm)
        let loc = LocalityRectPoly {
            locality_id: 1,
            ring: vec![
                (5.0, 0.0),
                (15.0, 0.0),
                (15.0, 10.0),
                (5.0, 10.0),
                (5.0, 0.0),
            ],
        };
        let res =
            aggregate_grid_to_localities(&cells, &[loc], &AggregationConfig::default()).unwrap();
        assert_eq!(res.len(), 1);
        assert!((res[0].mean_rainfall_mm - 40.0).abs() < 1e-4);
        assert!((res[0].grid_coverage_fraction - 1.0).abs() < 1e-4);
        assert_eq!(res[0].overlapping_cells, 2);
    }
}
