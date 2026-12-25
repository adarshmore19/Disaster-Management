"""CLI entrypoint to acquire and import Chandrapur GIS foundation data into PostGIS."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "apps" / "api"))

from app.core.config import get_settings  # noqa: E402
from app.core.logging import configure_logging  # noqa: E402
from app.db.session import DatabaseManager  # noqa: E402
from app.modules.geography.ingest import run_chandrapur_ingestion  # noqa: E402


def main() -> int:
    settings = get_settings()
    configure_logging(settings.log_level)
    if settings.database_url is None:
        print("DATABASE_URL must be configured before running ingestion", file=sys.stderr)
        return 1

    data_dir = ROOT_DIR / "data"

    db_manager = DatabaseManager(settings)
    assert db_manager.session_factory is not None
    try:
        with db_manager.session_factory() as session:
            summary = run_chandrapur_ingestion(session, data_dir)
            print(json.dumps(asdict(summary), indent=2))
        return 0
    finally:
        db_manager.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
