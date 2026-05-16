from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query

router = APIRouter()


@router.get("/")
def search_properties(
    description: str = Query(..., min_length=2),
    region: Optional[str] = None,
    limit: int = Query(25, ge=1, le=100),
):
    return {"message": "search_properties", "description": description, "region": region, "limit": limit}


@router.get("/{lr_number}")
def lookup_by_lr_number(lr_number: str):
    return {"message": "lookup_by_lr_number", "lr_number": lr_number}
