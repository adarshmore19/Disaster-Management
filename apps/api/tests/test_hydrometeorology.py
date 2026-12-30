"""Unit tests for hydrometeorology models, read-only API endpoints, and request-ID logging."""

from __future__ import annotations

import json
import logging
import uuid
from collections.abc import Generator
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from fastapi.testclient import TestClient
from geoalchemy2 import Geometry
from sqlalchemy import Integer

from app.core.config import Settings
from app.core.logging import JsonFormatter
from app.db.session import get_db
from app.main import create_app
from app.models import (
    Base,
    FloodEvent,
    HydrologicalObservation,
    SatelliteScene,
    WeatherObservation,
)


class _FakeExecuteResult:
    def __init__(self, *, scalar: Any = None, rows: list[Any] | None = None, one: Any = None):
        self._scalar = scalar
        self._rows = rows or []
        self._one = one

    def scalar_one(self) -> Any:
        return self._scalar

    def all(self) -> list[Any]:
        return self._rows

    def one(self) -> Any:
        return self._one


class _FakeScalarsResult:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    def all(self) -> list[Any]:
        return self._rows


class _SequenceSession:
    """Minimal synchronous Session stub returning scripted execute/scalars results."""

    def __init__(
        self,
        execute_results: list[_FakeExecuteResult] | None = None,
        scalars_results: list[_FakeScalarsResult] | None = None,
    ) -> None:
        self._execute_results = list(execute_results or [])
        self._scalars_results = list(scalars_results or [])

    def execute(self, _stmt: Any) -> _FakeExecuteResult:
        return self._execute_results.pop(0)

    def scalars(self, _stmt: Any) -> _FakeScalarsResult:
        return self._scalars_results.pop(0)


def _client_with_session(
    base_settings: Settings, session_stub: _SequenceSession
) -> TestClient:
    app = create_app(base_settings)

    def _override_db() -> Generator[_SequenceSession, None, None]:
        yield session_stub

    app.dependency_overrides[get_db] = _override_db
    return TestClient(app)


def test_hydrometeorology_models_registered_with_integer_fks() -> None:
    expected_tables = {
        "data_ingestion_runs",
        "weather_observations",
        "hydrological_observations",
        "flood_events",
        "flood_event_evidence",
        "satellite_scenes",
    }
    assert expected_tables.issubset(Base.metadata.tables.keys())

    weather_loc_col = Base.metadata.tables["weather_observations"].c.locality_id
    hydro_station_col = Base.metadata.tables["hydrological_observations"].c.monitoring_station_id
    event_district_col = Base.metadata.tables["flood_events"].c.district_id

    assert isinstance(weather_loc_col.type, Integer)
    assert isinstance(hydro_station_col.type, Integer)
    assert isinstance(event_district_col.type, Integer)

    footprint_col = Base.metadata.tables["satellite_scenes"].c.footprint
    assert isinstance(footprint_col.type, Geometry)
    assert footprint_col.type.srid == 32644
    assert footprint_col.type.geometry_type == "MULTIPOLYGON"


