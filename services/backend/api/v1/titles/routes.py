from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from services.backend import schemas
from services.backend.api.deps import RoleChecker
from services.backend.core.database import get_db
from services.backend.models.user_role import UserRole
from services.backend.services import title_service

router = APIRouter()


@router.get("/{title_number}", response_model=schemas.Title)
def read_title_by_number(title_number: str, db: Session = Depends(get_db)):
    return title_service.lookup_title(db, title_number)


@router.get("/certificate/{id}")
def get_title_certificate(
    id: UUID,
    format: str = Query("json", pattern="^(json|pdf)$"),
    db: Session = Depends(get_db),
):
    return title_service.get_certificate(db, id, format)


@router.post("/", response_model=schemas.Title)
def create_title(title: schemas.TitleCreate, db: Session = Depends(get_db)):
    return title_service.create_title(db, title)


@router.post(
    "/ownership-history",
    response_model=schemas.OwnershipHistoryEntry,
    dependencies=[Depends(RoleChecker([UserRole.REGISTRAR, UserRole.ADMIN]))],
)
def create_ownership_history(
    history: schemas.OwnershipHistoryCreate,
    db: Session = Depends(get_db),
):
    return title_service.create_ownership_history(db, history)


@router.get(
    "/parcels/{parcel_id}/ownership-history",
    response_model=List[schemas.OwnershipHistoryEntry],
)
def list_parcel_ownership_history(
    parcel_id: UUID,
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return title_service.list_parcel_ownership_history(db, parcel_id, skip=skip, limit=limit)
