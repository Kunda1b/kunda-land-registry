import enum
import uuid

from sqlalchemy import Boolean, Column, Date, DateTime, Enum, Float, ForeignKey, JSON, String, UUID, Integer
from sqlalchemy.sql import func

from services.backend.core.database import Base


class Lender(Base):
    __tablename__ = "lenders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False, index=True)
    license_number = Column(String, unique=True, index=True, nullable=False)
    lender_type = Column(String, default="Commercial Bank") # Bank, Microfinance, Private
    contact_email = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class LandChargeType(str, enum.Enum):
    MORTGAGE = "Mortgage"
    CAVEAT = "Caveat"
    LIEN = "Lien"
    RESTRICTION = "Restriction"
    EASEMENT = "Easement"
    COURT_ORDER = "Court Order"


class LandChargeStatus(str, enum.Enum):
    ACTIVE = "Active"
    DISCHARGED = "Discharged"
    EXPIRED = "Expired"
    CANCELLED = "Cancelled"


class OfficialDocumentType(str, enum.Enum):
    TITLE_REGISTER = "Title Register"
    TITLE_PLAN = "Title Plan"
    DEED_COPY = "Deed Copy"
    CHARGE_REGISTER = "Charge Register"
    OWNERSHIP_HISTORY = "Ownership History"


class OfficialDocumentOrderStatus(str, enum.Enum):
    REQUESTED = "Requested"
    READY = "Ready"
    FULFILLED = "Fulfilled"
    CANCELLED = "Cancelled"


class NotificationChannel(str, enum.Enum):
    WEBHOOK = "Webhook"
    EMAIL = "Email"


class LandCharge(Base):
    __tablename__ = "land_charges"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    parcel_id = Column(UUID(as_uuid=True), ForeignKey("parcels.id"), nullable=False, index=True)
    title_id = Column(UUID(as_uuid=True), ForeignKey("titles.id"), nullable=True, index=True)
    lender_id = Column(UUID(as_uuid=True), ForeignKey("lenders.id"), nullable=True, index=True)
    charge_number = Column(String, unique=True, index=True, nullable=False)
    charge_type = Column(Enum(LandChargeType), nullable=False, index=True)
    status = Column(Enum(LandChargeStatus), default=LandChargeStatus.ACTIVE, nullable=False, index=True)
    creditor_name = Column(String, nullable=True, index=True)
    debtor_name = Column(String, nullable=True, index=True)
    amount = Column(Float, nullable=True)
    currency = Column(String, default="GMD", nullable=False)
    registration_date = Column(Date, nullable=False)
    expiry_date = Column(Date, nullable=True)
    priority_notice = Column(String, nullable=True)
    notes = Column(String, nullable=True)
    
    # v2.2: Bank Verification
    is_bank_verified = Column(Boolean, default=False)
    bank_reference = Column(String, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class OfficialDocumentOrder(Base):
    __tablename__ = "official_document_orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_number = Column(String, unique=True, index=True, nullable=False)
    document_type = Column(Enum(OfficialDocumentType), nullable=False, index=True)
    parcel_id = Column(UUID(as_uuid=True), ForeignKey("parcels.id"), nullable=True, index=True)
    title_id = Column(UUID(as_uuid=True), ForeignKey("titles.id"), nullable=True, index=True)
    requester_name = Column(String, nullable=False)
    requester_contact = Column(JSON, nullable=True)
    status = Column(
        Enum(OfficialDocumentOrderStatus),
        default=OfficialDocumentOrderStatus.REQUESTED,
        nullable=False,
        index=True,
    )
    fee_amount = Column(Float, default=0, nullable=False)
    currency = Column(String, default="GMD", nullable=False)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=True)
    access_url = Column(String, nullable=True)
    access_expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class RegistryNotificationSubscription(Base):
    __tablename__ = "registry_notification_subscriptions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subscriber_name = Column(String, nullable=False)
    channel = Column(Enum(NotificationChannel), nullable=False)
    target_url = Column(String, nullable=True)
    email = Column(String, nullable=True)
    secret = Column(String, nullable=True)
    events = Column(JSON, nullable=False)
    parcel_id = Column(UUID(as_uuid=True), ForeignKey("parcels.id"), nullable=True, index=True)
    title_id = Column(UUID(as_uuid=True), ForeignKey("titles.id"), nullable=True, index=True)
    lr_number = Column(String, nullable=True, index=True)
    description_query = Column(String, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
