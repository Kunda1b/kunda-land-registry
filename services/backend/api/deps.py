import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer
from pydantic import ValidationError

from services.backend.core.config import settings
from services.backend.models.user_role import UserRole

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_VERSION_STR}/auth/login",
    auto_error=False,
)

ALGORITHM = "HS256"


def create_access_token(subject: str, role: UserRole, expires_delta: Optional[timedelta] = None) -> str:
    issued_at = datetime.now(timezone.utc)
    expire = issued_at + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    payload = {
        "sub": subject,
        "role": role.value,
        "iat": issued_at,
        "exp": expire,
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, settings.SECRET_KEY.get_secret_value(), algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY.get_secret_value(),
            algorithms=[ALGORITHM],
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except (jwt.InvalidTokenError, ValidationError):
        raise HTTPException(status_code=401, detail="Invalid authentication token")


def _coerce_role(value: Optional[str]) -> UserRole:
    if not value:
        return UserRole.PUBLIC

    normalized = value.strip()
    if normalized.lower().startswith("bearer "):
        normalized = normalized[7:]
    normalized = normalized.replace("role:", "").replace("Role:", "").strip().lower()
    for role in UserRole:
        if normalized in {role.name.lower(), role.value.lower()}:
            return role
    return UserRole.PUBLIC


def get_current_user_role(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme),
) -> UserRole:
    if token:
        payload = decode_access_token(token)
        role_value = payload.get("role", "Public")
        role = _coerce_role(role_value)
        request.state.user_role = role.value
        request.state.user_id = payload.get("sub", "anonymous")
        request.scope["user"] = {
            "sub": request.state.user_id,
            "role": role.value,
        }
        return role

    # Only allow header/query based roles in development/local environments
    if settings.ENVIRONMENT in ("development", "local"):
        header_role = request.headers.get("X-User-Role")
        query_role = request.query_params.get("role")
        role = _coerce_role(header_role or query_role)
        request.state.user_role = role.value
        request.state.user_id = request.headers.get("X-User-ID", "anonymous")
        request.scope["user"] = {
            "sub": request.state.user_id,
            "role": role.value,
        }
        return role
    
    # Default for production when no token is present
    request.state.user_role = UserRole.PUBLIC.value
    request.state.user_id = "anonymous"
    request.scope["user"] = {
        "sub": "anonymous",
        "role": UserRole.PUBLIC.value,
    }
    return UserRole.PUBLIC


class RoleChecker:
    def __init__(self, allowed_roles: List[UserRole]):
        self.allowed_roles = allowed_roles

    def __call__(self, role: UserRole = Depends(get_current_user_role)):
        if role not in self.allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to perform this action",
            )
        return True
