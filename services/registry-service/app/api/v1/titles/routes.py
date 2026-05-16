from uuid import UUID

from fastapi import APIRouter, Depends, Query

router = APIRouter()


@router.get("/{title_number}")
def lookup_by_title_number(title_number: str):
    return {"message": "lookup_by_title_number", "title_number": title_number}


@router.post("/")
def create_title():
    return {"message": "create_title"}


@router.get("/certificate/{id}")
def get_title_certificate(
    id: UUID,
    format: str = Query("json", pattern="^(json|pdf)$"),
):
    return {"message": "get_title_certificate", "id": str(id), "format": format}
