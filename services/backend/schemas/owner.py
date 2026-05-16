from pydantic import BaseModel, ConfigDict
from uuid import UUID
from typing import Optional, Dict
from services.backend.models.owner import OwnerType, IDType

class OwnerBase(BaseModel):
    name: str
    owner_type: OwnerType

class OwnerCreate(OwnerBase):
    id_type: IDType
    id_number: str
    contact_info: Optional[Dict] = None

class Owner(OwnerCreate):
    id: UUID

    model_config = ConfigDict(from_attributes=True)
