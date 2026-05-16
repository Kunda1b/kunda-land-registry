from sqlalchemy import Column, String, JSON, DateTime, UUID, Integer, ForeignKey
from sqlalchemy.sql import func
from services.backend.core.database import Base
import uuid

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    request_id = Column(String, index=True, nullable=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    user_id = Column(String, nullable=True) # ID of the user who performed the action
    actor_role = Column(String, nullable=True)
    method = Column(String, nullable=False)
    url = Column(String, nullable=False)
    client_ip = Column(String, nullable=False)
    user_agent = Column(String, nullable=True)
    device_id = Column(String, nullable=True)
    payload = Column(JSON, nullable=True)
    payload_hash = Column(String, nullable=True)
    old_values = Column(JSON, nullable=True)
    new_values = Column(JSON, nullable=True)
    signature_id = Column(UUID(as_uuid=True), ForeignKey("digital_signatures.id"), nullable=True)
    source = Column(String, nullable=True) # e.g., api, web-portal
    status_code = Column(Integer, nullable=False)
    duration_ms = Column(Integer, nullable=False)
