#![forbid(unsafe_code)]
//! Satellite scene metadata normalization kernel.

use geojson::{Feature, GeoJson};
use sentinelai_kernel_common::{Crs, KernelError};
use serde::{Deserialize, Serialize};
use tracing::info;

/// Normalized satellite scene metadata.
#[derive(Debug, Clone, Serialize)]
pub struct NormalizedScene {
    pub scene_id: String,
    pub acquisition_date: String,
    pub orbit: Option<String>,
    pub polarization: Option<String>,
    pub product_type: String,
    pub processing_status: String,
    pub flood_extent_available: bool,
    pub has_footprint_geometry: bool,
    pub processing_version: String,
    pub target_crs: String,
}

/// Satellite kernel configuration.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SatelliteConfig {
    pub target_crs: Crs,
    pub min_overlap_fraction: f64,
    pub max_scenes_per_batch: usize,
}

impl Default for SatelliteConfig {
    fn default() -> Self {
        SatelliteConfig {
            target_crs: Crs::EPSG32644,
            min_overlap_fraction: 0.1,
            max_scenes_per_batch: 500,
        }
    }
}

/// Normalize raw Sentinel-1 GeoJSON Feature/FeatureCollection metadata.
pub fn normalize_sentinel1_scenes(
    scenes_json: &str,
    config: &SatelliteConfig,
) -> Result<Vec<NormalizedScene>, KernelError> {
    let geojson = scenes_json
        .parse::<GeoJson>()
        .map_err(|e| KernelError::InvalidInput(format!("Failed to parse GeoJSON: {e}")))?;

    let mut results = Vec::new();

    match geojson {
        GeoJson::FeatureCollection(fc) => {
            for feature in fc.features.into_iter().take(config.max_scenes_per_batch) {
                results.push(normalize_single_scene(feature, config)?);
            }
        }
        GeoJson::Feature(feature) => {
            results.push(normalize_single_scene(feature, config)?);
        }
        _ => {
            return Err(KernelError::InvalidInput(
                "Expected GeoJSON Feature or FeatureCollection".to_string(),
            ));
        }
    }

    info!("Satellite normalization complete: {} scenes", results.len());
    Ok(results)
}

fn normalize_single_scene(
    feature: Feature,
    config: &SatelliteConfig,
) -> Result<NormalizedScene, KernelError> {
    let props = feature
        .properties
        .ok_or_else(|| KernelError::InvalidInput("Scene feature has no properties".to_string()))?;

    let scene_id = props
        .get("scene_id")
        .or_else(|| props.get("product_id"))
        .and_then(|v| v.as_str())
        .map(String::from)
        .ok_or_else(|| {
            KernelError::InvalidInput("Missing required 'scene_id' or 'product_id'".to_string())
        })?;

    let acquisition_date = props
        .get("acquisition_date")
        .and_then(|v| v.as_str())
        .map(String::from)
        .ok_or_else(|| {
            KernelError::InvalidInput("Missing required 'acquisition_date'".to_string())
        })?;

    let orbit = props
        .get("orbit")
        .and_then(|v| v.as_str())
        .map(String::from);
    let polarization = props
        .get("polarization")
        .and_then(|v| v.as_str())
        .map(String::from);
    let product_type = props
        .get("product_type")
        .and_then(|v| v.as_str())
        .map(String::from)
        .unwrap_or_else(|| "GRD".to_string());
    let processing_status = props
        .get("processing_status")
        .and_then(|v| v.as_str())
        .map(String::from)
        .unwrap_or_else(|| "pending".to_string());
    let flood_extent_available = props
        .get("flood_extent_available")
        .and_then(|v| v.as_bool())
        .unwrap_or(false);

    Ok(NormalizedScene {
        scene_id,
        acquisition_date,
        orbit,
        polarization,
        product_type,
        processing_status,
        flood_extent_available,
        has_footprint_geometry: feature.geometry.is_some(),
        processing_version: "phase1_3_v1".to_string(),
        target_crs: config.target_crs.to_string(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_normalize_sentinel1_empty() {
        let geojson = r#"{"type": "FeatureCollection", "features": []}"#;
        let results = normalize_sentinel1_scenes(geojson, &SatelliteConfig::default()).unwrap();
        assert!(results.is_empty());
    }

    #[test]
    fn test_normalize_sentinel1_single() {
        let geojson = r#"{
            "type": "FeatureCollection",
            "features": [{
                "type": "Feature",
                "properties": {
                    "scene_id": "S1A_IW_GRDH_1SDV_20240101T000000",
                    "acquisition_date": "2024-01-01T00:00:00Z",
                    "orbit": "ASCENDING",
                    "polarization": "VV+VH",
                    "product_type": "GRD"
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[79.0, 19.0], [80.0, 19.0], [80.0, 20.0], [79.0, 20.0], [79.0, 19.0]]]
                }
            }]
        }"#;
        let results = normalize_sentinel1_scenes(geojson, &SatelliteConfig::default()).unwrap();
        assert_eq!(results.len(), 1);
        assert!(results[0].has_footprint_geometry);
    }

    #[test]
    fn test_normalize_missing_scene_id() {
        let geojson = r#"{"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"acquisition_date": "2024-01-01T00:00:00Z"}}]}"#;
        assert!(normalize_sentinel1_scenes(geojson, &SatelliteConfig::default()).is_err());
    }
}
