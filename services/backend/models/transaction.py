from sqlalchemy import Column, String, Enum, UUID, ForeignKey, JSON, DateTime, Integer, Float
from sqlalchemy.sql import func
from services.backend.core.database import Base
import uuid
import enum

class TransactionType(str, enum.Enum):
    """Types of land transactions supported by the registry."""
    TRANSFER = "Transfer"
    MORTGAGE = "Mortgage"
    LEASE = "Lease"
    SUBDIVISION = "Subdivision"
    CONSOLIDATION = "Consolidation"

class TransactionStatus(str, enum.Enum):
    """High-level lifecycle status for a transaction record."""
    PENDING = "Pending"
    APPROVED = "Approved"
    REGISTERED = "Registered"
    REJECTED = "Rejected"

class WorkflowState(str, enum.Enum):
    """Detailed workflow steps for transfer transactions including escrow stages."""
    DRAFT = "Draft"
    ESCROW_PENDING = "Escrow Pending"
    ESCROW_FUNDED = "Escrow Funded"
    SURVEY_PENDING = "Survey Pending"
    SURVEY_VERIFIED = "Survey Verified"
    LEGAL_REVIEW = "Legal Review"
    REGISTRAR_PENDING = "Registrar Pending"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"

class Transaction(Base):
    """Represents a land transaction (transfer, mortgage, lease, subdivision, consolidation).
    
    Supports a multi-step workflow with escrow, survey, legal review, and registrar
    approval stages. Tracks parties, values, and SLA deadlines.
    """
    __tablename__ = "transactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type = Column(Enum(TransactionType), nullable=False)
    status = Column(Enum(TransactionStatus), default=TransactionStatus.PENDING, index=True)
    workflow_state = Column(Enum(WorkflowState), default=WorkflowState.DRAFT, index=True)
    next_step = Column(String, nullable=True)
    parties = Column(JSON, nullable=False) # {grantors: [], grantees: []}
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # v2.2: Ownership Transfer & Escrow System
    escrow_amount = Column(Float, nullable=True)
    transaction_value = Column(Float, nullable=True) # Official sale price for analytics
    currency = Column(String, default="GMD")
    escrow_status = Column(String, default="None") # None, Pending, Funded, Released, Refunded
    lawyer_id = Column(UUID(as_uuid=True), nullable=True)
    legal_opinion = Column(String, nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    
    # v2.1: SLA and Workflow Management
    due_at = Column(DateTime(timezone=True), nullable=True)
    escalated_at = Column(DateTime(timezone=True), nullable=True)
    priority = Column(Integer, default=1) # 1: Normal, 2: High, 3: Urgent
    
    parcel_id = Column(UUID(as_uuid=True), ForeignKey("parcels.id"), nullable=False)
    survey_plan_id = Column(UUID(as_uuid=True), ForeignKey("survey_plans.id"), nullable=True)
    
    # v1.2: Immutable Audit Trail
    record_hash = Column(String, nullable=True, index=True)
