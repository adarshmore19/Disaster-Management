"""Authentication, session management, and RBAC user lifecycle services."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import (
    ALL_USER_ROLES,
    ActorContext,
    generate_session_tokens,
    hash_password,
    hash_token,
    login_rate_limiter,
    permissions_for_role,
    verify_password,
)
from app.models.operations import UserAccount, UserSession
from app.modules.operations.common import record_audit_event
from app.schemas.operations import (
    ResponderRosterItem,
    SessionActorResponse,
    UserAccountItem,
    UserCreateRequest,
    UserStatusUpdateRequest,
)

SESSION_TTL_HOURS = 72


def serialize_user(user: UserAccount) -> UserAccountItem:
    return UserAccountItem(
        id=str(user.id),
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        organization=user.organization,
        is_active=user.is_active,
        created_at=user.created_at,
    )


def authenticate_and_create_session(
    db: Session,
    *,
    username_or_email: str,
    password: str,
    client_ip: str | None,
    user_agent: str | None,
    prior_cookie: str | None = None,
) -> tuple[UserAccount, str, str, datetime]:
    """Verify credentials with rate-limiting and create an HTTP-only session + CSRF token."""
    ip_val = client_ip or "unknown"
    ident_norm = username_or_email.strip().lower()
    key = f"{ip_val}:{ident_norm}"
    try:
        login_rate_limiter.check_allowed(key, client_ip=ip_val)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_429_TOO_MANY_REQUESTS:
            record_audit_event(
                db,
                actor=None,
                actor_id_override=f"login:{ident_norm}",
                actor_role_override="unauthenticated",
                action="auth.rate_limited",
                entity_type="user_account",
                entity_id=ident_norm,
                reason="rate_limit_exceeded",
                metadata={"client_ip": ip_val},
            )
            db.commit()
        raise

    ident = username_or_email.strip()
    user = db.scalar(
        select(UserAccount).where(
            (UserAccount.username == ident) | (UserAccount.email == ident.lower())
        )
    )
    if user is None or not verify_password(password, user.password_hash):
        login_rate_limiter.record_failure(key, client_ip=ip_val)
        record_audit_event(
            db,
            actor=None,
            actor_id_override=f"login:{ident}",
            actor_role_override="unauthenticated",
            action="auth.login_failed",
            entity_type="user_account",
            entity_id=str(user.id) if user else ident,
            reason="invalid_credentials",
            metadata={"client_ip": ip_val},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    if not user.is_active:
        record_audit_event(
            db,
            actor=None,
            actor_id_override=f"user:{user.username}",
            actor_role_override=user.role,
            action="auth.login_failed",
            entity_type="user_account",
            entity_id=str(user.id),
            reason="inactive_account",
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    login_rate_limiter.reset(key, client_ip=ip_val)
    now = datetime.now(UTC)
    if prior_cookie:
        prior_sess = db.scalar(
            select(UserSession).where(UserSession.token_hash == hash_token(prior_cookie))
        )
        if prior_sess is not None and prior_sess.revoked_at is None:
            prior_sess.revoked_at = now

    raw_session, token_hash, raw_csrf, csrf_hash = generate_session_tokens()
    expires_at = now + timedelta(hours=SESSION_TTL_HOURS)
    sess = UserSession(
        id=uuid.uuid4(),
        user_id=user.id,
        token_hash=token_hash,
        csrf_token_hash=csrf_hash,
        expires_at=expires_at,
        created_ip=client_ip,
        user_agent=(user_agent or "")[:255] or None,
        created_at=now,
    )
    db.add(sess)
    record_audit_event(
        db,
        actor=None,
        actor_id_override=f"user:{user.username}",
        actor_role_override=user.role,
        action="auth.login",
        entity_type="user_session",
        entity_id=str(sess.id),
        new_state={"role": user.role, "expires_at": expires_at.isoformat()},
    )
    db.commit()
    return user, raw_session, raw_csrf, expires_at


def revoke_session_by_cookie(db: Session, raw_cookie: str | None, actor: ActorContext) -> None:
    """Revoke server-side session token if present and record logout audit event."""
    from app.core.auth import hash_token

    if raw_cookie:
        digest = hash_token(raw_cookie)
        sess = db.scalar(select(UserSession).where(UserSession.token_hash == digest))
        if sess is not None and sess.revoked_at is None:
            sess.revoked_at = datetime.now(UTC)
            record_audit_event(
                db,
                actor=actor,
                action="auth.logout",
                entity_type="user_session",
                entity_id=str(sess.id),
            )
            db.commit()


def create_user_account(
    db: Session,
    payload: UserCreateRequest,
    *,
    actor: ActorContext,
) -> UserAccountItem:
    if payload.role not in ALL_USER_ROLES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Unsupported role '{payload.role}'.",
        )
    existing = db.scalar(
        select(UserAccount).where(
            (UserAccount.username == payload.username) | (UserAccount.email == payload.email)
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already exists.",
        )

    now = datetime.now(UTC)
    user = UserAccount(
        id=uuid.uuid4(),
        username=payload.username.strip(),
        email=payload.email.strip().lower(),
        full_name=payload.full_name.strip(),
        role=payload.role,
        organization=payload.organization,
        password_hash=hash_password(payload.password),
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    db.add(user)
    record_audit_event(
        db,
        actor=actor,
        action="auth.user_created",
        entity_type="user_account",
        entity_id=str(user.id),
        new_state={"username": user.username, "role": user.role, "is_active": True},
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)


def update_user_account(
    db: Session,
    user_id: uuid.UUID,
    payload: UserStatusUpdateRequest,
    *,
    actor: ActorContext,
) -> UserAccountItem:
    user = db.get(UserAccount, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    prev = {"is_active": user.is_active, "role": user.role}
    if payload.is_active is not None:
        user.is_active = payload.is_active
        if not payload.is_active:
            now = datetime.now(UTC)
            active_sessions = db.scalars(
                select(UserSession).where(
                    UserSession.user_id == user.id, UserSession.revoked_at.is_(None)
                )
            ).all()
            for s in active_sessions:
                s.revoked_at = now
    if payload.role is not None:
        user.role = payload.role
    user.updated_at = datetime.now(UTC)

    record_audit_event(
        db,
        actor=actor,
        action="auth.user_updated",
        entity_type="user_account",
        entity_id=str(user.id),
        previous_state=prev,
        new_state={"is_active": user.is_active, "role": user.role},
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)


def list_users(db: Session, *, limit: int = 100) -> list[UserAccountItem]:
    users = db.scalars(
        select(UserAccount).order_by(UserAccount.full_name.asc()).limit(limit)
    ).all()
    return [serialize_user(u) for u in users]


def list_responder_roster(db: Session, *, limit: int = 100) -> list[ResponderRosterItem]:
    """Minimal operational dispatch roster excluding user email addresses."""
    users = db.scalars(
        select(UserAccount)
        .where(UserAccount.is_active.is_(True))
        .order_by(UserAccount.full_name.asc())
        .limit(limit)
    ).all()
    return [
        ResponderRosterItem(
            id=str(u.id),
            username=u.username,
            full_name=u.full_name,
            role=u.role,
            organization=u.organization,
            is_active=u.is_active,
        )
        for u in users
    ]


def change_own_password(
    db: Session,
    *,
    actor: ActorContext,
    current_password: str,
    new_password: str,
    current_cookie: str | None = None,
) -> dict[str, str]:
    """Rotate authenticated user's password and revoke other active sessions."""
    if actor.user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Password rotation requires a database-backed user session.",
        )
    user = db.get(UserAccount, actor.user_id)
    if user is None or not verify_password(current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password verification failed.",
        )
    if current_password == new_password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="New password must differ from current password.",
        )

    now = datetime.now(UTC)
    user.password_hash = hash_password(new_password)
    user.updated_at = now
    current_hash = hash_token(current_cookie) if current_cookie else None
    sessions = db.scalars(
        select(UserSession).where(
            UserSession.user_id == user.id,
            UserSession.revoked_at.is_(None),
        )
    ).all()
    revoked_count = 0
    for s in sessions:
        if current_hash is None or s.token_hash != current_hash:
            s.revoked_at = now
            revoked_count += 1

    record_audit_event(
        db,
        actor=actor,
        action="auth.password_changed",
        entity_type="user_account",
        entity_id=str(user.id),
        new_state={"other_sessions_revoked": revoked_count},
    )
    db.commit()
    return {"status": "password_updated", "revoked_other_sessions": str(revoked_count)}


