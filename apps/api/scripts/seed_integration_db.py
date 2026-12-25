"""Seed deterministic synthetic GIS integration fixtures into the configured test DB."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

API_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(API_DIR))

from tests.integration_fixtures import seed_synthetic_gis_fixtures  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.db.session import DatabaseManager  # noqa: E402


def main() -> int:
    settings = Settings(environment="test")
    if settings.database_url is None:
        print("DATABASE_URL must be set to seed the integration test database.", file=sys.stderr)
        return 1

    manager = DatabaseManager(settings)
    if manager.session_factory is None:
        print("Database session_factory failed to initialize.", file=sys.stderr)
        return 1
    try:
        with manager.session_factory() as session:
            spec = seed_synthetic_gis_fixtures(session)
            print(json.dumps(asdict(spec), indent=2))
        return 0
    finally:
        manager.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
