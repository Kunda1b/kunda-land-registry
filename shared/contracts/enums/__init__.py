from enum import Enum


class TitleStatus(str, Enum):
    ACTIVE = "Active"
    CANCELLED = "Cancelled"
    PENDING = "Pending"
    RESTRICTED = "Restricted"


class InterestType(str, Enum):
    FREEHOLD = "Freehold"
    LEASEHOLD = "Leasehold"


class TransactionType(str, Enum):
    TRANSFER = "Transfer"
    MORTGAGE = "Mortgage"
    LEASE = "Lease"
    SUBDIVISION = "Subdivision"
    CONSOLIDATION = "Consolidation"


class WorkflowState(str, Enum):
    DRAFT = "Draft"
    ESCROW_PENDING = "Escrow Pending"
    ESCROW_FUNDED = "Escrow Funded"
    SURVEY_PENDING = "Survey Pending"
    SURVEY_VERIFIED = "Survey Verified"
    LEGAL_REVIEW = "Legal Review"
    REGISTRAR_PENDING = "Registrar Pending"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"


class FraudRiskLevel(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class NotificationChannel(str, Enum):
    WEBHOOK = "webhook"
    EMAIL = "email"
    SMS = "sms"
