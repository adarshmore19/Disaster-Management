"""Database engine lifecycle, session dependency, and PostGIS readiness verification."""

from __future__ import annotations

import logging
from collections.abc import Generator

from fastapi import Request
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.schemas.system import DependencyCheck

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages SQLAlchemy engine and session factory for the app lifecycle."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.engine: Engine | None = None
        self.session_factory: sessionmaker[Session] | None = None

        if settings.database_url is not None:
            self.engine = create_engine(
                settings.database_url.get_secret_value(),
                pool_size=settings.db_pool_size,
                max_overflow=settings.db_max_overflow,
                pool_pre_ping=True,
                connect_args={"connect_timeout": settings.db_connect_timeout_seconds},
            )
            self.session_factory = sessionmaker(
                bind=self.engine,
                autoflush=False,
                autocommit=False,
                expire_on_commit=False,
            )

    def dispose(self) -> None:
        """Close pooled database connections on shutdown."""
        if self.engine is not None:
            self.engine.dispose()

    def check_readiness(self) -> DependencyCheck:
        """Verify live PostgreSQL connectivity and PostGIS availability."""
        if self.engine is None:
            return DependencyCheck(
                status="unavailable",
                detail="DATABASE_URL is not configured",
            )

        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
                try:
                    postgis_version: object = conn.execute(
                        text("SELECT PostGIS_Version()")
                    ).scalar_one()
                except SQLAlchemyError:
                    logger.warning(
                        "PostgreSQL connected but PostGIS check failed",
                        extra={"dependency": "postgres_postgis"},
                    )
                    return DependencyCheck(
                        status="degraded",
                        detail="PostgreSQL reachable, PostGIS extension unavailable",
                    )

            return DependencyCheck(
                status="ok",
                postgis_version=str(postgis_version),
                detail="PostgreSQL and PostGIS are ready",
            )
        except SQLAlchemyError as exc:
            logger.warning(
                "Database readiness check failed: %s",
                type(exc).__name__,
                extra={"dependency": "postgres_postgis"},
            )
            return DependencyCheck(
                status="unavailable",
                detail="PostgreSQL connection failed",
            )


def get_db(request: Request) -> Generator[Session, None, None]:
    """Yield a request-scoped SQLAlchemy session when DB is configured."""
    db_manager: DatabaseManager = request.app.state.db_manager
    if db_manager.session_factory is None:
        raise RuntimeError("Database is not configured")
    session = db_manager.session_factory()
    try:
        yield session
    finally:
        session.close()