def test_hydrometeorology_endpoints_empty_and_zero_states(base_settings: Settings) -> None:
    empty_list_session = _SequenceSession(
        execute_results=[
            _FakeExecuteResult(scalar=0),
            _FakeExecuteResult(rows=[]),
        ]
    )
    with _client_with_session(base_settings, empty_list_session) as client:
        res = client.get("/api/v1/hydrometeorology/rainfall")
    assert res.status_code == 200
    assert res.json() == {"items": [], "pagination": {"total": 0, "limit": 100, "offset": 0}}

    hydro_session = _SequenceSession(
        execute_results=[
            _FakeExecuteResult(scalar=0),
            _FakeExecuteResult(rows=[]),
        ]
    )
    with _client_with_session(base_settings, hydro_session) as client:
        res = client.get("/api/v1/hydrometeorology/hydrology")
    assert res.status_code == 200
    assert res.json() == {"items": [], "pagination": {"total": 0, "limit": 100, "offset": 0}}

    events_session = _SequenceSession(
        execute_results=[
            _FakeExecuteResult(scalar=0),
            _FakeExecuteResult(rows=[]),
        ]
    )
    with _client_with_session(base_settings, events_session) as client:
        res = client.get("/api/v1/hydrometeorology/flood-events")
    assert res.status_code == 200
    assert res.json() == {"items": [], "pagination": {"total": 0, "limit": 100, "offset": 0}}

    scenes_session = _SequenceSession(
        execute_results=[_FakeExecuteResult(scalar=0)],
        scalars_results=[_FakeScalarsResult([])],
    )
    with _client_with_session(base_settings, scenes_session) as client:
        res = client.get("/api/v1/hydrometeorology/satellite-scenes")
    assert res.status_code == 200
    assert res.json() == {"items": [], "pagination": {"total": 0, "limit": 100, "offset": 0}}

    avail_session = _SequenceSession(
        execute_results=[
            _FakeExecuteResult(one=(0, 0)),
            _FakeExecuteResult(scalar=4),
            _FakeExecuteResult(scalar=0),
            _FakeExecuteResult(scalar=0),
            _FakeExecuteResult(scalar=0),
            _FakeExecuteResult(scalar=0),
            _FakeExecuteResult(scalar=0),
        ]
    )
    with _client_with_session(base_settings, avail_session) as client:
        res = client.get("/api/v1/hydrometeorology/data-availability")
    assert res.status_code == 200
    assert res.json() == {
        "rainfall": {"localities_with_data": 0, "total_observations": 0},
        "hydrological": {"total_stations": 4, "stations_with_observations": 0},
        "flood_events": {"total_events": 0, "events_with_evidence": 0},
        "satellite": {"scenes_available": 0, "scenes_with_flood_extents": 0},
    }


