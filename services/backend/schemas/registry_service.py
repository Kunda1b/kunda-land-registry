from datetime import date, datetime
from typing import Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, model_validator, ConfigDict

from services.backend.models.parcel import LandUse, Region
from services.backend.models.registry_service import (
    LandChargeStatus,
    LandChargeType,
    NotificationChannel,
    OfficialDocumentOrderStatus,
    OfficialDocumentType,
)
from services.backend.models.title import InterestType


class RegistryParcelSummary(BaseModel):
    id: UUID
    lr_number: str
    physical_address: str
    region: Region
    land_use: LandUse
    area_sqm: float
    jurisdiction_code: Optional[str] = None


class RegistryTitleSummary(BaseModel):
    id: UUID
    title_number: str
    interest_type: InterestType
    registration_date: date
    expiry_date: Optional[date] = None
    title_version: int


class RegistryOwnerSummary(BaseModel):
    id: UUID
    name: str
    owner_type: str
    ownership_share: Optional[str] = None
    valid_from: Optional[date] = None


class PropertyTitleLookup(BaseModel):
    parcel: RegistryParcelSummary
    titles: List[RegistryTitleSummary]
    current_owners: List[RegistryOwnerSummary]
    active_charge_count: int
    official_documents_available: List[OfficialDocumentType]


class PropertyDescriptionSearchResult(BaseModel):
    parcel: RegistryParcelSummary
    titles: List[RegistryTitleSummary]
    match_type: str
    match_text: str


class OwnershipVerificationRequest(BaseModel):
    owner_name: Optional[str] = None
    owner_id_number: Optional[str] = None
    title_number: Optional[str] = None
    lr_number: Optional[str] = None
    parcel_id: Optional[UUID] = None

    @model_validator(mode="after")
    def require_owner_and_property(self):
        if not self.owner_name and not self.owner_id_number:
            raise ValueError("owner_name or owner_id_number is required")
        if not any([self.title_number, self.lr_number, self.parcel_id]):
            raise ValueError("title_number, lr_number, or parcel_id is required")
        return self


class OwnershipVerificationResponse(BaseModel):
    verified: bool
    confidence: float
    parcel: Optional[RegistryParcelSummary] = None
    title: Optional[RegistryTitleSummary] = None
    matched_owners: List[RegistryOwnerSummary]
    evidence: List[str]


class LenderBase(BaseModel):
    name: str
    license_number: str
    lender_type: str = "Commercial Bank"
    contact_email: Optional[str] = None

class LenderCreate(LenderBase):
    pass

class Lender(LenderBase):
    id: UUID
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class LandChargeBase(BaseModel):
    parcel_id: UUID
    title_id: Optional[UUID] = None
    lender_id: Optional[UUID] = None
    charge_type: LandChargeType
    status: LandChargeStatus = LandChargeStatus.ACTIVE
    creditor_name: Optional[str] = None
    debtor_name: Optional[str] = None
    amount: Optional[float] = None
    currency: str = "GMD"
    registration_date: date
    expiry_date: Optional[date] = None
    priority_notice: Optional[str] = None
    notes: Optional[str] = None
    is_bank_verified: bool = False
    bank_reference: Optional[str] = None


class LandChargeCreate(LandChargeBase):
    charge_number: Optional[str] = None


class LandCharge(LandChargeBase):
    id: UUID
    charge_number: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class OfficialDocumentOrderCreate(BaseModel):
    document_type: OfficialDocumentType
    requester_name: str = Field(min_length=1)
    requester_contact: Optional[Dict[str, str]] = None
    title_number: Optional[str] = None
    lr_number: Optional[str] = None
    parcel_id: Optional[UUID] = None
    title_id: Optional[UUID] = None

    @model_validator(mode="after")
    def require_target(self):
        if not any([self.title_number, self.lr_number, self.parcel_id, self.title_id]):
            raise ValueError("title_number, lr_number, parcel_id, or title_id is required")
        return self


class OfficialDocumentOrder(BaseModel):
    id: UUID
    order_number: str
    document_type: OfficialDocumentType
    parcel_id: Optional[UUID] = None
    title_id: Optional[UUID] = None
    requester_name: str
    requester_contact: Optional[Dict[str, str]] = None
    status: OfficialDocumentOrderStatus
    fee_amount: float
    currency: str
    document_id: Optional[UUID] = None
    access_url: Optional[str] = None
    access_expires_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class RegistryNotificationSubscriptionCreate(BaseModel):
    subscriber_name: str = Field(min_length=1)
    channel: NotificationChannel
    events: List[str] = Field(min_length=1)
    target_url: Optional[str] = None
    email: Optional[str] = None
    secret: Optional[str] = None
    title_number: Optional[str] = None
    lr_number: Optional[str] = None
    parcel_id: Optional[UUID] = None
    title_id: Optional[UUID] = None
    description_query: Optional[str] = None

    @model_validator(mode="after")
    def validate_channel_and_scope(self):
        if self.channel == NotificationChannel.WEBHOOK and not self.target_url:
            raise ValueError("target_url is required for webhook notifications")
        if self.channel == NotificationChannel.EMAIL and not self.email:
            raise ValueError("email is required for email notifications")
        if not any([self.title_number, self.lr_number, self.parcel_id, self.title_id, self.description_query]):
            raise ValueError("At least one property watch scope is required")
        return self


class RegistryNotificationSubscription(BaseModel):
    id: UUID
    subscriber_name: str
    channel: NotificationChannel
    target_url: Optional[str] = None
    email: Optional[str] = None
    events: List[str]
    parcel_id: Optional[UUID] = None
    title_id: Optional[UUID] = None
    lr_number: Optional[str] = None
    description_query: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class RegistryNotificationTestEvent(BaseModel):
    event: str
    matched_subscription_count: int
    payload: Dict
