"""Authentication, scrypt password hashing, session/CSRF verification, and RBAC matrix."""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
import uuid
from collections import defaultdict, deque
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Lock
from typing import TYPE_CHECKING, Annotated, Literal

from fastapi import Depends, Header, HTTPException, Request, status

from app.core.config import Settings

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

SESSION_COOKIE_NAME = "sentinelai_session"
CSRF_COOKIE_NAME = "sentinelai_csrf"

ActorRole = Literal[
    "public_viewer",
    "anonymous_dev",
    "operator",
    "admin",
    "ddma_officer",
    "control_room_operator",
    "field_responder",
    "ngo_coordinator",
    "readonly_reviewer",
]

ALL_USER_ROLES: tuple[str, ...] = (
    "admin",
    "ddma_officer",
    "control_room_operator",
    "field_responder",
    "ngo_coordinator",
    "readonly_reviewer",
)

ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "admin": frozenset(
        {
            "operations:view",
            "incidents:view",
            "incidents:create",
            "incidents:verify",
            "incidents:manage",
            "incidents:view_pii",
            "shelters:view",
            "shelters:create",
            "shelters:verify",
            "shelters:update_occupancy",
            "resources:view",
            "resources:manage",
            "resources:assign",
            "assignments:view",
            "assignments:create",
            "assignments:update_progress",
            "closures:view",
            "closures:report",
            "closures:verify",
            "audit:read",
            "auth:manage_users",
        }
    ),
    "ddma_officer": frozenset(
        {
            "operations:view",
            "incidents:view",
            "incidents:create",
            "incidents:verify",
            "incidents:manage",
            "incidents:view_pii",
            "shelters:view",
            "shelters:create",
            "shelters:verify",
            "shelters:update_occupancy",
            "resources:view",
            "resources:manage",
            "resources:assign",
            "assignments:view",
            "assignments:create",
            "assignments:update_progress",
            "closures:view",
            "closures:report",
            "closures:verify",
            "audit:read",
        }
    ),
    "control_room_operator": frozenset(
        {
            "operations:view",
            "incidents:view",
            "incidents:create",
            "incidents:verify",
            "incidents:manage",
            "incidents:view_pii",
            "shelters:view",
            "shelters:create",
            "shelters:verify",
            "shelters:update_occupancy",
            "resources:view",
            "resources:manage",
            "resources:assign",
            "assignments:view",
            "assignments:create",
            "assignments:update_progress",
            "closures:view",
            "closures:report",
            "closures:verify",
            "audit:read",
        }
    ),
    "operator": frozenset(
        {
            "operations:view",
            "incidents:view",
            "incidents:create",
            "incidents:verify",
            "incidents:manage",
            "incidents:view_pii",
            "shelters:view",
            "shelters:create",
            "shelters:verify",
            "shelters:update_occupancy",
            "resources:view",
            "resources:manage",
            "resources:assign",
            "assignments:view",
            "assignments:create",
            "assignments:update_progress",
            "closures:view",
            "closures:report",
            "closures:verify",
            "audit:read",
        }
    ),
    "field_responder": frozenset(
        {
            "operations:view",
            "incidents:view",
            "incidents:create",
            "incidents:view_pii",
            "shelters:view",
            "shelters:update_occupancy",
            "resources:view",
            "assignments:view",
            "assignments:update_progress",
            "closures:view",
            "closures:report",
        }
    ),
    "ngo_coordinator": frozenset(
        {
            "operations:view",
            "incidents:view",
            "incidents:create",
            "shelters:view",
            "shelters:update_occupancy",
            "resources:view",
            "assignments:view",
            "closures:view",
            "closures:report",
        }
    ),
    "readonly_reviewer": frozenset(
        {
            "operations:view",
            "incidents:view",
            "shelters:view",
            "resources:view",
            "assignments:view",
            "closures:view",
            "audit:read",
        }
    ),
}
ROLE_PERMISSIONS["public_viewer"] = frozenset(
    {
        "operations:view",
        "incidents:view",
        "shelters:view",
        "resources:view",
        "assignments:view",
        "closures:view",
    }
)
# Local dev fallback when auth_required=False and no keys/cookies are supplied.
ROLE_PERMISSIONS["anonymous_dev"] = ROLE_PERMISSIONS["control_room_operator"]


@dataclass(frozen=True)
class ActorContext:
    """Verified caller identity, role, and authentication provenance."""

    actor_id: str
    role: ActorRole
    authenticated: bool
    user_id: uuid.UUID | None = None
    username: str | None = None
    full_name: str | None = None
    auth_method: str = "none"