def test_hydrometeorology_endpoints_serialize_records_and_validate_inputs(
    base_settings: Settings,
) -> None:
    obs_id = uuid.uuid4()
    ts = datetime(2024, 7, 15, tzinfo=UTC)
    rainfall_row = SimpleNamespace(
        WeatherObservation=WeatherObservation(
            id=obs_id,
            data_source_id=uuid.uuid4(),
            observation_date=ts,
            locality_id=12,
            raw_value_mm=42.5,
            value_mm=42.5,
            source_dataset="IMD_0.25_daily",
            grid_coverage_fraction=1.0,
            validation_status="validated",
        ),
        locality_name="Ballarpur",
    )
    rainfall_session = _SequenceSession(
        execute_results=[
            _FakeExecuteResult(scalar=1),
            _FakeExecuteResult(rows=[rainfall_row]),
        ]
    )
    with _client_with_session(base_settings, rainfall_session) as client:
        ok_res = client.get("/api/v1/hydrometeorology/rainfall?locality_id=12&limit=50")
        assert ok_res.status_code == 200
        payload = ok_res.json()
        assert payload["pagination"] == {"total": 1, "limit": 50, "offset": 0}
        assert payload["items"] == [
            {
                "id": str(obs_id),
                "observation_date": "2024-07-15T00:00:00Z",
                "locality_id": 12,
                "locality_name": "Ballarpur",
                "value_mm": 42.5,
                "source_dataset": "IMD_0.25_daily",
                "grid_coverage_fraction": 1.0,
                "validation_status": "validated",
            }
        ]

        bad_range = client.get(
            "/api/v1/hydrometeorology/rainfall"
            "?start_date=2024-07-20T00:00:00Z&end_date=2024-07-10T00:00:00Z"
        )
        assert bad_range.status_code == 422
        assert bad_range.json()["error"]["code"] == "http_422"

        bad_limit = client.get("/api/v1/hydrometeorology/rainfall?limit=501")
        assert bad_limit.status_code == 422
        assert bad_limit.json()["error"]["code"] == "validation_error"

        no_ingest = client.post("/api/v1/hydrometeorology/ingest/rainfall")
        assert no_ingest.status_code == 404

    hydro_id = uuid.uuid4()
    hydro_row = SimpleNamespace(
        HydrologicalObservation=HydrologicalObservation(
            id=hydro_id,
            data_source_id=uuid.uuid4(),
            monitoring_station_id=3,
            observation_time=ts,
            measurement_type="water_level",
            raw_value=175.4,
            value=175.4,
            unit="m",
            normalized_unit="m",
            verification_status="verified",
        ),
        station_code="INDOFLOODS-gauge-609",
    )
    hydro_session = _SequenceSession(
        execute_results=[
            _FakeExecuteResult(scalar=1),
            _FakeExecuteResult(rows=[hydro_row]),
        ]
    )
    with _client_with_session(base_settings, hydro_session) as client:
        h_res = client.get("/api/v1/hydrometeorology/hydrology?station_id=3")
    assert h_res.status_code == 200
    assert h_res.json()["items"][0]["station_code"] == "INDOFLOODS-gauge-609"
    assert h_res.json()["items"][0]["verification_status"] == "verified"

    event_id = uuid.uuid4()
    event_row = SimpleNamespace(
        FloodEvent=FloodEvent(
            id=event_id,
            event_name="2020 Wardha Flood",
            event_type="riverine_flood",
            start_date=ts,
            end_date=ts,
            district_id=1,
            source_references={"source": "IFI"},
            evidence_confidence="high",
            verification_status="verified",
        ),
        district_name="Chandrapur",
    )
    event_session = _SequenceSession(
        execute_results=[
            _FakeExecuteResult(scalar=1),
            _FakeExecuteResult(rows=[event_row]),
        ]
    )
    with _client_with_session(base_settings, event_session) as client:
        e_res = client.get("/api/v1/hydrometeorology/flood-events?district_id=1")
    assert e_res.status_code == 200
    assert e_res.json()["items"][0]["district_name"] == "Chandrapur"

    scene_id = uuid.uuid4()
    scene_obj = SatelliteScene(
        id=scene_id,
        data_source_id=uuid.uuid4(),
        scene_id="S1A_IW_GRDH_20240715",
        acquisition_date=ts,
        orbit="DESCENDING",
        product_type="GRD",
        processing_status="cataloged",
        flood_extent_available=False,
    )
    scene_session = _SequenceSession(
        execute_results=[_FakeExecuteResult(scalar=1)],
        scalars_results=[_FakeScalarsResult([scene_obj])],
    )
    with _client_with_session(base_settings, scene_session) as client:
        s_res = client.get("/api/v1/hydrometeorology/satellite-scenes")
    assert s_res.status_code == 200
    assert s_res.json()["items"][0]["scene_id"] == "S1A_IW_GRDH_20240715"


def test_request_id_is_logged_before_context_reset(base_settings: Settings) -> None:
    app = create_app(base_settings)
    captured: list[dict[str, Any]] = []

    class _CaptureHandler(logging.Handler):
        def __init__(self) -> None:
            super().__init__()
            self.setFormatter(JsonFormatter())

        def emit(self, record: logging.LogRecord) -> None:
            captured.append(json.loads(self.format(record)))

    main_logger = logging.getLogger("app.main")
    handler = _CaptureHandler()
    main_logger.addHandler(handler)
    main_logger.setLevel(logging.INFO)
    try:
        with TestClient(app) as test_client:
            res = test_client.get(
                "/api/v1/health",
                headers={"X-Request-ID": "req-trace-check-001"},
            )
        assert res.status_code == 200
        assert res.headers["X-Request-ID"] == "req-trace-check-001"
    finally:
        main_logger.removeHandler(handler)

    http_logs = [entry for entry in captured if entry.get("message") == "HTTP request completed"]
    assert len(http_logs) == 1
    assert http_logs[0].get("request_id") == "req-trace-check-001"
    assert http_logs[0].get("path") == "/api/v1/health"
    assert http_logs[0].get("status_code") == 200
