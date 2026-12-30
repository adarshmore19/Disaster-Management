"""Integration and safety tests for the Phase C Flood Digital Twin APIs."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import IntegrationTestEnv


@pytest.mark.integration
def test_digital_twin_state_overlay_dossier_and_simulation_boundary(
    integration_env: IntegrationTestEnv,
) -> None:
    app = create_app(integration_env.settings)
    client = TestClient(app)

    state_res = client.get("/api/v1/digital-twin/state")
    assert state_res.status_code == 200
    state = state_res.json()
    assert state["storage_crs"] == "EPSG:32644"
    assert state["output_crs"] == "EPSG:4326"
    assert len(state["layers"]) == 12

    layer_map = {layer["layer_id"]: layer for layer in state["layers"]}
    assert layer_map["district_boundary"]["status"] == "available"
    assert layer_map["locality_polygons"]["status"] == "available"
    assert layer_map["critical_infrastructure"]["status"] == "unavailable"
    assert layer_map["critical_infrastructure"]["record_count"] == 0

    hr = state["hydraulic_readiness"]
    assert hr["can_run_physical_simulation"] is False
    assert hr["status"] == "blocked_missing_hydraulic_inputs"
    assert len(hr["missing_hydraulic_inputs"]) >= 3

    overlay_res = client.get("/api/v1/digital-twin/localities/overlay?simplify_m=200&limit=5")
    assert overlay_res.status_code == 200
    overlay = overlay_res.json()
    assert overlay["type"] == "FeatureCollection"
    assert len(overlay["features"]) > 0
    first_id = overlay["features"][0]["id"]

    dossier_res = client.get(f"/api/v1/digital-twin/localities/{first_id}")
    assert dossier_res.status_code == 200
    dossier = dossier_res.json()
    assert dossier["locality_id"] == first_id
    assert "evidence_separation_notes" in dossier

    sim_res = client.post(
        "/api/v1/digital-twin/simulation/evaluate",
        json={"scenario_name": "phase_c_boundary_audit"},
    )
    assert sim_res.status_code == 200
    sim = sim_res.json()
    assert sim["status"] == "blocked_missing_hydraulic_inputs"
    assert sim["simulation_kind"] == "hydraulic_boundary_check"

