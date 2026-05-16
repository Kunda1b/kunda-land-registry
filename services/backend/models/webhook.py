from sqlalchemy import Column, String, JSON, DateTime, UUID, Boolean
from sqlalchemy.sql import func
from services.backend.core.database import Base
import uuid

class WebhookSubscription(Base):
    __tablename__ = "webhook_subscriptions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    url = Column(String, nullable=False)
    events = Column(JSON, nullable=False) # List of event names: ["transaction.approved", ...]
    secret = Column(String, nullable=False) # For signature verification by the receiver
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
