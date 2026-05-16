from services.backend.api.deps import create_access_token
from services.backend.models.user_role import UserRole
from datetime import timedelta

def token_for_role(role: UserRole) -> str:
    return create_access_token(
        subject=f"test-{role.name.lower()}",
        role=role,
        expires_delta=timedelta(hours=1),
    )
