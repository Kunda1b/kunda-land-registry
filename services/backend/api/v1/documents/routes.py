from uuid import UUID
from typing import List

from fastapi import APIRouter, Depends, Query, UploadFile, File
from sqlalchemy.orm import Session

from services.backend import schemas, models
from services.backend.core.database import get_db
from services.backend.services.document_management_service import document_management_service

router = APIRouter()


@router.post("/upload", response_model=schemas.Document)
async def upload_document(
    entity_id: UUID,
    doc_type: models.DocumentType,
    entity_type: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    return await document_management_service.upload_document(
        db, entity_id, doc_type, entity_type, file
    )


@router.get("/{id}", response_model=schemas.Document)
def get_document(id: UUID, db: Session = Depends(get_db)):
    return document_management_service.get_document(db, id)


@router.get("/{id}/history", response_model=List[schemas.Document])
def get_document_history(
    id: UUID,
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return document_management_service.get_document_history(db, id, skip=skip, limit=limit)


@router.post("/{id}/verify", response_model=schemas.DocumentIntegrityResult)
def verify_document_integrity(id: UUID, db: Session = Depends(get_db)):
    return document_management_service.verify_document_integrity(db, id)


@router.post("/{id}/ocr", response_model=schemas.Document)
def trigger_ocr_extraction(id: UUID, db: Session = Depends(get_db)):
    return document_management_service.trigger_ocr_extraction(db, id)
