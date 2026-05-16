from uuid import UUID

from fastapi import APIRouter, Depends

router = APIRouter()


@router.post("/verify")
def verify_ownership():
    return {"message": "verify_ownership"}


@router.get("/history/{parcel_id}")
def get_ownership_history(parcel_id: UUID):
    return {"message": "get_ownership_history", "parcel_id": str(parcel_id)}
