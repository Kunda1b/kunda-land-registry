import base64
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from services.backend import models, schemas
from services.backend.api.deps import RoleChecker
from services.backend.core.database import get_db
from services.backend.models.user_role import UserRole
from services.backend.services import trust_service

router = APIRouter()


@router.post("/verify", response_model=schemas.SignatureResponse)
def verify_signature(data: schemas.SignatureVerify):
    try:
        return trust_service.verify_signature(
            public_key_pem=data.public_key,
            signature_b64=data.signature,
            payload=data.payload,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Verification failed: {str(e)}")


@router.get(
    "/documents/{id}/hash",
    dependencies=[Depends(RoleChecker([UserRole.CLERK, UserRole.REGISTRAR, UserRole.AUDITOR, UserRole.ADMIN]))],
)
def get_document_hash(id: UUID, db: Session = Depends(get_db)):
    return trust_service.get_document_hash(document_id=id, db=db)


@router.post(
    "/documents/{id}/sign",
    dependencies=[Depends(RoleChecker([UserRole.REGISTRAR, UserRole.ADMIN]))],
)
def sign_document(id: UUID, signature_in: schemas.SignatureCreate, db: Session = Depends(get_db)):
    doc = db.query(models.Document).filter(models.Document.id == id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    db_signature = models.DigitalSignature(
        signature=base64.b64decode(signature_in.signature),
        public_key_fingerprint=signature_in.public_key_fingerprint,
        user_id="mock-user-id",
        document_id=id,
        payload_hash="mock-hash",
    )
    db.add(db_signature)
    db.commit()
    db.refresh(db_signature)
    return db_signature


@router.get("/{property_id}")
def get_property_trust_score(property_id: str, db: Session = Depends(get_db)):
    result = trust_service.compute_trust_score(property_id=property_id, db=db)
    if result is None:
        raise HTTPException(status_code=404, detail="Property not found")
    return result
