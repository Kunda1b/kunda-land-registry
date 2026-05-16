from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional

class SignatureVerify(BaseModel):
    payload: str # Base64 encoded or raw string
    signature: str # Base64 encoded
    public_key: str # PEM format

class SignatureResponse(BaseModel):
    is_valid: bool
    payload_hash: str

class SignatureCreate(BaseModel):
    document_id: Optional[UUID] = None
    transaction_id: Optional[UUID] = None
    signature: str # Base64
    public_key_fingerprint: str
