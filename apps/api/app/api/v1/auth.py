"""Authentication, HTTP-only session cookie, CSRF, and RBAC user endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.auth import (
    CSRF_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    ActorContext,
    get_actor_context,
    require_permission,
)
from app.core.config import Settings
from app.db.session import get_db
from app.modules.operations.auth_service import (
    SESSION_TTL_HOURS,
    admin_reset_password,
    authenticate_and_create_session,
    build_session_response,
    change_own_password,
    create_user_account,
    list_responder_roster,
    list_users,
    revoke_session_by_cookie,
    update_user_account,
)
from app.schemas.operations import (
    AdminPasswordResetRequest,
    LoginRequest,
    PasswordChangeRequest,
    ResponderRosterItem,
    SessionActorResponse,
    UserAccountItem,
    UserCreateRequest,
    UserStatusUpdateRequest,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _is_prod_cookie(request: Request) -> bool:
    settings: Settings | None = getattr(request.app.state, "settings", None)
    return bool(settings and settings.environment == "production")


@router.post("/login", response_model=SessionActorResponse)
def login_endpoint(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> SessionActorResponse:
    """Authenticate user credentials, set HTTP-only session & CSRF cookies, and log audit."""
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("User-Agent")
    user, raw_session, raw_csrf, _expires = authenticate_and_create_session(
        db,
        username_or_email=payload.username,
        password=payload.password,
        client_ip=client_ip,
        user_agent=user_agent,
        prior_cookie=request.cookies.get(SESSION_COOKIE_NAME),
    )
    secure_cookie = _is_prod_cookie(request)
    max_age = SESSION_TTL_HOURS * 3600

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=raw_session,
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        max_age=max_age,
        path="/",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=raw_csrf,
        httponly=False,
        secure=secure_cookie,
        samesite="lax",
        max_age=max_age,
        path="/",
    )

    actor = ActorContext(
        actor_id=f"user:{user.username}",
        role=user.role,  # type: ignore[arg-type]
        authenticated=True,
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
        auth_method="cookie_session",
    )
    return build_session_response(actor, csrf_token=raw_csrf)


@router.post("/logout", response_model=dict[str, str])
def logout_endpoint(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_actor_context)],
) -> dict[str, str]:
    """Revoke current session in DB and expire auth cookies."""
    revoke_session_by_cookie(db, request.cookies.get(SESSION_COOKIE_NAME), actor)
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    response.delete_cookie(CSRF_COOKIE_NAME, path="/")
    return {"status": "logged_out"}


@router.get("/me", response_model=SessionActorResponse)
def get_current_user_endpoint(
    actor: Annotated[ActorContext, Depends(get_actor_context)],
) -> SessionActorResponse:
    """Return authenticated operator profile (401 if caller has no active credentials)."""
    if not actor.authenticated:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated.",
        )
    return build_session_response(actor)


@router.get("/session", response_model=SessionActorResponse)
def get_session_status_endpoint(
    request: Request,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
) -> SessionActorResponse:
    """Inspect current caller session/dev status and effective RBAC permissions."""
    csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME)
    return build_session_response(actor, csrf_token=csrf_cookie)


@router.get("/users", response_model=list[UserAccountItem])
def list_users_endpoint(
    db: Annotated[Session, Depends(get_db)],
    _actor: Annotated[ActorContext, Depends(require_permission("assignments:create"))],
) -> list[UserAccountItem]:
    """List operational user accounts for assignment dispatch (officers/admins only)."""
    return list_users(db)


@router.get("/responders", response_model=list[ResponderRosterItem])
def list_responders_endpoint(
    db: Annotated[Session, Depends(get_db)],
    _actor: Annotated[ActorContext, Depends(require_permission("assignments:create"))],
) -> list[ResponderRosterItem]:
    """List active staff roster without exposing email addresses."""
    return list_responder_roster(db)


@router.post("/change-password", response_model=dict[str, str])
def change_password_endpoint(
    payload: PasswordChangeRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(get_actor_context)],
) -> dict[str, str]:
    """Rotate authenticated user's own password and invalidate other sessions."""
    if not actor.authenticated:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to rotate password.",
        )
    return change_own_password(
        db,
        actor=actor,
        current_password=payload.current_password,
        new_password=payload.new_password,
        current_cookie=request.cookies.get(SESSION_COOKIE_NAME),
    )


@router.post("/users", response_model=UserAccountItem, status_code=status.HTTP_201_CREATED)
def create_user_endpoint(
    payload: UserCreateRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("auth:manage_users"))],
) -> UserAccountItem:
    """Create a new RBAC user account with scrypt password hashing (Admin only)."""
    return create_user_account(db, payload, actor=actor)


@router.patch("/users/{user_id}", response_model=UserAccountItem)
def update_user_endpoint(
    user_id: uuid.UUID,
    payload: UserStatusUpdateRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("auth:manage_users"))],
) -> UserAccountItem:
    """Activate/deactivate user account or update RBAC role (Admin only)."""
    return update_user_account(db, user_id, payload, actor=actor)


@router.post("/users/{user_id}/reset-password", response_model=dict[str, str])
def admin_reset_password_endpoint(
    user_id: uuid.UUID,
    payload: AdminPasswordResetRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_permission("auth:manage_users"))],
) -> dict[str, str]:
    """Admin-initiated password rotation revoking all active sessions for the user."""
    return admin_reset_password(
        db,
        user_id,
        new_password=payload.new_password,
        reason=payload.reason,
        actor=actor,
    )

