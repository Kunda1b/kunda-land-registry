from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from services.backend import models, schemas
from services.backend.services import property_service


def get_public_property_info(db: Session, lr_number: str) -> dict:
    parcel = (
        db.query(models.LandParcel)
        .filter(models.LandParcel.lr_number == lr_number)
        .first()
    )
    if not parcel:
        raise HTTPException(status_code=404, detail="Property not found")
    return {
        "lr_number": parcel.lr_number,
        "region": parcel.region.value,
        "land_use": parcel.land_use.value,
        "physical_address": parcel.physical_address,
    }


def get_public_ownership(db: Session, lr_number: str) -> dict:
    parcel = (
        db.query(models.LandParcel)
        .filter(models.LandParcel.lr_number == lr_number)
        .first()
    )
    if not parcel:
        raise HTTPException(status_code=404, detail="Property not found")

    records = (
        db.query(models.OwnershipHistory)
        .filter(
            models.OwnershipHistory.parcel_id == parcel.id,
            models.OwnershipHistory.valid_to.is_(None),
        )
        .all()
    )

    return {
        "lr_number": parcel.lr_number,
        "current_owners": [
            {"name": record.owner.name, "type": record.owner.owner_type.value}
            for record in records
            if record.owner
        ],
    }


def get_public_parcel(db: Session, parcel_id: UUID) -> dict:
    parcel = (
        db.query(models.LandParcel)
        .filter(models.LandParcel.id == parcel_id)
        .first()
    )
    if not parcel:
        raise HTTPException(status_code=404, detail="Parcel not found")
    return {
        "id": str(parcel.id),
        "lr_number": parcel.lr_number,
        "area_sqm": parcel.area_sqm,
        "region": parcel.region.value,
        "physical_address": parcel.physical_address,
        "land_use": parcel.land_use.value,
    }


def get_parcel_status(db: Session, parcel_id: UUID) -> dict:
    parcel = (
        db.query(models.LandParcel)
        .filter(models.LandParcel.id == parcel_id)
        .first()
    )
    if not parcel:
        raise HTTPException(status_code=404, detail="Parcel not found")

    pending_count = (
        db.query(models.Transaction)
        .filter(
            models.Transaction.parcel_id == parcel_id,
            models.Transaction.status == models.TransactionStatus.PENDING,
        )
        .count()
    )

    if parcel.is_disputed:
        status = "Disputed"
    elif pending_count > 0:
        status = "In Process"
    else:
        status = "Stable"

    return {
        "parcel_id": str(parcel_id),
        "lr_number": parcel.lr_number,
        "status": status,
        "pending_actions": pending_count,
        "is_disputed": parcel.is_disputed,
    }


def verify_title(db: Session, title_number: str) -> dict:
    return property_service.verify_title_existence(db, title_number)


def search_public_properties(
    db: Session,
    description: str,
    region: Optional[str] = None,
    skip: int = 0,
    limit: int = 25,
) -> List[schemas.PropertyDescriptionSearchResult]:
    return property_service.search_properties(
        db, description=description, region=region, skip=skip, limit=limit
    )


def check_public_encumbrances(db: Session, parcel_id: UUID) -> dict:
    return property_service.get_public_encumbrances(db, parcel_id)


def developer_verify(db: Session, id: str) -> dict:
    return property_service.developer_verify_ownership(db, id)


def developer_trust(db: Session, id: str) -> dict:
    return property_service.developer_property_trust_score(db, id)


def developer_parcel_lookup(db: Session, lr_number: str) -> dict:
    return property_service.developer_lookup_parcel(db, lr_number)
