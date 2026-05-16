from datetime import datetime
from typing import Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field, model_validator, ConfigDict

from services.backend.models.parcel import Region
from services.backend.models.verification import (
    AgentVerificationStatus,
    BoundaryDrawingStatus,
    FraudCaseStatus,
    FraudRiskLevel,
    VerificationPurpose,
    VerificationRequestStatus,
)
from services.backend.schemas.parcel import GeoJSONPolygon


class VerificationAgentBase(BaseModel):
    full_name: str = Field(min_length=1)
    agency_name: Optional[str] = None
    license_number: str = Field(min_length=3)
    national_id: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None


class VerificationAgentCreate(VerificationAgentBase):
    pass


class VerificationAgentDecision(BaseModel):
    status: AgentVerificationStatus
    verification_notes: Optional[str] = None
    verified_by: Optional[str] = None


class VerificationAgent(VerificationAgentBase):
    id: UUID
    status: AgentVerificationStatus
    verification_notes: Optional[str] = None
    verified_by: Optional[str] = None
    verified_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class AgentVerificationLookup(BaseModel):
    license_number: str
    status: AgentVerificationStatus
    full_name: str
    agency_name: Optional[str] = None
    verified_at: Optional[datetime] = None


class PropertyVerificationRequestBase(BaseModel):
    purpose: VerificationPurpose
    requester_name: str = Field(min_length=1)
    requester_contact: Optional[Dict[str, str]] = None
    agent_id: Optional[UUID] = None
    parcel_id: Optional[UUID] = None
    lr_number: Optional[str] = None
    physical_address: Optional[str] = None
    region: Optional[Region] = None
    jurisdiction_code: Optional[str] = None
    priority: int = Field(default=1, ge=1, le=3)
    coordinates: Optional[GeoJSONPolygon] = None
    notes: Optional[str] = None

    @model_validator(mode="after")
    def require_property_reference(self):
        if not any([self.parcel_id, self.lr_number, self.physical_address, self.coordinates]):
            raise ValueError(
                "Provide at least one property reference: parcel_id, lr_number, physical_address, or coordinates"
            )
        return self


class PropertyVerificationRequestCreate(PropertyVerificationRequestBase):
    pass


class PropertyVerificationRequest(BaseModel):
    id: UUID
    request_number: str
    purpose: VerificationPurpose
    status: VerificationRequestStatus
    priority: int
    requester_name: str
    requester_contact: Optional[Dict[str, str]] = None
    agent_id: Optional[UUID] = None
    parcel_id: Optional[UUID] = None
    lr_number: Optional[str] = None
    physical_address: Optional[str] = None
    region: Optional[Region] = None
    jurisdiction_code: Optional[str] = None
    coordinate_system: str
    has_coordinates: bool
    notes: Optional[str] = None
    review_notes: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PropertyVerificationRequestDetail(PropertyVerificationRequest):
    document_count: int = 0


class VerificationReviewUpdate(BaseModel):
    status: VerificationRequestStatus
    review_notes: Optional[str] = None
    reviewed_by: Optional[str] = None


class ParcelBoundaryDrawingCreate(BaseModel):
    parcel_id: Optional[UUID] = None
    verification_request_id: Optional[UUID] = None
    coordinates: GeoJSONPolygon
    coordinate_system: str = "EPSG:4326"
    drawn_by: Optional[str] = None
    source: str = "manual-drawing"
    status: BoundaryDrawingStatus = BoundaryDrawingStatus.DRAFT

    @model_validator(mode="after")
    def require_link(self):
        if not self.parcel_id and not self.verification_request_id:
            raise ValueError("parcel_id or verification_request_id is required")
        return self


class ParcelBoundaryDrawing(BaseModel):
    id: UUID
    parcel_id: Optional[UUID] = None
    verification_request_id: Optional[UUID] = None
    coordinate_system: str
    drawn_by: Optional[str] = None
    source: str
    status: BoundaryDrawingStatus
    validation_summary: Optional[Dict] = None
    has_boundary: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class VerificationScore(BaseModel):
    id: UUID
    verification_request_id: UUID
    score: int
    risk_level: FraudRiskLevel
    factors: list[Dict]
    fraud_signals: list[Dict]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VerificationScorePreview(BaseModel):
    score: int
    risk_level: FraudRiskLevel
    factors: list[Dict]
    fraud_signals: list[Dict]


class FraudDetectionCase(BaseModel):
    id: UUID
    verification_request_id: UUID
    risk_level: FraudRiskLevel
    status: FraudCaseStatus
    signals: list[Dict]
    score_impact: int
    notes: Optional[str] = None
    created_at: datetime
    reviewed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class FraudDetectionPreview(BaseModel):
    risk_level: FraudRiskLevel
    signals: list[Dict]
    score_impact: int
