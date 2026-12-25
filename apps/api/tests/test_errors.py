"""Tests for consistent error responses and traceback suppression."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.config import Settings
from app.main import create_app


def test_not_found_uses_standard_error_envelope(client: TestClient) -> None:
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "http_404"
    assert body["error"]["message"] == "Not Found"
    assert body["error"]["request_id"]


def test_validation_and_unhandled_exceptions_return_safe_envelopes(
    base_settings: Settings,
) -> None:
    app = create_app(base_settings)
    probe_router = APIRouter()

    class _Payload(BaseModel):
        count: int

    @probe_router.post("/_test/validate")
    def _validate(payload: _Payload) -> dict[str, int]:
        return {"count": payload.count}

    @probe_router.get("/_test/crash")
    def _crash() -> None:
        raise RuntimeError("sensitive internal detail that must not leak")

    app.include_router(probe_router)

    with TestClient(app, raise_server_exceptions=False) as test_client:
        bad_req = test_client.post("/_test/validate", json={"count": "not-an-int"})
        assert bad_req.status_code == 422
        val_body = bad_req.json()
        assert val_body["error"]["code"] == "validation_error"
        assert isinstance(val_body["error"]["details"], list)

        crash_req = test_client.get("/_test/crash")
        assert crash_req.status_code == 500
        crash_body = crash_req.json()
        assert crash_body["error"]["code"] == "internal_server_error"
        assert "sensitive internal detail" not in crash_req.text
        assert "Traceback" not in crash_req.text

