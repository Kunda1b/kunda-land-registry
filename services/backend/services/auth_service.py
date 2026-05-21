from datetime import timedelta

from services.backend.api.deps import create_access_token
from services.backend.core.config import settings
from services.backend.models.user_role import UserRole

DEV_CREDENTIALS = {
    "admin": UserRole.ADMIN,
    "registrar": UserRole.REGISTRAR,
    "surveyor": UserRole.SURVEYOR,
    "clerk": UserRole.CLERK,
    "auditor": UserRole.AUDITOR,
    "public": UserRole.PUBLIC,
}


def authenticate(username: str, password: str) -> dict | None:
    if settings.ENVIRONMENT != "production":
        role = DEV_CREDENTIALS.get(username)
        if role and password == settings.DEV_PASSWORD:
            token = create_access_token(
                subject=username,
                role=role,
                expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
            )
            return {
                "access_token": token,
                "token_type": "bearer",
                "role": role.value,
                "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            }
    return None
