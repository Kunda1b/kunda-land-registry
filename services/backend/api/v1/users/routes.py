from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from services.backend import schemas
from services.backend.api.deps import get_current_user_role
from services.backend.core.database import get_db
from services.backend.models.user_role import UserRole, Department
from services.backend.repositories import get_or_404
from services.backend.services.user_service import verify_national_id

router = APIRouter()


@router.get("/me")
def get_current_user_profile(
    request: Request,
    role: UserRole = Depends(get_current_user_role),
):
    return {
        "user_id": request.state.user_id,
        "role": role.value,
    }


@router.get("/verify/{national_id}")
def verify_identity(national_id: str):
    return verify_national_id(national_id)


@router.get("/departments", response_model=List[schemas.institution.Department])
def list_departments(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    _checker=Depends(get_current_user_role),
):
    return db.query(Department).filter(Department.is_active == True).offset(skip).limit(limit).all()


@router.get("/departments/{department_id}", response_model=schemas.institution.Department)
def get_department(
    department_id: UUID,
    db: Session = Depends(get_db),
    _checker=Depends(get_current_user_role),
):
    return get_or_404(db, Department, department_id, "Department not found")
