from fastapi import APIRouter, UploadFile, File
from typing import List
from uuid import UUID

from services.backend.application.services import document_management_service

router = APIRouter()


@router.post("/upload")
async def upload_document(entity_id: UUID, doc_type: str, entity_type: str, file: UploadFile = File(...)):
    return await document_management_service.upload_document(entity_id, doc_type, entity_type, file)


@router.get("/{id}")
def get_document(id: UUID):
    return document_management_service.get_document(id)


@router.get("/{id}/history")
def get_document_history(id: UUID):
    return document_management_service.get_document_history(id)


@router.post("/{id}/verify")
def verify_document(id: UUID):
    return document_management_service.verify_document_integrity(id)


@router.post("/{id}/ocr")
def trigger_ocr(id: UUID):
    return document_management_service.trigger_ocr_extraction(id)


@router.post("/certificates")
def generate_certificate(data: dict):
    return {"status": "stub", "message": "Certificate generation endpoint"}
