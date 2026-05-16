import uuid

from sqlalchemy import Column, Date, DateTime, ForeignKey, String, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from services.backend.core.database import Base


class OwnershipHistory(Base):
    __tablename__ = "ownership_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    parcel_id = Column(UUID(as_uuid=True), ForeignKey("parcels.id"), nullable=False, index=True)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("owners.id"), nullable=False, index=True)
    title_id = Column(UUID(as_uuid=True), ForeignKey("titles.id"), nullable=True, index=True)
    ownership_share = Column(String, nullable=True)
    valid_from = Column(Date, nullable=False)
    valid_to = Column(Date, nullable=True)
    instrument_number = Column(String, nullable=True, index=True)
    change_reason = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    parcel = relationship("LandParcel")
    owner = relationship("Owner")
    title = relationship("TitleDeed")
