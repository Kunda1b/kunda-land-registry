import hashlib
from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from services.backend import models, schemas
from services.backend.core.datetime_utils import utcnow
from services.backend.core.hashing import calculate_record_hash
from services.backend.repositories import get_or_404


def lookup_title(db: Session, title_number: str) -> models.TitleDeed:
    title = db.query(models.TitleDeed).filter(
        models.TitleDeed.title_number == title_number
    ).first()
    if title is None:
        raise HTTPException(status_code=404, detail="Title not found")
    return title


def create_title(db: Session, title_in: schemas.TitleCreate) -> models.TitleDeed:
    parcel = get_or_404(db, models.LandParcel, title_in.parcel_id, "Parcel not found")

    previous_title = db.query(models.TitleDeed).filter(
        models.TitleDeed.parcel_id == title_in.parcel_id,
    ).order_by(models.TitleDeed.title_version.desc()).first()

    version = (previous_title.title_version + 1) if previous_title else 1
    prev_id = previous_title.id if previous_title else None

    hash_payload = f"{title_in.title_number}|{title_in.parcel_id}|{title_in.registration_date}|{version}"
    record_hash = hashlib.sha256(hash_payload.encode()).hexdigest()

    db_title = models.TitleDeed(
        **title_in.model_dump(),
        title_version=version,
        previous_title_id=prev_id,
        record_hash=record_hash,
    )
    db.add(db_title)
    db.commit()
    db.refresh(db_title)
    return db_title


def get_certificate(db: Session, id: UUID, format: str) -> dict:
    title = get_or_404(db, models.TitleDeed, id, "Title not found")

    qr_data = f"{title.title_number}-{title.registration_date}"
    qr_code_ref = hashlib.sha256(qr_data.encode()).hexdigest()[:12].upper()

    if format == "pdf":
        return {
            "message": "Async PDF generation triggered",
            "format": "pdf",
            "qr_code_ref": qr_code_ref,
            "status": "processing",
        }

    return {
        "title": title,
        "qr_code_ref": qr_code_ref,
        "current_status": title.status,
    }


def _ownership_history_entry(record: models.OwnershipHistory) -> schemas.OwnershipHistoryEntry:
    payload = schemas.OwnershipHistory.model_validate(record).model_dump()
    payload["owner_name"] = record.owner.name if record.owner else None
    payload["title_number"] = record.title.title_number if record.title else None
    payload["is_current"] = record.valid_to is None
    return schemas.OwnershipHistoryEntry(**payload)


def create_ownership_history(
    db: Session, history_in: schemas.OwnershipHistoryCreate
) -> schemas.OwnershipHistoryEntry:
    parcel = get_or_404(db, models.LandParcel, history_in.parcel_id, "Parcel not found")

    owner = get_or_404(db, models.Owner, history_in.owner_id, "Owner not found")

    title = None
    if history_in.title_id:
        title = get_or_404(db, models.TitleDeed, history_in.title_id, "Title not found")
        if title.parcel_id != history_in.parcel_id:
            raise HTTPException(status_code=400, detail="Title does not belong to this parcel")

    db_history = models.OwnershipHistory(**history_in.model_dump())
    db.add(db_history)
    db.commit()
    db.refresh(db_history)
    return _ownership_history_entry(db_history)


def list_parcel_ownership_history(
    db: Session, parcel_id: UUID, skip: int = 0, limit: int = 100
) -> List[schemas.OwnershipHistoryEntry]:
    records = (
        db.query(models.OwnershipHistory)
        .filter(models.OwnershipHistory.parcel_id == parcel_id)
        .order_by(models.OwnershipHistory.valid_from.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [_ownership_history_entry(record) for record in records]
