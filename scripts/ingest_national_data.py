"""Idempotent national geography, multi-hazard catalogs & real historical disaster loader."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/api"))

from app.core.config import get_settings  # noqa: E402
from app.db.session import DatabaseManager  # noqa: E402
from app.modules.national.ingestion import (  # noqa: E402
    ingest_historical_disaster_images,
    ingest_national_geography,
    ingest_real_national_disasters,
    sync_reference_catalogs,
)


def main() -> None:
    settings = get_settings()
    db_mgr = DatabaseManager(settings)
    data_root = ROOT / "data" / "raw"
    if db_mgr.session_factory is None:
        raise RuntimeError("DATABASE_URL is not configured")

    with db_mgr.session_factory() as db:
        cat_counts = sync_reference_catalogs(db)
        geo_counts = ingest_national_geography(db, data_root)
        dis_counts = ingest_real_national_disasters(db, data_root)
        img_counts = ingest_historical_disaster_images(db, data_root)
        db.commit()

    print(
        json.dumps(
            {
                "catalogs": cat_counts,
                "geography": geo_counts,
                "disasters": dis_counts,
                "disaster_images": img_counts,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

