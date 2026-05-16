from sqlalchemy import Column, String, UUID, ForeignKey, DateTime, text
from geoalchemy2 import Geometry
from services.backend.core.database import Base
from sqlalchemy.sql import func
import uuid

class SurveyPlan(Base):
    __tablename__ = "survey_plans"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_number = Column(String, unique=True, index=True, nullable=False) # DLS-style plan numbers
    survey_date = Column(DateTime(timezone=True), nullable=False)
    surveyor_name = Column(String, nullable=False)
    boundary = Column(Geometry(geometry_type='POLYGON', srid=4326), nullable=False)
    
    parcel_id = Column(UUID(as_uuid=True), ForeignKey("parcels.id"), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
