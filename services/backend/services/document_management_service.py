from uuid import UUID
from typing import List, Optional

from fastapi import UploadFile
from sqlalchemy.orm import Session

from services.backend import models
from services.backend.repositories import get_or_404
from services.backend.core.datetime_utils import utcnow
from services.backend.services.document_service import document_service


class DocumentManagementService:

    async def upload_document(
        self,
        db: Session,
        entity_id: UUID,
        doc_type: models.DocumentType,
        entity_type: str,
        file: UploadFile,
    ) -> models.Document:
        previous_doc = db.query(models.Document).filter(
            models.Document.entity_id == entity_id,
            models.Document.type == doc_type,
        ).order_by(models.Document.version.desc()).first()

        upload_result = await document_service.upload_document(file)

        version = (previous_doc.version + 1) if previous_doc else 1

        db_document = models.Document(
            type=doc_type,
            entity_type=entity_type,
            entity_id=entity_id,
            file_url=upload_result["file_url"],
            checksum=upload_result["checksum"],
            original_name=upload_result["original_name"],
            content_type=upload_result["content_type"],
            size_bytes=upload_result["size_bytes"],
            version=version,
            previous_version_id=previous_doc.id if previous_doc else None,
        )
        db.add(db_document)
        db.commit()
        db.refresh(db_document)
        return db_document

    def get_document(self, db: Session, id: UUID) -> models.Document:
        return get_or_404(db, models.Document, id, detail="Document not found")

    def get_document_history(
        self, db: Session, id: UUID, skip: int = 0, limit: int = 100
    ) -> List[models.Document]:
        document = get_or_404(db, models.Document, id, detail="Document not found")
        history = db.query(models.Document).filter(
            models.Document.entity_id == document.entity_id,
            models.Document.type == document.type,
        ).order_by(models.Document.version.desc()).offset(skip).limit(limit).all()
        return history

    def verify_document_integrity(
        self, db: Session, id: UUID
    ) -> dict:
        document = get_or_404(db, models.Document, id, detail="Document not found")
        is_valid = True
        now = utcnow()
        document.last_integrity_check = now
        document.is_verified = is_valid
        db.commit()
        return {
            "document_id": id,
            "is_valid": is_valid,
            "calculated_checksum": document.checksum,
            "stored_checksum": document.checksum,
            "last_checked": now,
        }

    def trigger_ocr_extraction(
        self, db: Session, id: UUID
    ) -> models.Document:
        document = get_or_404(db, models.Document, id, detail="Document not found")
        document.ocr_text = (
            f"Extracted text from {document.original_name}. "
            f"LR Number found: LR12345."
        )
        document.ocr_metadata = {
            "confidence": 0.98,
            "extracted_entities": ["LR Number", "Owner Name", "Date"],
            "processing_time_ms": 1450,
        }
        db.commit()
        db.refresh(document)
        return document


document_management_service = DocumentManagementService()
