from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import List, Optional
from services.backend.models.user_role import DepartmentType

class DepartmentBase(BaseModel):
    name: str
    type: DepartmentType
    jurisdiction_code: Optional[str] = None

class DepartmentCreate(DepartmentBase):
    pass

class Department(DepartmentBase):
    id: UUID
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class InstitutionalSummary(BaseModel):
    department_name: str
    active_requests: int
    pending_approvals: int
    completed_today: int
    revenue_collected_gmd: float
