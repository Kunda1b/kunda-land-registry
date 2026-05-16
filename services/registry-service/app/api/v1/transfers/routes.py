from uuid import UUID

from fastapi import APIRouter, Depends

router = APIRouter()


@router.post("/")
def create_transfer():
    return {"message": "create_transfer"}


@router.get("/{id}")
def get_transfer(id: UUID):
    return {"message": "get_transfer", "id": str(id)}


@router.patch("/{id}/approve")
def approve_transfer(id: UUID):
    return {"message": "approve_transfer", "id": str(id)}


@router.patch("/{id}/complete")
def complete_transfer(id: UUID):
    return {"message": "complete_transfer", "id": str(id)}
