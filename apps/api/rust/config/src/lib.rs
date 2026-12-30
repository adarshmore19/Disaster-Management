//! Configuration loading and management for SentinelAI kernels.

use serde::{Deserialize, Serialize};
use thiserror::Error;
use tracing::info;

#[derive(Debug, Error)]
pub enum ConfigError {
    #[error("Config file not found: {0}")]
    NotFound(String),
    #[error("TOML parse error: {0}")]
    TomlParse(String),
    #[error("Missing required field: {0}")]
    MissingField(String),
    #[error("Schema version mismatch: expected {expected}, got {actual}")]
    VersionMismatch { expected: u8, actual: u8 },
}

/// Kernel configuration loaded from TOML.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct KernelTomlConfig {
    /// Schema version for compatibility
    pub schema_version: u8,
    /// Kernel-specific parameters
    pub params: serde_json::Value,
}

/// Load kernel configuration from a TOML file.
pub fn load_kernel_config(path: &str) -> Result<KernelTomlConfig, ConfigError> {
    let content =
        std::fs::read_to_string(path).map_err(|e| ConfigError::NotFound(format!("{path}: {e}")))?;

    let value: toml::Table =
        toml::from_str(&content).map_err(|e| ConfigError::TomlParse(e.to_string()))?;

    let schema_version = value
        .get("schema_version")
        .and_then(|v| v.as_integer())
        .ok_or_else(|| ConfigError::MissingField("schema_version".to_string()))?;

    let params = value
        .get("params")
        .cloned()
        .unwrap_or_else(|| toml::Value::Table(toml::Table::new()));

    let params_json: serde_json::Value =
        serde_json::to_value(&params).map_err(|e| ConfigError::TomlParse(e.to_string()))?;

    let config = KernelTomlConfig {
        schema_version: schema_version as u8,
        params: params_json,
    };

    info!(
        "Loaded config from {path} (schema v{})",
        config.schema_version
    );

    Ok(config)
}

/// Validate configuration against expected schema version.
pub fn validate_schema_version(config: &KernelTomlConfig, expected: u8) -> Result<(), ConfigError> {
    if config.schema_version != expected {
        return Err(ConfigError::VersionMismatch {
            expected,
            actual: config.schema_version,
        });
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    #[test]
    fn test_load_kernel_config() {
        let temp_dir = std::env::temp_dir();
        let config_path = temp_dir.join("sentinelai_test_kernel_config.toml");

        let content = "schema_version = 2\n[params]\nd8_neighbors = 8\nnodata = -9999.0\n";
        fs::write(&config_path, content).unwrap();

        let config = load_kernel_config(config_path.to_str().unwrap()).unwrap();
        assert_eq!(config.schema_version, 2);
        assert_eq!(config.params["d8_neighbors"].as_u64().unwrap(), 8);

        fs::remove_file(&config_path).unwrap();
    }

    #[test]
    fn test_validate_schema_version_ok() {
        let config = KernelTomlConfig {
            schema_version: 2,
            params: serde_json::Value::Object(serde_json::Map::new()),
        };
        assert!(validate_schema_version(&config, 2).is_ok());
    }

    #[test]
    fn test_validate_schema_version_mismatch() {
        let config = KernelTomlConfig {
            schema_version: 1,
            params: serde_json::Value::Object(serde_json::Map::new()),
        };
        assert!(validate_schema_version(&config, 2).is_err());
    }
}
