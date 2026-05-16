from fastapi import HTTPException
from services.backend.repositories import BaseRepository, get_or_404
from services.backend.models.user_role import UserRole, Department, DepartmentType
from sqlalchemy.orm import Session
from typing import Optional


def verify_national_id(national_id: str) -> dict:
    if national_id.startswith("GMB"):
        return {
            "status": "verified",
            "name": "Mock Citizen",
            "id": national_id,
            "source": "Gambia National ID Service",
        }
    raise HTTPException(status_code=404, detail="National ID not found or invalid format")
