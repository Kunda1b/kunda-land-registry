from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from services.backend.models.document import DocumentType

from typing import Dict, Optional, List

class DocumentBase(BaseModel):
    type: DocumentType
    entity_id: UUID
    entity_type: str | None = None

class DocumentCreate(DocumentBase):
    file_url: str
    checksum: str
    original_name: str | None = None
    content_type: str | None = None
    size_bytes: int | None = None
    version: int = 1
    previous_version_id: Optional[UUID] = None

class Document(DocumentCreate):
    id: UUID
    ocr_text: Optional[str] = None
    ocr_metadata: Optional[Dict] = None
    is_verified: bool = True
    last_integrity_check: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class DocumentIntegrityResult(BaseModel):
    document_id: UUID
    is_valid: bool
    calculated_checksum: str
    stored_checksum: str
    last_checked: datetime
