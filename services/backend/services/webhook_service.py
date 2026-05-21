import hashlib
import hmac
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict

import httpx

from shared.events import dispatch as dispatch_event_bus
from services.backend.core.database import SessionLocal
from services.backend.models.webhook import WebhookSubscription


class WebhookService:
    """Dispatches webhook events to subscribed endpoints with HMAC signatures.
    
    Queries active subscriptions matching the event name and sends signed
    payloads via HTTP POST. Uses httpx with a 5-second timeout.
    """

    @staticmethod
    def dispatch_event(event_name: str, payload: Dict[str, Any], request_id: str = None) -> None:
        with SessionLocal() as db:
            subscriptions = db.query(WebhookSubscription).filter(
                WebhookSubscription.is_active == True,
                WebhookSubscription.events.contains([event_name]),
            ).all()

            for sub in subscriptions:
                WebhookService._send_webhook(sub.url, sub.secret, event_name, payload, request_id)

        dispatch_event_bus(event_name, payload)

    @staticmethod
    def _send_webhook(url: str, secret: str, event: str, payload: Dict[str, Any], request_id: str = None) -> None:
        try:
            timestamp = datetime.now(timezone.utc)
            nonce = str(uuid.uuid4())
            body_dict = {
                "event": event,
                "timestamp": timestamp.isoformat(),
                "nonce": nonce,
                "payload": payload,
            }
            if request_id:
                body_dict["request_id"] = request_id

            body = json.dumps(body_dict)

            signature = hmac.new(
                secret.encode(),
                body.encode(),
                hashlib.sha256,
            ).hexdigest()

            headers = {
                "Content-Type": "application/json",
                "X-LandRegistry-Signature": signature,
                "X-LandRegistry-Event": event,
            }
            if request_id:
                headers["X-Request-ID"] = request_id

            with httpx.Client(timeout=5.0) as client:
                response = client.post(url, content=body, headers=headers)
                response.raise_for_status()
        except Exception as e:
            logging.error(f"Failed to send webhook to {url}: {e}")
