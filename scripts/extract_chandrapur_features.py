"""Run Phase 1.2 river attribution, upstream catchment import, station updates, and features."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely import wkb as shapely_wkb
from sqlalchemy import func, select

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "apps" / "api"))

from app.core.config import get_settings  # noqa: E402
from app.core.logging import configure_logging  # noqa: E402
from app.db.session import DatabaseManager  # noqa: E402
from app.models.geography import District  # noqa: E402
from app.modules.geography.feature_extraction import run_locality_feature_extraction  # noqa: E402
from app.modules.geography.ingest import (  # noqa: E402
    ingest_monitoring_stations,
    ingest_upstream_hydrorivers,
)
from app.modules.geography.lgd_service import (  # noqa: E402
    build_reconciliation_summary,
    run_lgd_reconciliation,
)
from app.modules.geography.river_attribution import run_river_attribution_in_db  # noqa: E402


def main() -> int:
    settings = get_settings()
    configure_logging(settings.log_level)
    if settings.database_url is None:
        print("DATABASE_URL must be configured.", file=sys.stderr)
        return 1

    data_dir = ROOT_DIR / "data"
    db_manager = DatabaseManager(settings)
    assert db_manager.session_factory is not None
    try:
        with db_manager.session_factory() as session:
            wkb_bytes = session.scalar(
                select(func.ST_AsBinary(District.geom)).limit(1)
            )
            if wkb_bytes is None:
                print("District boundary not loaded yet; run ingest_chandrapur_gis.py first.")
                return 1
            district_geom_32644 = shapely_wkb.loads(bytes(wkb_bytes))

            stations_added, stations_checksum = ingest_monitoring_stations(
                session, data_dir, district_geom_32644
            )
            session.commit()

            upstream_inserted, upstream_reachable = ingest_upstream_hydrorivers(session, data_dir)
            session.commit()

            river_counts = run_river_attribution_in_db(session)
            lgd_path = data_dir / "raw" / "lgd_chandrapur_villages.csv"
            lgd_bytes = lgd_path.read_bytes() if lgd_path.exists() else None
            run_lgd_reconciliation(
                session,
                csv_content=lgd_bytes,
                file_name=lgd_path.name if lgd_bytes is not None else None,
                created_by="system_phase1_2_init",
            )
            reconciliation_summary = build_reconciliation_summary(session)
            feature_summary = run_locality_feature_extraction(session, data_dir)

            result = {
                "stations_added": stations_added,
                "stations_metadata_checksum": stations_checksum,
                "upstream_hydrorivers_inserted": upstream_inserted,
                "upstream_hydrorivers_reachable": upstream_reachable,
                "river_attribution": river_counts,
                "reconciliation": reconciliation_summary,
                "features": feature_summary,
            }
            print(json.dumps(result, indent=2))
        return 0
    finally:
        db_manager.dispose()


if __name__ == "__main__":
    raise SystemExit(main())

