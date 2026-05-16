from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import Dict, List, Literal, Optional
from services.backend.models.transaction import TransactionType, TransactionStatus, WorkflowState

class TransactionBase(BaseModel):
    type: TransactionType
    parcel_id: UUID
    parties: Dict[str, List[UUID]] # {"grantors": [], "grantees": []}
    escrow_amount: Optional[float] = Field(default=None, ge=0)
    transaction_value: Optional[float] = Field(default=None, ge=0)
    currency: str = Field(default="GMD", min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.upper()

    @model_validator(mode="after")
    def validate_parties(self):
        grantors = self.parties.get("grantors", [])
        grantees = self.parties.get("grantees", [])
        if not grantors:
            raise ValueError("At least one grantor is required")
        if not grantees:
            raise ValueError("At least one grantee is required")
        if set(grantors).intersection(set(grantees)):
            raise ValueError("Grantors and grantees must be different parties")
        return self

class TransactionCreate(TransactionBase):
    details: Optional[Dict] = None
    document_ids: Optional[List[UUID]] = None
    survey_plan_id: Optional[UUID] = None

class Transaction(TransactionBase):
    id: UUID
    status: TransactionStatus
    workflow_state: WorkflowState
    next_step: Optional[str] = None
    survey_plan_id: Optional[UUID] = None
    escrow_status: Optional[str] = None
    lawyer_id: Optional[UUID] = None
    legal_opinion: Optional[str] = None
    approved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class TransactionApprove(BaseModel):
    lawyer_id: UUID
    legal_opinion: str = Field(min_length=5)
    action: Literal["approve", "reject"] = "approve"

class TransactionUpdate(BaseModel):
    status: Optional[TransactionStatus] = None
    workflow_state: Optional[WorkflowState] = None
    next_step: Optional[str] = None
