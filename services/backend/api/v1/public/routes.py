from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from services.backend import schemas
from services.backend.core.database import get_db
from services.backend.services import public_service

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get("/properties/{lr_number}")
@limiter.limit("5/minute")
def get_public_property_info(
    request: Request,
    lr_number: str,
    db: Session = Depends(get_db),
):
    return public_service.get_public_property_info(db, lr_number)


@router.get("/properties/{lr_number}/ownership")
@limiter.limit("5/minute")
def get_public_ownership(
    request: Request,
    lr_number: str,
    db: Session = Depends(get_db),
):
    return public_service.get_public_ownership(db, lr_number)


@router.get("/parcels/{id}")
@limiter.limit("5/minute")
def get_public_parcel(
    request: Request,
    id: UUID,
    db: Session = Depends(get_db),
):
    return public_service.get_public_parcel(db, id)


@router.get("/titles/{title_number}")
@limiter.limit("5/minute")
def get_public_title(
    request: Request,
    title_number: str,
    db: Session = Depends(get_db),
):
    return public_service.verify_title(db, title_number)


@router.get("/properties/search")
@limiter.limit("5/minute")
def search_public_properties(
    request: Request,
    description: str = Query(..., min_length=2),
    region: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return public_service.search_public_properties(
        db, description=description, region=region, skip=skip, limit=limit
    )


@router.get("/verify/{title_number}")
@limiter.limit("5/minute")
def verify_title_existence(
    request: Request,
    title_number: str,
    db: Session = Depends(get_db),
):
    return public_service.verify_title(db, title_number)


@router.get("/parcels/{id}/status")
@limiter.limit("5/minute")
def get_parcel_status(
    request: Request,
    id: UUID,
    db: Session = Depends(get_db),
):
    return public_service.get_parcel_status(db, id)


@router.get("/encumbrances/{parcel_id}")
@limiter.limit("5/minute")
def check_public_encumbrances(
    request: Request,
    parcel_id: UUID,
    db: Session = Depends(get_db),
):
    return public_service.check_public_encumbrances(db, parcel_id)


@router.get("/developer/verify/{id}")
@limiter.limit("5/minute")
def developer_verify_ownership(
    request: Request,
    id: str,
    db: Session = Depends(get_db),
):
    return public_service.developer_verify(db, id)


@router.get("/developer/trust/{id}")
@limiter.limit("5/minute")
def developer_property_trust_score(
    request: Request,
    id: str,
    db: Session = Depends(get_db),
):
    return public_service.developer_trust(db, id)


@router.get("/developer/parcels/{lr_number}")
@limiter.limit("5/minute")
def developer_parcel_lookup(
    request: Request,
    lr_number: str,
    db: Session = Depends(get_db),
):
    return public_service.developer_parcel_lookup(db, lr_number)
