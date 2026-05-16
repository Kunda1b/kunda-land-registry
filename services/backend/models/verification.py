import enum
import uuid

from geoalchemy2 import Geometry
from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, JSON, String, UUID, Boolean
from sqlalchemy.sql import func

from services.backend.core.database import Base


class AgentVerificationStatus(str, enum.Enum):
    PENDING = "Pending"
    VERIFIED = "Verified"
    REJECTED = "Rejected"
    SUSPENDED = "Suspended"


class VerificationPurpose(str, enum.Enum):
    OWNERSHIP_CHECK = "Ownership Check"
    BOUNDARY_CONFIRMATION = "Boundary Confirmation"
    DUE_DILIGENCE = "Due Diligence"
    COLLATERAL_REVIEW = "Collateral Review"
    TRANSFER_PRECHECK = "Transfer Precheck"


class VerificationRequestStatus(str, enum.Enum):
    SUBMITTED = "Submitted"
    IN_REVIEW = "In Review"
    NEEDS_INFORMATION = "Needs Information"
    APPROVED = "Approved"
    REJECTED = "Rejected"


class BoundaryDrawingStatus(str, enum.Enum):
    DRAFT = "Draft"
    SUBMITTED = "Submitted"
    ACCEPTED = "Accepted"
    REJECTED = "Rejected"


class FraudRiskLevel(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class FraudCaseStatus(str, enum.Enum):
    OPEN = "Open"
    ESCALATED = "Escalated"
    DISMISSED = "Dismissed"
    RESOLVED = "Resolved"


class VerificationAgent(Base):
    __tablename__ = "verification_agents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name = Column(String, nullable=False)
    agency_name = Column(String, nullable=True)
    license_number = Column(String, unique=True, index=True, nullable=False)
    national_id = Column(String, nullable=True, index=True)
    phone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    status = Column(
        Enum(AgentVerificationStatus),
        default=AgentVerificationStatus.PENDING,
        nullable=False,
        index=True,
    )
    verification_notes = Column(String, nullable=True)
    verified_by = Column(String, nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class PropertyVerificationRequest(Base):
    __tablename__ = "property_verification_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    request_number = Column(String, unique=True, index=True, nullable=False)
    purpose = Column(Enum(VerificationPurpose), nullable=False)
    status = Column(
        Enum(VerificationRequestStatus),
        default=VerificationRequestStatus.SUBMITTED,
        nullable=False,
        index=True,
    )
    priority = Column(Integer, default=1, nullable=False)
    requester_name = Column(String, nullable=False)
    requester_contact = Column(JSON, nullable=True)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("verification_agents.id"), nullable=True)
    parcel_id = Column(UUID(as_uuid=True), ForeignKey("parcels.id"), nullable=True)
    lr_number = Column(String, index=True, nullable=True)
    physical_address = Column(String, nullable=True)
    region = Column(String, nullable=True)
    jurisdiction_code = Column(String, nullable=True, index=True)
    requested_boundary = Column(Geometry(geometry_type="POLYGON", srid=4326), nullable=True)
    coordinate_system = Column(String, default="EPSG:4326", nullable=False)
    notes = Column(String, nullable=True)
    review_notes = Column(String, nullable=True)
    reviewed_by = Column(String, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    @property
    def has_coordinates(self) -> bool:
        return self.requested_boundary is not None


class ParcelBoundaryDrawing(Base):
    __tablename__ = "parcel_boundary_drawings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    parcel_id = Column(UUID(as_uuid=True), ForeignKey("parcels.id"), nullable=True, index=True)
    verification_request_id = Column(
        UUID(as_uuid=True),
        ForeignKey("property_verification_requests.id"),
        nullable=True,
        index=True,
    )
    boundary = Column(Geometry(geometry_type="POLYGON", srid=4326), nullable=False)
    coordinate_system = Column(String, default="EPSG:4326", nullable=False)
    drawn_by = Column(String, nullable=True)
    source = Column(String, default="manual-drawing", nullable=False)
    status = Column(
        Enum(BoundaryDrawingStatus),
        default=BoundaryDrawingStatus.DRAFT,
        nullable=False,
        index=True,
    )
    validation_summary = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    @property
    def has_boundary(self) -> bool:
        return self.boundary is not None


class VerificationScore(Base):
    __tablename__ = "verification_scores"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    verification_request_id = Column(
        UUID(as_uuid=True),
        ForeignKey("property_verification_requests.id"),
        nullable=False,
        index=True,
    )
    score = Column(Integer, nullable=False)
    risk_level = Column(Enum(FraudRiskLevel), nullable=False, index=True)
    factors = Column(JSON, nullable=False)
    fraud_signals = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class FraudDetectionCase(Base):
    __tablename__ = "fraud_detection_cases"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    verification_request_id = Column(
        UUID(as_uuid=True),
        ForeignKey("property_verification_requests.id"),
        nullable=False,
        index=True,
    )
    risk_level = Column(Enum(FraudRiskLevel), nullable=False, index=True)
    status = Column(
        Enum(FraudCaseStatus),
        default=FraudCaseStatus.OPEN,
        nullable=False,
        index=True,
    )
    signals = Column(JSON, nullable=False)
    score_impact = Column(Integer, nullable=False, default=0)
    notes = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    reviewed_at = Column(DateTime(timezone=True), nullable=True)


class FieldInspection(Base):
    __tablename__ = "field_inspections"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    verification_request_id = Column(
        UUID(as_uuid=True),
        ForeignKey("property_verification_requests.id"),
        nullable=False,
        index=True,
    )
    inspector_id = Column(String, nullable=False, index=True) # Agent or Lawyer ID
    inspection_date = Column(DateTime(timezone=True), server_default=func.now())
    
    # GPS-Tagged Location
    location = Column(Geometry(geometry_type="POINT", srid=4326), nullable=False)
    accuracy_meters = Column(Integer, nullable=True)
    
    # Findings
    notes = Column(String, nullable=True)
    photo_urls = Column(JSON, nullable=True) # List of URLs from Document Vault
    is_occupied = Column(Boolean, default=False)
    has_structure = Column(Boolean, default=False)
    
    # Verification & Signature
    signature_id = Column(UUID(as_uuid=True), ForeignKey("digital_signatures.id"), nullable=True)
    sync_id = Column(String, nullable=True, index=True) # For offline sync tracking
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
