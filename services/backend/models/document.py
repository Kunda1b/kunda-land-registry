from sqlalchemy import Column, String, Enum, UUID, DateTime, Integer, ForeignKey, JSON, Boolean
from sqlalchemy.sql import func
from services.backend.core.database import Base
import uuid
import enum

class DocumentType(str, enum.Enum):
    SURVEY_PLAN = "Survey Plan"
    DEED = "Deed"
    LEASE = "Lease"
    ALLOCATION_LETTER = "Allocation Letter"
    COURT_RECORD = "Court Record"
    APPROVAL_LETTER = "Approval Letter"
    ID_COPY = "ID Copy"

class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type = Column(Enum(DocumentType), nullable=False, index=True)
    entity_type = Column(String, nullable=True, index=True) # e.g., "parcel", "transaction"
    entity_id = Column(UUID(as_uuid=True), nullable=False) # Polymorphic link
    
    file_url = Column(String, nullable=False)
    checksum = Column(String, nullable=False) # SHA-256 content hash
    original_name = Column(String, nullable=True)
    content_type = Column(String, nullable=True)
    size_bytes = Column(Integer, nullable=True)
    
    # v2.2: Document Vault Features
    version = Column(Integer, default=1)
    previous_version_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=True)
    
    # OCR & Data Extraction
    ocr_text = Column(String, nullable=True)
    ocr_metadata = Column(JSON, nullable=True)
    
    # Tamper Detection
    is_verified = Column(Boolean, default=True)
    last_integrity_check = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
