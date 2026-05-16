from typing import Optional

from pydantic import BaseModel


class ChargeDischarge(BaseModel):
    notes: Optional[str] = None


class ChargePriorityCreate(BaseModel):
    priority_notice: str
