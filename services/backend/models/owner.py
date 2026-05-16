from sqlalchemy import Column, String, Enum, UUID, JSON
from services.backend.core.database import Base
import uuid
import enum

class OwnerType(str, enum.Enum):
    """Legal ownership categories recognized by the Gambian land registry."""
    INDIVIDUAL = "Individual"
    CORPORATE = "Corporate"
    GOVERNMENT = "Government"
    TRUST = "Trust"

class IDType(str, enum.Enum):
    """Accepted identification document types for owner identity verification."""
    NATIONAL_ID = "National ID"
    PASSPORT = "Passport"
    DRIVER_LICENSE = "Driver License"
    BUSINESS_REGISTRATION = "Business Registration"
    TAX_ID = "Tax ID"

class Owner(Base):
    """Represents a registered property owner (individual, corporate, or government).
    
    Stores identity verification details including ID type/number and contact info.
    """

    __tablename__ = "owners"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    owner_type = Column(Enum(OwnerType), nullable=False)
    id_type = Column(Enum(IDType), nullable=False)
    id_number = Column(String, unique=True, index=True, nullable=False)
    contact_info = Column(JSON, nullable=True)
