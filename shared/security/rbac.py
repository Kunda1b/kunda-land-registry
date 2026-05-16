from services.backend.models.user_role import UserRole

ROLE_HIERARCHY = {
    UserRole.PUBLIC: 0,
    UserRole.CLERK: 1,
    UserRole.SURVEYOR: 2,
    UserRole.REGISTRAR: 3,
    UserRole.AUDITOR: 4,
    UserRole.ADMIN: 5,
}

def role_at_least(min_role: UserRole) -> UserRole:
    return min_role
