import base64
from uuid import UUID

from cryptography.hazmat.primitives import serialization
from sqlalchemy.orm import Session

from services.backend import models
from services.backend.repositories import get_or_404
from services.backend.services.signature_service import SignatureService
from services.backend.services.verification_scoring import build_verification_context, score_verification_context


def verify_signature(public_key_pem: str, signature_b64: str, payload: str) -> dict:
    public_key = serialization.load_pem_public_key(public_key_pem.encode())
    signature_bytes = base64.b64decode(signature_b64)
    payload_bytes = payload.encode()

    is_valid = SignatureService.verify_signature(public_key, signature_bytes, payload_bytes)
    payload_hash = SignatureService.get_payload_hash(payload_bytes)

    return {"is_valid": is_valid, "payload_hash": payload_hash}


def get_document_hash(document_id: UUID, db: Session) -> dict:
    doc = get_or_404(db, models.Document, document_id, detail="Document not found")
    mock_content = f"Document content for {document_id}".encode()
    return {"hash": SignatureService.get_payload_hash(mock_content)}


def compute_trust_score(property_id: str, db: Session) -> dict:
    query = db.query(models.LandParcel)
    try:
        uuid_val = UUID(property_id)
        parcel = query.filter(models.LandParcel.id == uuid_val).first()
    except ValueError:
        parcel = query.filter(models.LandParcel.lr_number == property_id.upper()).first()

    if not parcel:
        return None

    mock_request = models.PropertyVerificationRequest(
        parcel_id=parcel.id,
        lr_number=parcel.lr_number,
        purpose=models.VerificationPurpose.DUE_DILIGENCE,
        requester_name="Trust API",
    )

    context = build_verification_context(db, mock_request)
    scoring = score_verification_context(context)

    return {
        "lr_number": parcel.lr_number,
        "trust_score": scoring["score"],
        "risk_level": scoring["risk_level"],
        "verification_status": "High Trust" if scoring["score"] > 80 else "Manual Review Required",
        "is_disputed": parcel.is_disputed,
        "fraud_signals_detected": len(scoring["fraud_signals"]),
        "factors": scoring["factors"],
    }
