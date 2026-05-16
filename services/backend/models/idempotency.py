from sqlalchemy import Column, String, DateTime, JSON, Integer
from sqlalchemy.sql import func
from services.backend.core.database import Base

class IdempotencyRecord(Base):
    __tablename__ = "idempotency_keys"

    idempotency_key = Column(String, primary_key=True)
    user_id = Column(String, primary_key=True) # Scoped to user
    request_hash = Column(String, nullable=False)
    response_code = Column(Integer, nullable=False)
    response_body = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
