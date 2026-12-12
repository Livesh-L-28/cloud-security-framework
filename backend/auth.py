"""JWT authentication, bcrypt password hashing, RBAC, and login rate limiting."""

from __future__ import annotations

import os
import secrets
import threading
import time
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import UserORM
from database.session import get_db

_EPHEMERAL_DEV_SECRET = secrets.token_urlsafe(32)
_ALGORITHM = "HS256"
_bearer_scheme = HTTPBearer(auto_error=False)


class UserRole(str, Enum):
    """Supported RBAC roles."""

    ADMIN = "ADMIN"
    ANALYST = "ANALYST"
    APPROVER = "APPROVER"
    VIEWER = "VIEWER"


class AuthenticatedUser(BaseModel):
    """Verified user identity extracted from JWT."""

    username: str
    role: UserRole


def _get_jwt_secret() -> str:
    return os.getenv("JWT_SECRET_KEY") or _EPHEMERAL_DEV_SECRET


def _get_jwt_expire_minutes() -> int:
    return int(os.getenv("JWT_EXPIRE_MINUTES", "60"))


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    if not plain_password or len(plain_password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(
    username: str,
    role: UserRole,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed HS256 JWT with expiration."""
    now = datetime.now(UTC)
    exp = now + (expires_delta or timedelta(minutes=_get_jwt_expire_minutes()))
    payload = {
        "sub": username,
        "role": role.value,
        "iat": now,
        "exp": exp,
    }
    return jwt.encode(payload, _get_jwt_secret(), algorithm=_ALGORITHM)


def decode_access_token(token: str) -> AuthenticatedUser:
    """Decode and validate a JWT access token."""
    try:
        payload = jwt.decode(token, _get_jwt_secret(), algorithms=[_ALGORITHM])
        username = payload.get("sub")
        role_raw = payload.get("role")
        if not username or not role_raw:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token.",
            )
        return AuthenticatedUser(username=str(username), role=UserRole(str(role_raw)))
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
        ) from exc
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> AuthenticatedUser:
    """FastAPI dependency returning the verified JWT user (401 if missing/invalid/inactive)."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    auth_user = decode_access_token(credentials.credentials)
    user_row = db.execute(
        select(UserORM).where(UserORM.username == auth_user.username)
    ).scalar_one_or_none()
    if user_row is None or not user_row.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or does not exist.",
        )
    return AuthenticatedUser(username=user_row.username, role=UserRole(user_row.role))


def require_roles(*allowed_roles: UserRole):
    """Dependency factory enforcing RBAC role membership (403 on insufficient privilege)."""

    def _checker(
        current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    ) -> AuthenticatedUser:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role.value}' is not authorized for this action.",
            )
        return current_user

    return _checker


class LoginRateLimiter:
    """Simple thread-safe sliding-window rate limiter for login attempts."""

    def __init__(self, max_attempts: int = 10, window_seconds: int = 60) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def check(self, request: Request) -> None:
        """Raise 429 if client exceeds max_attempts within window_seconds."""
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            recent = [t for t in self._attempts[client_ip] if t > cutoff]
            if len(recent) >= self.max_attempts:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many login attempts. Please try again later.",
                )
            recent.append(now)
            self._attempts[client_ip] = recent


login_rate_limiter = LoginRateLimiter()
