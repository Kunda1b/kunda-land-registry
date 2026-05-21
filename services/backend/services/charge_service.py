import secrets
from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from services.backend import models, schemas
from services.backend.core.datetime_utils import utcnow
from services.backend.models.registry_service import LandChargeStatus
from services.backend.repositories import get_or_404


def _reference(prefix: str) -> str:
    return f"{prefix}-{utcnow():%Y%m%d}-{secrets.token_hex(3).upper()}"


def register_charge(db: Session, charge_in: schemas.LandChargeCreate) -> models.LandCharge:
    parcel = db.query(models.LandParcel).filter(models.LandParcel.id == charge_in.parcel_id).first()
    if not parcel:
        raise HTTPException(status_code=404, detail="Parcel not found")

    if charge_in.title_id:
        title = db.query(models.TitleDeed).filter(models.TitleDeed.id == charge_in.title_id).first()
        if not title:
            raise HTTPException(status_code=404, detail="Title not found")
        if title.parcel_id != charge_in.parcel_id:
            raise HTTPException(status_code=400, detail="Title does not belong to this parcel")

    payload = charge_in.model_dump()
    payload["charge_number"] = payload.get("charge_number") or _reference("CHG")
    db_charge = models.LandCharge(**payload)
    db.add(db_charge)
    db.commit()
    db.refresh(db_charge)
    return db_charge


def search_charges(
    db: Session,
    lr_number: Optional[str] = None,
    title_number: Optional[str] = None,
    creditor_name: Optional[str] = None,
    debtor_name: Optional[str] = None,
    status: Optional[LandChargeStatus] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[models.LandCharge]:
    query = db.query(models.LandCharge)
    if lr_number:
        query = query.join(models.LandParcel, models.LandCharge.parcel_id == models.LandParcel.id).filter(
            models.LandParcel.lr_number == lr_number,
        )
    if title_number:
        title = db.query(models.TitleDeed).filter(models.TitleDeed.title_number == title_number.upper()).first()
        if title:
            query = query.filter(models.LandCharge.title_id == title.id)
    if creditor_name:
        query = query.filter(models.LandCharge.creditor_name.ilike(f"%{creditor_name}%"))
    if debtor_name:
        query = query.filter(models.LandCharge.debtor_name.ilike(f"%{debtor_name}%"))
    if status:
        query = query.filter(models.LandCharge.status == status)
    return query.order_by(models.LandCharge.registration_date.desc()).offset(skip).limit(limit).all()


def get_charge(db: Session, charge_id: UUID) -> models.LandCharge:
    return get_or_404(db, models.LandCharge, charge_id, detail="Charge not found")


def list_title_charges(db: Session, title_number: str, skip: int = 0, limit: int = 100) -> List[models.LandCharge]:
    title = db.query(models.TitleDeed).filter(models.TitleDeed.title_number == title_number.upper()).first()
    if not title:
        raise HTTPException(status_code=404, detail="Title not found")
    return (
        db.query(models.LandCharge)
        .filter(
            models.LandCharge.parcel_id == title.parcel_id,
        )
        .order_by(models.LandCharge.registration_date.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def discharge_charge(db: Session, charge_id: UUID, notes: Optional[str] = None) -> models.LandCharge:
    charge = get_or_404(db, models.LandCharge, charge_id, detail="Charge not found")
    if charge.status != LandChargeStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Charge is not active and cannot be discharged")
    charge.status = LandChargeStatus.DISCHARGED
    if notes:
        charge.notes = notes
    db.commit()
    db.refresh(charge)
    return charge


def register_priority(db: Session, charge_id: UUID, priority_notice: str) -> models.LandCharge:
    charge = get_or_404(db, models.LandCharge, charge_id, detail="Charge not found")
    charge.priority_notice = priority_notice
    db.commit()
    db.refresh(charge)
    return charge


def get_parcel_mortgages(db: Session, parcel_id: UUID, status: str = "active") -> dict:
    query = db.query(models.LandCharge).filter(
        models.LandCharge.parcel_id == parcel_id,
        models.LandCharge.charge_type == models.LandChargeType.MORTGAGE,
    )
    if status == "active":
        query = query.filter(models.LandCharge.status == LandChargeStatus.ACTIVE)
    charges = query.order_by(models.LandCharge.registration_date.desc()).all()
    return {
        "parcel_id": parcel_id,
        "status": status,
        "mortgages": charges,
    }
