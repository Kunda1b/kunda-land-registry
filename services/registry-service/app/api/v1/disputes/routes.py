from uuid import UUID

from fastapi import APIRouter, Depends

router = APIRouter()


@router.post("/")
def create_dispute():
    return {"message": "create_dispute"}


@router.get("/")
def list_disputes():
    return {"message": "list_disputes"}


@router.patch("/{id}")
def update_dispute(id: UUID):
    return {"message": "update_dispute", "id": str(id)}
