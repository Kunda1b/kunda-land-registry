from pydantic import BaseModel, field_validator, ConfigDict
from uuid import UUID
from datetime import date, datetime
from typing import Optional
import re
from services.backend.models.title import InterestType, TitleStatus

class TitleBase(BaseModel):
    title_number: str
    interest_type: InterestType
    registration_date: date
    expiry_date: Optional[date] = None
    status: TitleStatus = TitleStatus.ACTIVE

    @field_validator("title_number")
    @classmethod
    def validate_title_number(cls, v: str) -> str:
        if not re.match(r"^[A-Z0-9]{5,15}$", v):
            raise ValueError("Title number must be 5-15 alphanumeric characters")
        return v.upper()

class TitleCreate(TitleBase):
    parcel_id: UUID
    current_owner_id: Optional[UUID] = None
    term_years: Optional[int] = None

class Title(TitleBase):
    id: UUID
    issued_at: datetime
    title_version: int
    current_owner_id: Optional[UUID] = None
    previous_title_id: Optional[UUID] = None

    model_config = ConfigDict(from_attributes=True)

