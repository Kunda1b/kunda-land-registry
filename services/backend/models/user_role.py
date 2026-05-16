from enum import Enum

class UserRole(str, Enum):
    PUBLIC = "Public"
    SURVEYOR = "Surveyor"
    CLERK = "Clerk"
    REGISTRAR = "Registrar"
    MINISTRY_OFFICIAL = "Ministry Official"
    COUNCIL_MEMBER = "Council Member"
    AUDITOR = "Auditor"
    ADMIN = "Admin"

class DepartmentType(str, Enum):
    MINISTRY_OF_LANDS = "Ministry of Lands"
    SURVEY_DEPARTMENT = "Survey Department"
    MUNICIPAL_COUNCIL = "Municipal Council"
    PHYSICAL_PLANNING = "Physical Planning"
    JUDICIARY = "Judiciary"

from sqlalchemy import Column, String, Enum as SQLEnum, UUID, Boolean, DateTime
from sqlalchemy.sql import func
from services.backend.core.database import Base
import uuid

class Department(Base):
    __tablename__ = "departments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False, index=True)
    type = Column(SQLEnum(DepartmentType), nullable=False)
    jurisdiction_code = Column(String, nullable=True) # e.g., BCC, KMC, WCR
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
