from fastapi import APIRouter, Depends
from pydantic import BaseModel

from services.backend.api.deps import get_current_user_role
from services.backend.models.user_role import UserRole
from services.backend.services.auth_service import authenticate

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    expires_in: int


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest):
    result = authenticate(body.username, body.password)
    if result is None:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    return TokenResponse(**result)


@router.get("/me")
def get_current_user_info(role: UserRole = Depends(get_current_user_role)):
    return {"role": role.value}
