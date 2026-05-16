from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, model_validator, ConfigDict


class OwnershipHistoryBase(BaseModel):
    parcel_id: UUID
    owner_id: UUID
    title_id: Optional[UUID] = None
    ownership_share: Optional[str] = None
    valid_from: date
    valid_to: Optional[date] = None
    instrument_number: Optional[str] = None
    change_reason: Optional[str] = None

    @model_validator(mode="after")
    def validate_dates(self):
        if self.valid_to and self.valid_to < self.valid_from:
            raise ValueError("valid_to must be on or after valid_from")
        return self


class OwnershipHistoryCreate(OwnershipHistoryBase):
    pass


class OwnershipHistory(OwnershipHistoryBase):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class OwnershipHistoryEntry(OwnershipHistory):
    owner_name: Optional[str] = None
    title_number: Optional[str] = None
    is_current: bool = Field(default=False)
