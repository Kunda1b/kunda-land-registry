from sqlalchemy import Column, String, Float, Enum, UUID, Integer, Boolean, DateTime
from geoalchemy2 import Geometry
from services.backend.core.database import Base
import uuid
import enum

class LandUse(str, enum.Enum):
    """Enumerates the permitted land use classifications under Gambian law."""
    RESIDENTIAL = "Residential"
    COMMERCIAL = "Commercial"
    AGRICULTURAL = "Agricultural"
    INDUSTRIAL = "Industrial"
    GOVERNMENT = "Government"

class Region(str, enum.Enum):
    """Administrative regions of The Gambia used for parcel jurisdiction."""
    BANJUL = "Banjul"
    KANIFING = "Kanifing"
    WEST_COAST = "West Coast"
    NORTH_BANK = "North Bank"
    LOWER_RIVER = "Lower River"
    CENTRAL_RIVER = "Central River"
    UPPER_RIVER = "Upper River"

class LandParcel(Base):
    """Represents a registered land parcel with spatial coordinates and legal attributes.
    
    Each parcel has a unique LR number (e.g., LR10001), physical address, 
    land use classification, region, and optional GIS polygon geometry.
    """

    __tablename__ = "parcels"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lr_number = Column(String, unique=True, index=True, nullable=False)
    area_sqm = Column(Float, nullable=False)
    coordinates = Column(Geometry(geometry_type='POLYGON', srid=4326))
    land_use = Column(Enum(LandUse), nullable=False)
    physical_address = Column(String, nullable=False)
    region = Column(Enum(Region), nullable=False)
    jurisdiction_code = Column(String, index=True, nullable=True) # e.g., WCR, BCC, KMC
    
    # v2.2: Mapping System Enhancements
    trust_score = Column(Integer, default=0) # 0-100 derived from verification engine
    is_disputed = Column(Boolean, default=False, index=True)
    last_verified_at = Column(DateTime(timezone=True), nullable=True)
    survey_plan_number = Column(String, nullable=True)
