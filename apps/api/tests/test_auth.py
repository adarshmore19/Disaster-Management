"""Tests for operator and administrator API key authentication boundaries."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.core.auth import ActorContext, require_admin, require_operator
from app.core.config import Settings


def _build_auth_app(settings: Settings) -> FastAPI:
    app = FastAPI()
    app.state.settings = settings

    @app.post("/op")
    def op_route(actor: Annotated[ActorContext, Depends(require_operator)]) -> dict[str, object]:
        return {"actor_id": actor.actor_id, "role": actor.role, "auth": actor.authenticated}

    @app.post("/admin")
    def admin_route(actor: Annotated[ActorContext, Depends(require_admin)]) -> dict[str, object]:
        return {"actor_id": actor.actor_id, "role": actor.role, "auth": actor.authenticated}

    return app


def test_dev_without_keys_allows_local_fallback() -> None:
    app = _build_auth_app(Settings(_env_file=None, environment="test", auth_required=False))
    client = TestClient(app)
    res = client.post("/op")
    assert res.status_code == 200
    assert res.json()["role"] == "anonymous_dev"


def test_configured_keys_enforce_operator_and_admin_roles() -> None:
    settings = Settings(
        _env_file=None,
        environment="test",
        auth_required=True,
        operator_api_key="op-secret-key",
        admin_api_key="admin-secret-key",
    )
    client = TestClient(_build_auth_app(settings))

    assert client.post("/op").status_code == 401
    assert client.post("/op", headers={"X-API-Key": "wrong"}).status_code == 401

    op_res = client.post("/op", headers={"X-API-Key": "op-secret-key"})
    assert op_res.status_code == 200
    assert op_res.json()["role"] == "operator"

    assert client.post("/admin", headers={"X-API-Key": "op-secret-key"}).status_code == 403
    admin_res = client.post("/admin", headers={"Authorization": "Bearer admin-secret-key"})
    assert admin_res.status_code == 200
    assert admin_res.json()["role"] == "admin"


def test_production_requires_credentials_even_if_flag_false() -> None:
    app = _build_auth_app(Settings(_env_file=None, environment="production", auth_required=False))
    client = TestClient(app)
    assert client.post("/op").status_code == 401
