from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4


@dataclass
class Event:
    event_id: str
    event_type: str
    source: str
    timestamp: datetime
    data: Any
    correlation_id: Optional[str] = None


# Registry events
PROPERTY_REGISTERED = "property.registered"
TITLE_CREATED = "title.created"
OWNERSHIP_TRANSFERRED = "ownership.transferred"
CHARGE_REGISTERED = "charge.registered"
CHARGE_DISCHARGED = "charge.discharged"

# Verification events
VERIFICATION_REQUESTED = "verification.requested"
VERIFICATION_COMPLETED = "verification.completed"
FRAUD_DETECTED = "fraud.detected"

# Transfer events
TRANSFER_INITIATED = "transfer.initiated"
TRANSFER_APPROVED = "transfer.approved"
TRANSFER_COMPLETED = "transfer.completed"

# Document events
DOCUMENT_UPLOADED = "document.uploaded"
DOCUMENT_VERIFIED = "document.verified"
