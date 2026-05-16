from pydantic import BaseModel, Field, field_validator, ConfigDict
from uuid import UUID
from typing import List, Optional, Annotated
import re
from services.backend.models.parcel import LandUse, Region
from .owner import OwnerBase
from .title import TitleBase

class ParcelBase(BaseModel):
    lr_number: Annotated[str, Field(min_length=3)]
    area_sqm: float
    land_use: LandUse
    physical_address: Annotated[str, Field(min_length=1)]
    region: Region
    jurisdiction_code: Optional[str] = None

    @field_validator("lr_number")
    @classmethod
    def validate_lr_number(cls, v: str) -> str:
        if not re.match(r"^LR\d{3,10}$", v):
            raise ValueError("LR number must start with 'LR' followed by 3 to 10 digits")
        return v
    
    @field_validator("jurisdiction_code")
    @classmethod
    def validate_jurisdiction(cls, v: Optional[str]) -> Optional[str]:
        if v and len(v) != 3:
            raise ValueError("Jurisdiction code must be exactly 3 uppercase letters (e.g., WCR)")
        return v.upper() if v else v

class GeoJSONPolygon(BaseModel):
    type: str = Field("Polygon", pattern="^Polygon$")
    coordinates: List[List[List[float]]] # List of rings, each ring is a list of [lon, lat]

class ParcelCreate(ParcelBase):
    coordinates: Optional[GeoJSONPolygon] = None

class Parcel(ParcelBase):
    id: UUID
    trust_score: int = 0
    is_disputed: bool = False
    last_verified_at: Optional[str] = None # Simplified for now

    model_config = ConfigDict(from_attributes=True)

class ParcelDetail(Parcel):
    current_owners: List[OwnerBase] = []
    active_titles: List[TitleBase] = []
    encumbrances: List[str] = []
    survey_plan_number: Optional[str] = None
    fraud_risk_level: Optional[str] = None
