from pydantic import BaseModel, HttpUrl, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import List, Optional

class WebhookSubscriptionBase(BaseModel):
    url: str
    events: List[str]

class WebhookSubscriptionCreate(WebhookSubscriptionBase):
    secret: str

class WebhookSubscription(WebhookSubscriptionBase):
    id: UUID
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
