from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime

class ErrorResponse(BaseModel):
    error_code: str
    message: str
    request_id: Optional[str] = None
    details: Optional[Any] = None

class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    timestamp: datetime

class PaginatedResponse(BaseModel):
    items: list
    total: int
    skip: int
    limit: int
