"""Phase 0 runtime smoke check for backend (Uvicorn) and frontend (Next.js)."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent
API_DIR = ROOT_DIR / "apps" / "api"
WEB_DIR = ROOT_DIR / "apps" / "web"

API_PORT = 18000
WEB_PORT = 13000


def wait_for_http(url: str, timeout_s: float = 20.0) -> httpx.Response:
    deadline = time.monotonic() + timeout_s
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            return httpx.get(url, timeout=2.0)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {url}: {last_error}")


def main() -> int:
    api_env = os.environ.copy()
    api_env["ENVIRONMENT"] = "development"
    api_env["CORS_ORIGINS"] = '["http://localhost:3000","http://127.0.0.1:13000"]'
    api_env.pop("DATABASE_URL", None)

    web_env = os.environ.copy()
    web_env["PORT"] = str(WEB_PORT)
    web_env["HOSTNAME"] = "127.0.0.1"

    api_proc = subprocess.Popen(
        [
            str(API_DIR / ".venv" / "bin" / "uvicorn"),
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(API_PORT),
        ],
        cwd=str(API_DIR),
        env=api_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    web_proc = subprocess.Popen(
        ["pnpm", "exec", "next", "start", "-H", "127.0.0.1", "-p", str(WEB_PORT)],
        cwd=str(WEB_DIR),
        env=web_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    try:
        health = wait_for_http(f"http://127.0.0.1:{API_PORT}/api/v1/health")
        assert health.status_code == 200, f"Unexpected health status: {health.status_code}"
        health_cors = httpx.get(
            f"http://127.0.0.1:{API_PORT}/api/v1/health",
            headers={"Origin": "http://localhost:3000"},
            timeout=2.0,
        )
        assert health_cors.headers.get("access-control-allow-origin") == "http://localhost:3000"

        ready = httpx.get(f"http://127.0.0.1:{API_PORT}/api/v1/ready", timeout=2.0)
        assert ready.status_code == 503, f"Expected 503 without DB, got {ready.status_code}"
        assert ready.json()["status"] == "unavailable"

        page = wait_for_http(f"http://127.0.0.1:{WEB_PORT}/")
        assert page.status_code == 200, f"Unexpected frontend status: {page.status_code}"
        assert "SentinelAI" in page.text
        assert "Chandrapur Flood Action Console" in page.text
        assert "India Emergency" in page.text

        map_page = httpx.get(f"http://127.0.0.1:{WEB_PORT}/map", timeout=2.0)
        assert map_page.status_code == 200, f"Unexpected /map status: {map_page.status_code}"

        print("SMOKE_CHECK_PASSED")
        print(f"health={health.json()['status']} ready={ready.json()['status']} web={page.status_code}")
        return 0
    finally:
        for proc in (api_proc, web_proc):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()


if __name__ == "__main__":
    sys.exit(main())

