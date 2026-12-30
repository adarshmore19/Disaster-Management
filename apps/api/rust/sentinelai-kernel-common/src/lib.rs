/// Shared types and utilities used across all SentinelAI Rust kernels.
use serde::{Deserialize, Serialize};
use std::fmt;

/// Kernel error type with thiserror-derived variants.
#[derive(Debug)]
#[non_exhaustive]
pub enum KernelError {
    InvalidInput(String),
    ComputationFailed(String),
    ResourceExhausted(String),
    ConfigError(String),
    IoError(String),
}

impl std::error::Error for KernelError {}

impl fmt::Display for KernelError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            KernelError::InvalidInput(msg) => write!(f, "Invalid input: {msg}"),
            KernelError::ComputationFailed(msg) => write!(f, "Computation failed: {msg}"),
            KernelError::ResourceExhausted(msg) => write!(f, "Resource exhausted: {msg}"),
            KernelError::ConfigError(msg) => write!(f, "Configuration error: {msg}"),
            KernelError::IoError(msg) => write!(f, "I/O error: {msg}"),
        }
    }
}

/// Configuration schema version for kernel configs.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct KernelConfig {
    /// Schema version for forward/backward compatibility
    pub schema_version: u8,
    /// Kernel-specific parameters
    pub params: serde_json::Value,
}

impl KernelConfig {
    /// Parse from TOML string
    pub fn from_toml(toml_str: &str) -> Result<Self, String> {
        let base: toml::Value = toml::from_str(toml_str).map_err(|e| e.to_string())?;
        let schema_version = base
            .get("schema_version")
            .and_then(|v| v.as_integer())
            .ok_or_else(|| "missing field: schema_version".to_string())?;
        let params = if let Some(p) = base.get("params") {
            serde_json::to_value(p).map_err(|e| e.to_string())?
        } else {
            serde_json::Value::Object(serde_json::Map::new())
        };
        Ok(Self {
            schema_version: schema_version as u8,
            params,
        })
    }

    /// Serialize to TOML string
    pub fn to_toml(&self) -> String {
        #[derive(Serialize)]
        struct TomlConfig<'a> {
            schema_version: u8,
            #[serde(skip_serializing_if = "serde_json::Value::is_null")]
            params: &'a serde_json::Value,
        }
        let cfg = TomlConfig {
            schema_version: self.schema_version,
            params: &self.params,
        };
        toml::to_string(&cfg).unwrap_or_default()
    }
}

/// Trait for validating input data before computation.
pub trait InputValidator: Send + Sync {
    /// Validate that input data is suitable for this kernel.
    fn validate(&self, input: &[u8]) -> Result<(), KernelError>;
}

/// Arrow RecordBatch validator for geometry-aware kernels.
#[derive(Debug)]
pub struct ArrowSchemaValidator {
    /// Expected Arrow schema fields
    pub required_fields: Vec<String>,
}

impl InputValidator for ArrowSchemaValidator {
    fn validate(&self, _input: &[u8]) -> Result<(), KernelError> {
        // Schema validation is handled at the PyO3 boundary
        Ok(())
    }
}

/// EWKB geometry wrapper for PostGIS interchange.
#[derive(Debug, Clone)]
pub struct WkbGeometry {
    /// Raw EWKB bytes
    pub bytes: Vec<u8>,
    /// Embedded SRID
    pub srid: i32,
}

impl WkbGeometry {
    /// Decode EWKB bytes into geometry components
    pub fn decode(&self) -> Result<(i32, Vec<u8>), KernelError> {
        if self.bytes.len() < 4 {
            return Err(KernelError::InvalidInput("EWKB too short".to_string()));
        }
        // First 4 bytes: header (byte order + type)
        let _byte_order =
            i32::from_be_bytes([self.bytes[0], self.bytes[1], self.bytes[2], self.bytes[3]]);
        Ok((self.srid, self.bytes[4..].to_vec()))
    }
}

/// Canonical CRS identifiers used throughout the system.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum Crs {
    /// WGS 84 / Pseudo-Mercator
    EPSG3857,
    /// WGS 84 geographic
    EPSG4326,
    /// UTM Zone 44N (for Chandrapur, India)
    UTM44N,
    /// Local storage CRS for Chandrapur
    #[default]
    EPSG32644,
}

impl fmt::Display for Crs {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Crs::EPSG3857 => write!(f, "EPSG:3857"),
            Crs::EPSG4326 => write!(f, "EPSG:4326"),
            Crs::UTM44N => write!(f, "EPSG:32644"),
            Crs::EPSG32644 => write!(f, "EPSG:32644"),
        }
    }
}

/// Height Above Nearest Drainage (HAND) computation configuration.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HandConfig {
    /// Number of D8 neighbors to consider (4 or 8)
    pub d8_neighbors: u8,
    /// No-data value in the DEM
    pub nodata: f32,
    /// Output data type precision
    pub output_dtype: Dtype,
    /// Temporal cutoff for drainage analysis
    pub train_cutoff_timestamp: Option<String>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum Dtype {
    F32,
    F64,
}

impl Default for HandConfig {
    fn default() -> Self {
        HandConfig {
            d8_neighbors: 8,
            nodata: -9999.0,
            output_dtype: Dtype::F32,
            train_cutoff_timestamp: None,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_kernel_config_from_toml() {
        let toml_str = r#"schema_version = 2
params = { d8_neighbors = 8, nodata = -9999.0 }"#;
        let config = KernelConfig::from_toml(toml_str).unwrap();
        assert_eq!(config.schema_version, 2);
        assert_eq!(config.params["d8_neighbors"].as_u64().unwrap(), 8);
    }

    #[test]
    fn test_hand_config_default() {
        let config = HandConfig::default();
        assert_eq!(config.d8_neighbors, 8);
        assert_eq!(config.nodata, -9999.0);
        assert!(matches!(config.output_dtype, Dtype::F32));
    }

    #[test]
    fn test_crs_display() {
        assert_eq!(format!("{}", Crs::EPSG32644), "EPSG:32644");
        assert_eq!(format!("{}", Crs::EPSG4326), "EPSG:4326");
    }
}
