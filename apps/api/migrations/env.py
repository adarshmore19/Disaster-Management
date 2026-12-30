"""Alembic migration environment reading database URL from Settings."""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import get_settings
from app.models import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata

POSTGIS_SYSTEM_TABLES = {"spatial_ref_sys", "topology", "layer"}
_IGNORED_EXTENSION_TABLES: set[str] = set(POSTGIS_SYSTEM_TABLES)


def _include_object(
    _obj: object,
    name: str | None,
    type_: str,
    _reflected: bool,
    _compare_to: object,
) -> bool:
    if type_ == "table" and name in _IGNORED_EXTENSION_TABLES:
        return False
    return True


def _get_database_url() -> str:
    settings = get_settings()
    if settings.database_url is None:
        raise RuntimeError("DATABASE_URL must be configured before running Alembic migrations")
    return settings.database_url.get_secret_value()


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    context.configure(
        url=_get_database_url(),
        target_metadata=target_metadata,
        include_object=_include_object,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = _get_database_url()

    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    from sqlalchemy import inspect as sa_inspect

    with connectable.connect() as connection:
        inspector = sa_inspect(connection)
        for ext_schema in ("tiger", "tiger_data", "topology"):
            if ext_schema in inspector.get_schema_names():
                _IGNORED_EXTENSION_TABLES.update(inspector.get_table_names(schema=ext_schema))

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_object=_include_object,
        )
        with context.begin_transaction():
            context.run_migrations()
        connection.commit()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

