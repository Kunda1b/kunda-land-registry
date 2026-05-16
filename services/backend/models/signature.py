from sqlalchemy import Column, String, DateTime, UUID, ForeignKey, LargeBinary
from sqlalchemy.sql import func
from services.backend.core.database import Base
import uuid

class DigitalSignature(Base):
    __tablename__ = "digital_signatures"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    signature = Column(LargeBinary, nullable=False)
    public_key_fingerprint = Column(String, nullable=False)
    algorithm = Column(String, default="RSA-PSS-SHA256")
    signed_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Linked to the actor who signed it
    user_id = Column(String, nullable=False)
    
    # References
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=True)
    transaction_id = Column(UUID(as_uuid=True), ForeignKey("transactions.id"), nullable=True)
    field_inspection_id = Column(UUID(as_uuid=True), nullable=True) # Late-bind or use FK if defined
    payload_hash = Column(String, nullable=False) # SHA-256 hash of the signed content
