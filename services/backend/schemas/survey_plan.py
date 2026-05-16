from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import List, Optional
from .parcel import GeoJSONPolygon

class SurveyPlanBase(BaseModel):
    plan_number: str
    survey_date: datetime
    surveyor_name: str

class SurveyPlanCreate(SurveyPlanBase):
    boundary: GeoJSONPolygon
    parcel_id: Optional[UUID] = None

class SurveyPlan(SurveyPlanBase):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
