from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from services.backend import schemas
from services.backend.api.deps import RoleChecker
from services.backend.core.database import get_db
from services.backend.models.registry_service import LandChargeStatus
from services.backend.models.user_role import UserRole
from services.backend.schemas.charge import ChargeDischarge, ChargePriorityCreate
from services.backend.services import charge_service

router = APIRouter()


@router.post(
    "/",
    response_model=schemas.LandCharge,
    dependencies=[Depends(RoleChecker([UserRole.REGISTRAR, UserRole.ADMIN]))],
)
def register_charge(charge: schemas.LandChargeCreate, db: Session = Depends(get_db)):
    return charge_service.register_charge(db, charge)


@router.get("/", response_model=List[schemas.LandCharge])
def search_charges(
    lr_number: Optional[str] = None,
    title_number: Optional[str] = None,
    creditor_name: Optional[str] = None,
    debtor_name: Optional[str] = None,
    status: Optional[LandChargeStatus] = None,
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return charge_service.search_charges(
        db, lr_number=lr_number, title_number=title_number,
        creditor_name=creditor_name, debtor_name=debtor_name, status=status,
        skip=skip, limit=limit,
    )


@router.get("/{charge_id}", response_model=schemas.LandCharge)
def get_charge(charge_id: UUID, db: Session = Depends(get_db)):
    return charge_service.get_charge(db, charge_id)


@router.get("/titles/{title_number}", response_model=List[schemas.LandCharge])
def list_title_charges(
    title_number: str,
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return charge_service.list_title_charges(db, title_number, skip=skip, limit=limit)


@router.patch(
    "/{charge_id}/discharge",
    response_model=schemas.LandCharge,
    dependencies=[Depends(RoleChecker([UserRole.REGISTRAR, UserRole.ADMIN]))],
)
def discharge_charge(
    charge_id: UUID,
    body: ChargeDischarge,
    db: Session = Depends(get_db),
):
    return charge_service.discharge_charge(db, charge_id, notes=body.notes)


@router.post(
    "/{charge_id}/priority",
    response_model=schemas.LandCharge,
    dependencies=[Depends(RoleChecker([UserRole.REGISTRAR, UserRole.ADMIN]))],
)
def register_charge_priority(
    charge_id: UUID,
    body: ChargePriorityCreate,
    db: Session = Depends(get_db),
):
    return charge_service.register_priority(db, charge_id, body.priority_notice)
