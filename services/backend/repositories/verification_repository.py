from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from services.backend import models
from services.backend.repositories import BaseRepository, get_or_404


class VerificationRepository(BaseRepository[models.PropertyVerificationRequest]):
    def __init__(self, db: Session):
        super().__init__(models.PropertyVerificationRequest, db)

    def get_by_request_number(
        self, request_number: str
    ) -> Optional[models.PropertyVerificationRequest]:
        return (
            self.db.query(self.model)
            .filter(self.model.request_number == request_number)
            .first()
        )

    def list_requests(
        self,
        status: Optional[models.VerificationRequestStatus] = None,
        lr_number: Optional[str] = None,
        agent_id: Optional[UUID] = None,
    ) -> List[models.PropertyVerificationRequest]:
        query = self.db.query(self.model)
        if status is not None:
            query = query.filter(self.model.status == status)
        if lr_number is not None:
            query = query.filter(self.model.lr_number == lr_number)
        if agent_id is not None:
            query = query.filter(self.model.agent_id == agent_id)
        return query.order_by(self.model.created_at.desc()).all()

    def count_by_status(self, status: models.VerificationRequestStatus) -> int:
        return (
            self.db.query(self.model)
            .filter(self.model.status == status)
            .count()
        )

    def document_count(self, request_id: UUID) -> int:
        return (
            self.db.query(models.Document)
            .filter(
                models.Document.entity_id == request_id,
                models.Document.entity_type == "property_verification_request",
            )
            .count()
        )

    def get_verification_request_or_404(
        self, request_id: UUID, detail: str = "Verification request not found"
    ) -> models.PropertyVerificationRequest:
        return get_or_404(self.db, models.PropertyVerificationRequest, request_id, detail=detail)


class AgentRepository(BaseRepository[models.VerificationAgent]):
    def __init__(self, db: Session):
        super().__init__(models.VerificationAgent, db)

    def get_by_license(
        self, license_number: str
    ) -> Optional[models.VerificationAgent]:
        return (
            self.db.query(self.model)
            .filter(self.model.license_number == license_number)
            .first()
        )

    def get_agent_or_404(
        self, agent_id: UUID, detail: str = "Agent not found"
    ) -> models.VerificationAgent:
        return get_or_404(self.db, models.VerificationAgent, agent_id, detail=detail)