def hash_password(password: str) -> str:
    """Hash password with per-user salt using stdlib scrypt (N=16384, r=8, p=1)."""
    salt = secrets.token_bytes(16)
    n, r, p = 16384, 8, 1
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=32)
    return f"scrypt${n}${r}${p}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Constant-time verification of password against scrypt hash string."""
    try:
        scheme, n_s, r_s, p_s, salt_hex, digest_hex = stored_hash.split("$", 5)
        if scheme != "scrypt":
            return False
        derived = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=int(n_s),
            r=int(r_s),
            p=int(p_s),
            dklen=32,
        )
        return hmac.compare_digest(derived, bytes.fromhex(digest_hex))
    except (ValueError, TypeError):
        return False


def hash_token(raw_token: str) -> str:
    """Hash session or CSRF token with SHA-256 before DB persistence."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_session_tokens() -> tuple[str, str, str, str]:
    """Return (raw_session, session_hash, raw_csrf, csrf_hash)."""
    raw_session = secrets.token_urlsafe(32)
    raw_csrf = secrets.token_urlsafe(24)
    return raw_session, hash_token(raw_session), raw_csrf, hash_token(raw_csrf)


class LoginRateLimiter:
    """Thread-safe per-(IP, user) and per-IP sliding window failed login limiter.

    shortcut: in-memory single-process limiter; upgrade to Redis if deploying multiple workers.
    """

    def __init__(
        self, max_attempts: int = 8, max_ip_attempts: int = 24, window_seconds: int = 60
    ) -> None:
        self.max_attempts = max_attempts
        self.max_ip_attempts = max_ip_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._ip_attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _prune_deque(self, store: dict[str, deque[float]], key: str, now_ts: float) -> deque[float]:
        q = store[key]
        cutoff = now_ts - self.window_seconds
        while q and q[0] < cutoff:
            q.popleft()
        return q

    def check_allowed(self, key: str, client_ip: str = "unknown") -> None:
        now_ts = datetime.now(UTC).timestamp()
        with self._lock:
            q_user = self._prune_deque(self._attempts, key, now_ts)
            q_ip = self._prune_deque(self._ip_attempts, client_ip, now_ts)
            if len(q_user) >= self.max_attempts or len(q_ip) >= self.max_ip_attempts:
                logger.warning(
                    "Authentication rate limit exceeded",
                    extra={"path": "/api/v1/auth/login", "status_code": 429},
                )
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many failed login attempts. Try again shortly.",
                )

    def record_failure(self, key: str, client_ip: str = "unknown") -> None:
        now_ts = datetime.now(UTC).timestamp()
        with self._lock:
            self._prune_deque(self._attempts, key, now_ts).append(now_ts)
            self._prune_deque(self._ip_attempts, client_ip, now_ts).append(now_ts)

    def reset(self, key: str, client_ip: str | None = None) -> None:
        with self._lock:
            self._attempts.pop(key, None)
            if client_ip:
                self._ip_attempts.pop(client_ip, None)


login_rate_limiter = LoginRateLimiter()
public_report_rate_limiter = LoginRateLimiter(
    max_attempts=6, max_ip_attempts=12, window_seconds=300
)


def actor_has_permission(role: str, permission: str) -> bool:
    """Return True if the given role holds the requested permission."""
    return permission in ROLE_PERMISSIONS.get(role, frozenset())


def permissions_for_role(role: str) -> list[str]:
    """Sorted list of permissions granted to a role."""
    return sorted(ROLE_PERMISSIONS.get(role, frozenset()))


def _resolve_settings(request: Request) -> Settings:
    settings: Settings | None = getattr(request.app.state, "settings", None)
    if settings is None:
        from app.core.config import get_settings

        return get_settings()
    return settings


def _extract_token(
    authorization: str | None,
    x_api_key: str | None,
) -> str | None:
    if x_api_key and x_api_key.strip():
        return x_api_key.strip()
    if authorization:
        scheme, _, token = authorization.strip().partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            return token.strip()
    return None


def _authenticate_session_cookie(request: Request, raw_cookie: str) -> ActorContext:
    """Validate opaque cookie token against user_sessions and verify CSRF on mutations."""
    from sqlalchemy import select

    from app.models.operations import UserAccount, UserSession

    db_manager = getattr(request.app.state, "db_manager", None)
    if db_manager is None or db_manager.session_factory is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication session store unavailable",
        )

    token_digest = hash_token(raw_cookie)
    session: Session
    with db_manager.session_factory() as session:
        row = session.execute(
            select(UserSession, UserAccount)
            .join(UserAccount, UserAccount.id == UserSession.user_id)
            .where(UserSession.token_hash == token_digest)
        ).first()
        if row is None:
            logger.warning("Session authentication failed: unknown token")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired session",
            )
        user_session: UserSession = row.UserSession
        user: UserAccount = row.UserAccount
        now = datetime.now(UTC)
        if user_session.revoked_at is not None or user_session.expires_at <= now:
            logger.warning("Session authentication failed: expired or revoked session")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session has expired or been revoked",
            )
        if not user.is_active:
            logger.warning("Authorization denied: inactive account")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive",
            )

        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            csrf_header = (request.headers.get("X-CSRF-Token") or "").strip()
            if not csrf_header or not hmac.compare_digest(
                hash_token(csrf_header), user_session.csrf_token_hash
            ):
                logger.warning(
                    "CSRF validation failed on state-changing request",
                    extra={"method": request.method, "path": request.url.path, "status_code": 403},
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Invalid or missing CSRF token",
                )

        role_val: ActorRole = (
            user.role if user.role in ROLE_PERMISSIONS else "readonly_reviewer"  # type: ignore[assignment]
        )
        return ActorContext(
            actor_id=f"user:{user.username}",
            role=role_val,
            authenticated=True,
            user_id=user.id,
            username=user.username,
            full_name=user.full_name,
            auth_method="cookie_session",
        )


def _resolve_actor_from_request(
    request: Request,
    authorization: str | None,
    x_api_key: str | None,
    *,
    allow_public_readonly: bool,
) -> ActorContext:
    settings = _resolve_settings(request)
    enforced = (
        settings.auth_required
        or settings.environment == "production"
        or settings.operator_api_key is not None
        or settings.admin_api_key is not None
    )

    token = _extract_token(authorization, x_api_key)
    if token is not None:
        if settings.admin_api_key is not None and hmac.compare_digest(
            token, settings.admin_api_key.get_secret_value()
        ):
            return ActorContext(
                actor_id="admin-key", role="admin", authenticated=True, auth_method="api_key"
            )
        if settings.operator_api_key is not None and hmac.compare_digest(
            token, settings.operator_api_key.get_secret_value()
        ):
            return ActorContext(
                actor_id="operator-key", role="operator", authenticated=True, auth_method="api_key"
            )
        logger.warning(
            "API key authentication failed",
            extra={"path": request.url.path, "status_code": 401},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid operator or administrator credentials",
        )

    cookie_token = request.cookies.get(SESSION_COOKIE_NAME)
    if cookie_token:
        return _authenticate_session_cookie(request, cookie_token)

    if enforced:
        if allow_public_readonly and request.method == "GET":
            return ActorContext(
                actor_id="public_visitor",
                role="public_viewer",
                authenticated=False,
                auth_method="public_readonly",
            )
        logger.warning(
            "Unauthenticated request rejected",
            extra={"path": request.url.path, "status_code": 401},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials required for this operation",
        )

    return ActorContext(
        actor_id="local-dev-operator",
        role="anonymous_dev",
        authenticated=False,
        auth_method="dev_fallback",
    )


def get_actor_context(
    request: Request,
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> ActorContext:
    """Authenticate caller via X-API-Key / Bearer header, or HTTP-only session cookie."""
    return _resolve_actor_from_request(
        request, authorization, x_api_key, allow_public_readonly=False
    )


def get_optional_actor_context(
    request: Request,
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> ActorContext:
    """Authenticate when credentials exist; otherwise return scoped public_viewer on GET."""
    return _resolve_actor_from_request(
        request, authorization, x_api_key, allow_public_readonly=True
    )


def require_operator(
    actor: Annotated[ActorContext, Depends(get_actor_context)],
) -> ActorContext:
    """Require operator, officer, or admin privileges when auth is enforced."""
    if actor.authenticated and not actor_has_permission(actor.role, "incidents:verify"):
        logger.warning("Operator permission denied for authenticated role")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operator or officer role required for this operation",
        )
    return actor


def require_admin(
    actor: Annotated[ActorContext, Depends(get_actor_context)],
) -> ActorContext:
    """Require administrator privileges when auth is enforced."""
    if actor.authenticated and actor.role != "admin":
        logger.warning("Administrator permission denied for authenticated role")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator role required for this operation",
        )
    if not actor.authenticated and actor.role != "anonymous_dev":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator role required",
        )
    return actor


def require_permission(permission: str) -> Callable[[ActorContext], ActorContext]:
    """FastAPI dependency factory enforcing RBAC permission membership."""

    def _dependency(actor: Annotated[ActorContext, Depends(get_actor_context)]) -> ActorContext:
        if not actor_has_permission(actor.role, permission):
            logger.warning(
                "RBAC authorization denied",
                extra={"status_code": 403},
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {permission}",
            )
        return actor

    return _dependency
