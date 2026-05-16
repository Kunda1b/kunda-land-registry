from typing import Callable, Dict, List, Any
import logging

_event_handlers: Dict[str, List[Callable]] = {}

def register(event: str, handler: Callable):
    _event_handlers.setdefault(event, []).append(handler)

def dispatch(event: str, payload: Any = None):
    for handler in _event_handlers.get(event, []):
        try:
            handler(payload)
        except Exception as e:
            logging.error(f"Event handler failed for {event}: {e}")

PROPERTY_REGISTERED = "property.registered"
TRANSFER_COMPLETED = "transfer.completed"
TITLE_CREATED = "title.created"
DISPUTE_CREATED = "dispute.created"
VERIFICATION_COMPLETED = "verification.completed"
CHARGE_REGISTERED = "charge.registered"
FRAUD_DETECTED = "fraud.detected"
