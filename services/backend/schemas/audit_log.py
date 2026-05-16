from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import Optional, Any, Dict

class AuditLogBase(BaseModel):
    method: str
    url: str
    client_ip: str
    device_id: Optional[str] = None
    source: Optional[str] = None
    status_code: int
    duration_ms: int

class AuditLog(AuditLogBase):
    id: UUID
    timestamp: datetime
    request_id: Optional[str] = None
    user_id: Optional[str] = None
    actor_role: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None
    payload_hash: Optional[str] = None
    old_values: Optional[Dict[str, Any]] = None
    new_values: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)