def admin_reset_password(
    db: Session,
    target_user_id: uuid.UUID,
    *,
    new_password: str,
    reason: str | None,
    actor: ActorContext,
) -> dict[str, str]:
    """Admin rotation of target account password + revocation of all sessions."""
    user = db.get(UserAccount, target_user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    now = datetime.now(UTC)
    user.password_hash = hash_password(new_password)
    user.updated_at = now
    sessions = db.scalars(
        select(UserSession).where(
            UserSession.user_id == user.id, UserSession.revoked_at.is_(None)
        )
    ).all()
    for s in sessions:
        s.revoked_at = now

    record_audit_event(
        db,
        actor=actor,
        action="auth.password_reset",
        entity_type="user_account",
        entity_id=str(user.id),
        reason=reason,
        new_state={"sessions_revoked": len(sessions)},
    )
    db.commit()
    return {"status": "password_reset", "sessions_revoked": str(len(sessions))}


def build_session_response(
    actor: ActorContext, *, csrf_token: str | None = None
) -> SessionActorResponse:
    return SessionActorResponse(
        authenticated=actor.authenticated,
        actor_id=actor.actor_id,
        role=actor.role,
        username=actor.username,
        full_name=actor.full_name,
        auth_method=actor.auth_method,
        permissions=permissions_for_role(actor.role),
        csrf_token=csrf_token,
    )

