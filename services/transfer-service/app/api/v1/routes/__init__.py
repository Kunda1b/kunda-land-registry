from fastapi import APIRouter
from typing import List, Optional
from uuid import UUID

from services.backend.application.services import transfer_service

router = APIRouter()


@router.post("/")
def create_transfer(transaction: dict):
    return transfer_service.create_transaction(transaction)


@router.get("/")
def list_transfers(
    type: Optional[str] = None,
    status: Optional[str] = None,
    parcel_id: Optional[UUID] = None,
    skip: int = 0,
    limit: int = 100,
):
    return transfer_service.list_transactions(type=type, status=status, parcel_id=parcel_id, skip=skip, limit=limit)


@router.get("/{id}")
def get_transfer(id: UUID):
    return transfer_service.get_transaction(id)


@router.patch("/{id}/approve")
def approve_transfer(id: UUID):
    return transfer_service.approve_transaction(id)


@router.patch("/{id}/register")
def register_transfer(id: UUID):
    return transfer_service.register_transaction(id)


@router.post("/{id}/complete")
def complete_transfer(id: UUID):
    return transfer_service.complete_transfer(id)


@router.post("/{id}/escalate")
def escalate_transfer(id: UUID):
    return transfer_service.escalate_transaction(id)


@router.get("/queues/{role}")
def get_queue(role: str):
    return transfer_service.get_workflow_queue(role)
