from fastapi import APIRouter
from uuid import UUID

from services.backend.application.services import trust_service

router = APIRouter()


@router.post("/verify")
def verify_signature(data: dict):
    return trust_service.verify_signature(data.get("public_key"), data.get("signature"), data.get("payload"))


@router.get("/documents/{id}/hash")
def get_document_hash(id: UUID):
    return trust_service.get_document_hash(id)


@router.post("/documents/{id}/sign")
def sign_document(id: UUID, signature_in: dict):
    return trust_service.sign_document(id, signature_in)


@router.get("/{property_id}")
def get_trust_score(property_id: str):
    return trust_service.compute_trust_score(property_id)
