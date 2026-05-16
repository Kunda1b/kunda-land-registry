from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict

from services.backend.models.verification import FraudCaseStatus, FraudRiskLevel


class WatchlistAddRequest(BaseModel):
    parcel_id: UUID
    notes: Optional[str] = None


class WatchlistEntry(BaseModel):
    id: int
    parcel_id: UUID
    lr_number: str
    physical_address: Optional[str] = None
    region: Optional[str] = None
    notes: Optional[str] = None
    added_at: datetime


class FraudAlert(BaseModel):
    id: int
    watchlist_entry_id: int
    parcel_id: UUID
    lr_number: str
    alert_type: str
    severity: str
    message: str
    created_at: datetime


class FraudCheckRequest(BaseModel):
    lr_number: Optional[str] = None
    parcel_id: Optional[UUID] = None


class FraudCheckResult(BaseModel):
    risk_level: FraudRiskLevel
    signals: List[Dict]
    score_impact: int
    summary: str


class FraudCaseReview(BaseModel):
    status: FraudCaseStatus
    notes: Optional[str] = None


class FraudCaseDetail(BaseModel):
    id: UUID
    verification_request_id: UUID
    risk_level: FraudRiskLevel
    status: FraudCaseStatus
    signals: List[Dict]
    score_impact: int
    notes: Optional[str] = None
    created_at: datetime
    reviewed_at: Optional[datetime] = None
    request_number: Optional[str] = None
    lr_number: Optional[str] = None
    requester_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class FraudStats(BaseModel):
    total_cases: int
    by_risk_level: Dict[str, int]
    by_status: Dict[str, int]
    open_count: int
    closed_count: int
    escalated_count: int
    dismissed_count: int
    resolved_count: int
