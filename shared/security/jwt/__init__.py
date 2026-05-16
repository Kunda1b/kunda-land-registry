from services.backend.api.deps import create_access_token, decode_access_token, get_current_user_role, RoleChecker
from services.backend.models.user_role import UserRole

ROLE_HIERARCHY = {
    UserRole.PUBLIC: 0,
    UserRole.CLERK: 1,
    UserRole.SURVEYOR: 2,
    UserRole.REGISTRAR: 3,
    UserRole.AUDITOR: 4,
    UserRole.ADMIN: 5,
}
