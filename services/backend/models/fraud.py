from sqlalchemy import Column, String, UUID, ForeignKey, DateTime, JSON
from sqlalchemy.sql import func
from services.backend.core.database import Base
import uuid

class WatchlistEntry(Base):
    """Represents a property being watched by a user for any activity."""
    __tablename__ = "watchlist_entries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(String, index=True, nullable=False)
    parcel_id = Column(UUID(as_uuid=True), ForeignKey("parcels.id"), nullable=False)
    notes = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class PropertyAlert(Base):
    """Alerts generated for properties on a user's watchlist."""
    __tablename__ = "property_alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    watchlist_entry_id = Column(UUID(as_uuid=True), ForeignKey("watchlist_entries.id"), nullable=False)
    alert_type = Column(String, nullable=False) # e.g., "active_verification_request", "pending_transaction"
    severity = Column(String, nullable=False) # low, medium, high, critical
    message = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    is_read = Column(Boolean, default=False)

from sqlalchemy import Boolean # Added to imports
