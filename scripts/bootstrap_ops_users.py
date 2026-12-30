"""Bootstrap local development / staging operational RBAC accounts for Chandrapur console."""

from __future__ import annotations

import os
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "apps" / "api"))

from app.core.auth import hash_password  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.db.session import DatabaseManager  # noqa: E402
from app.models.operations import UserAccount  # noqa: E402

DEFAULT_DEV_ACCOUNTS: tuple[tuple[str, str, str, str, str], ...] = (
    ("admin", "admin@chandrapur.sentinel.local", "District Console Admin", "admin", "Chandrapur NIC"),
    (
        "ddma_officer",
        "ddma@chandrapur.sentinel.local",
        "Chandrapur DDMA Officer",
        "ddma_officer",
        "Chandrapur DDMA",
    ),
    (
        "control_operator",
        "control@chandrapur.sentinel.local",
        "EOC Duty Operator",
        "control_room_operator",
        "Chandrapur EOC",
    ),
    (
        "field_responder",
        "responder@chandrapur.sentinel.local",
        "SDRF Wardha Team Lead",
        "field_responder",
        "SDRF Maharashtra",
    ),
    (
        "ngo_coordinator",
        "ngo@chandrapur.sentinel.local",
        "Red Cross District Liaison",
        "ngo_coordinator",
        "Indian Red Cross Chandrapur",
    ),
    (
        "audit_reviewer",
        "reviewer@chandrapur.sentinel.local",
        "State Relief Commissioner Observer",
        "readonly_reviewer",
        "Maharashtra Relief Dept",
    ),
)


def main() -> int:
    settings = get_settings()
    env_pw = os.environ.get("SENTINEL_BOOTSTRAP_PASSWORD", "").strip()
    if settings.environment in {"production", "staging"}:
        if not env_pw or len(env_pw) < 12 or env_pw == "SentinelOps!2026":
            print(
                "SENTINEL_BOOTSTRAP_PASSWORD (>= 12 non-default chars) is required in staging/production.",
                file=sys.stderr,
            )
            return 1
    if settings.database_url is None:
        print("DATABASE_URL must be configured.", file=sys.stderr)
        return 1

    password = env_pw or "SentinelOps!2026"
    db_manager = DatabaseManager(settings)
    assert db_manager.session_factory is not None
    created = 0
    now = datetime.now(UTC)

    try:
        with db_manager.session_factory() as db:
            for uname, email, full_name, role, org in DEFAULT_DEV_ACCOUNTS:
                existing = db.scalar(select(UserAccount).where(UserAccount.username == uname))
                if existing is not None:
                    continue
                db.add(
                    UserAccount(
                        id=uuid.uuid4(),
                        username=uname,
                        email=email,
                        full_name=full_name,
                        role=role,
                        organization=org,
                        password_hash=hash_password(password),
                        is_active=True,
                        created_at=now,
                        updated_at=now,
                    )
                )
                created += 1
            db.commit()
        print(f"Bootstrapped {created} operational RBAC accounts (skipped existing).")
        return 0
    finally:
        db_manager.dispose()


if __name__ == "__main__":
    raise SystemExit(main())

