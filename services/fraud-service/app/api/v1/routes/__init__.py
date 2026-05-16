from fastapi import APIRouter
from typing import List, Optional
from uuid import UUID

from services.backend.application.services import fraud_service

router = APIRouter()


@router.post("/watchlist/properties")
def add_to_watchlist(body: dict):
    return fraud_service.add_to_watchlist(parcel_id=body.get("parcel_id"), user_id=body.get("user_id"), notes=body.get("notes"))


@router.delete("/watchlist/properties/{parcel_id}")
def remove_from_watchlist(parcel_id: UUID):
    fraud_service.remove_from_watchlist(parcel_id=parcel_id)
    return {"status": "removed"}


@router.get("/watchlist")
def get_watchlist():
    return fraud_service.get_watchlist()


@router.get("/alerts")
def get_alerts():
    return fraud_service.get_alerts()


@router.get("/cases")
def list_fraud_cases(status: Optional[str] = None, risk_level: Optional[str] = None, parcel_id: Optional[UUID] = None, skip: int = 0, limit: int = 100):
    return fraud_service.list_fraud_cases(status=status, risk_level=risk_level, parcel_id=parcel_id, skip=skip, limit=limit)


@router.post("/checks/property")
def run_fraud_check(body: dict):
    return fraud_service.run_fraud_check(lr_number=body.get("lr_number"), parcel_id=body.get("parcel_id"))


@router.get("/stats")
def get_fraud_stats():
    return fraud_service.get_fraud_stats()
