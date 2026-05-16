from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import List, Optional, Dict

class FieldInspectionBase(BaseModel):
    verification_request_id: UUID
    inspector_id: str
    notes: Optional[str] = None
    is_occupied: bool = False
    has_structure: bool = False
    sync_id: Optional[str] = None

class GPSPoint(BaseModel):
    lat: float
    lng: float
    accuracy: Optional[float] = None

class FieldInspectionCreate(FieldInspectionBase):
    location: GPSPoint
    photo_urls: Optional[List[str]] = []

class FieldInspection(FieldInspectionBase):
    id: UUID
    inspection_date: datetime
    photo_urls: List[str] = []
    signature_id: Optional[UUID] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class SyncBatch(BaseModel):
    inspections: List[FieldInspectionCreate]
