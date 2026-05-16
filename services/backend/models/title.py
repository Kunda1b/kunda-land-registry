from sqlalchemy import Column, String, Date, Integer, Enum, UUID, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from services.backend.core.database import Base
import uuid
import enum

class InterestType(str, enum.Enum):
    """Types of legal interest in land property."""
    FREEHOLD = "Freehold"
    LEASEHOLD = "Leasehold"
    CUSTOMARY = "Customary"
    GOVERNMENT_LEASE = "Government Lease"

class TitleStatus(str, enum.Enum):
    """Lifecycle states for a registered title deed."""
    ACTIVE = "Active"
    CANCELLED = "Cancelled"
    EXPIRED = "Expired"
    SUSPENDED = "Suspended"

class TitleDeed(Base):
    """Represents a registered title deed linked to a land parcel.
    
    Tracks ownership interest type (freehold/leasehold), status, version history,
    and contains a record hash for audit trail integrity.
    """

    __tablename__ = "titles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title_number = Column(String, unique=True, index=True, nullable=False) # Renamed from deed_number to match User Request
    issued_at = Column(DateTime(timezone=True), server_default=func.now())
    registration_date = Column(Date, nullable=False)
    status = Column(Enum(TitleStatus), default=TitleStatus.ACTIVE, index=True)
    interest_type = Column(Enum(InterestType), nullable=False)
    term_years = Column(Integer, nullable=True) # for leases
    expiry_date = Column(Date, nullable=True)
    title_version = Column(Integer, default=1)
    previous_title_id = Column(UUID(as_uuid=True), ForeignKey("titles.id"), nullable=True)
    
    parcel_id = Column(UUID(as_uuid=True), ForeignKey("parcels.id"), nullable=False)
    parcel = relationship("LandParcel", backref="titles")

    # Convenience field for current owner, though full history is in ownership_history
    current_owner_id = Column(UUID(as_uuid=True), ForeignKey("owners.id"), nullable=True)
    current_owner = relationship("Owner")

    # v1.2: Immutable Audit Trail
    record_hash = Column(String, nullable=True, index=True)
