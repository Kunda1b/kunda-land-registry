import secrets
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.orm import Session

from services.backend import models, schemas
from services.backend.core.datetime_utils import utcnow
from services.backend.repositories import get_or_404
from services.backend.repositories.verification_repository import (
    AgentRepository,
    VerificationRepository,
)
from services.backend.services.document_service import document_service
from services.backend.services.gis import geojson_polygon_to_wkt_element
from services.backend.services.verification_scoring import (
    detect_fraud_for_request,
    score_verification_request,
)


def _enum_value(value):
    return value.value if hasattr(value, "value") else value


def _make_request_number(db: Session) -> str:
    prefix = f"PVR-{utcnow():%Y%m%d}"
    for _ in range(10):
        candidate = f"{prefix}-{secrets.token_hex(3).upper()}"
        exists = (
            db.query(models.PropertyVerificationRequest)
            .filter(models.PropertyVerificationRequest.request_number == candidate)
            .first()
        )
        if not exists:
            return candidate
    raise RuntimeError("Could not allocate verification request number")


class VerificationService:
    def __init__(self, db: Session):
        self.db = db
        self.verification_repo = VerificationRepository(db)
        self.agent_repo = AgentRepository(db)

    # ------------------------------------------------------------------
    # Agent Management
    # ------------------------------------------------------------------

    def create_agent(
        self, agent_data: schemas.VerificationAgentCreate
    ) -> models.VerificationAgent:
        existing = self.agent_repo.get_by_license(agent_data.license_number)
        if existing:
            raise ValueError("Agent license number already exists")
        return self.agent_repo.create(**agent_data.model_dump())

    def verify_agent_license(self, license_number: str) -> models.VerificationAgent:
        agent = self.agent_repo.get_by_license(license_number)
        if not agent:
            raise ValueError("Agent license not found")
        return agent

    def decide_agent_verification(
        self,
        agent_id: UUID,
        decision: schemas.VerificationAgentDecision,
    ) -> models.VerificationAgent:
        agent = get_or_404(
            self.db, models.VerificationAgent, agent_id, detail="Agent not found"
        )
        agent.status = decision.status
        agent.verification_notes = decision.verification_notes
        agent.verified_by = decision.verified_by
        agent.verified_at = (
            utcnow()
            if decision.status == models.AgentVerificationStatus.VERIFIED
            else None
        )
        self.db.commit()
        self.db.refresh(agent)
        return agent

    # ------------------------------------------------------------------
    # Verification Requests
    # ------------------------------------------------------------------

    def create_verification_request(
        self,
        verification_data: schemas.PropertyVerificationRequestCreate,
    ) -> models.PropertyVerificationRequest:
        if verification_data.agent_id:
            agent = get_or_404(
                self.db,
                models.VerificationAgent,
                verification_data.agent_id,
                detail="Verification agent not found",
            )
            if agent.status != models.AgentVerificationStatus.VERIFIED:
                raise ValueError("Verification agent must be verified first")

        parcel = None
        if verification_data.parcel_id:
            parcel = get_or_404(
                self.db,
                models.LandParcel,
                verification_data.parcel_id,
                detail="Parcel not found",
            )
        elif verification_data.lr_number:
            parcel = (
                self.db.query(models.LandParcel)
                .filter(models.LandParcel.lr_number == verification_data.lr_number)
                .first()
            )

        requested_boundary = None
        if verification_data.coordinates:
            try:
                requested_boundary = geojson_polygon_to_wkt_element(
                    verification_data.coordinates
                )
            except ValueError as exc:
                raise ValueError(str(exc)) from exc

        db_request = models.PropertyVerificationRequest(
            request_number=_make_request_number(self.db),
            purpose=verification_data.purpose,
            priority=verification_data.priority,
            requester_name=verification_data.requester_name,
            requester_contact=verification_data.requester_contact,
            agent_id=verification_data.agent_id,
            parcel_id=parcel.id if parcel else verification_data.parcel_id,
            lr_number=parcel.lr_number if parcel else verification_data.lr_number,
            physical_address=(
                parcel.physical_address
                if parcel
                else verification_data.physical_address
            ),
            region=_enum_value(parcel.region if parcel else verification_data.region),
            jurisdiction_code=(
                parcel.jurisdiction_code
                if parcel
                else verification_data.jurisdiction_code
            ),
            requested_boundary=requested_boundary,
            notes=verification_data.notes,
        )
        self.db.add(db_request)
        self.db.commit()
        self.db.refresh(db_request)
        return db_request

    def get_verification_request(
        self, request_id: UUID
    ) -> models.PropertyVerificationRequest:
        return get_or_404(
            self.db,
            models.PropertyVerificationRequest,
            request_id,
            detail="Verification request not found",
        )

    def get_request_detail(self, request_id: UUID) -> dict:
        verification_request = self.get_verification_request(request_id)
        payload = schemas.PropertyVerificationRequest.model_validate(
            verification_request
        ).model_dump()
        payload["document_count"] = self.verification_repo.document_count(request_id)
        return payload

    def list_verification_requests(
        self,
        status: Optional[models.VerificationRequestStatus] = None,
        lr_number: Optional[str] = None,
        agent_id: Optional[UUID] = None,
    ) -> List[models.PropertyVerificationRequest]:
        return self.verification_repo.list_requests(status, lr_number, agent_id)

    # ------------------------------------------------------------------
    # Documents
    # ------------------------------------------------------------------

    async def upload_document(
        self,
        request_id: UUID,
        doc_type: models.DocumentType,
        file: UploadFile,
    ) -> models.Document:
        verification_request = self.get_verification_request(request_id)
        upload_result = await document_service.upload_document(
            file,
            folder=f"verification-requests/{verification_request.request_number}",
        )
        db_document = models.Document(
            type=doc_type,
            entity_type="property_verification_request",
            entity_id=verification_request.id,
            file_url=upload_result["file_url"],
            checksum=upload_result["checksum"],
            original_name=upload_result["original_name"],
            content_type=upload_result["content_type"],
            size_bytes=upload_result["size_bytes"],
        )
        self.db.add(db_document)
        self.db.commit()
        self.db.refresh(db_document)
        return db_document

    def list_documents(self, request_id: UUID) -> List[models.Document]:
        self.get_verification_request(request_id)
        return (
            self.db.query(models.Document)
            .filter(
                models.Document.entity_id == request_id,
                models.Document.entity_type == "property_verification_request",
            )
            .order_by(models.Document.created_at.desc())
            .all()
        )

    # ------------------------------------------------------------------
    # Scoring
    # ------------------------------------------------------------------

    def preview_score(self, request_id: UUID) -> dict:
        verification_request = self.get_verification_request(request_id)
        return score_verification_request(self.db, verification_request)

    def create_score(self, request_id: UUID) -> models.VerificationScore:
        verification_request = self.get_verification_request(request_id)
        result = score_verification_request(self.db, verification_request)
        db_score = models.VerificationScore(
            verification_request_id=verification_request.id,
            score=result["score"],
            risk_level=result["risk_level"],
            factors=result["factors"],
            fraud_signals=result["fraud_signals"],
        )
        self.db.add(db_score)
        self.db.commit()
        self.db.refresh(db_score)
        return db_score

    def list_scores(self, request_id: UUID) -> List[models.VerificationScore]:
        self.get_verification_request(request_id)
        return (
            self.db.query(models.VerificationScore)
            .filter(models.VerificationScore.verification_request_id == request_id)
            .order_by(models.VerificationScore.created_at.desc())
            .all()
        )

    # ------------------------------------------------------------------
    # Fraud Detection
    # ------------------------------------------------------------------

    def preview_fraud_detection(self, request_id: UUID) -> dict:
        verification_request = self.get_verification_request(request_id)
        return detect_fraud_for_request(self.db, verification_request)

    def create_fraud_case(self, request_id: UUID) -> models.FraudDetectionCase:
        verification_request = self.get_verification_request(request_id)
        result = detect_fraud_for_request(self.db, verification_request)
        db_case = models.FraudDetectionCase(
            verification_request_id=verification_request.id,
            risk_level=result["risk_level"],
            status=(
                models.FraudCaseStatus.OPEN
                if result["signals"]
                else models.FraudCaseStatus.DISMISSED
            ),
            signals=result["signals"],
            score_impact=result["score_impact"],
            notes="Automatically generated by Phase 2 fraud detection rules.",
        )
        self.db.add(db_case)
        self.db.commit()
        self.db.refresh(db_case)
        return db_case

    def list_fraud_cases(self, request_id: UUID) -> List[models.FraudDetectionCase]:
        self.get_verification_request(request_id)
        return (
            self.db.query(models.FraudDetectionCase)
            .filter(models.FraudDetectionCase.verification_request_id == request_id)
            .order_by(models.FraudDetectionCase.created_at.desc())
            .all()
        )

    # ------------------------------------------------------------------
    # Admin Review Helpers
    # ------------------------------------------------------------------

    def count_all_by_status(self) -> Dict[str, int]:
        return {
            status.value: self.verification_repo.count_by_status(status)
            for status in models.VerificationRequestStatus
        }

    @staticmethod
    def apply_review_update(
        verification_request: models.PropertyVerificationRequest,
        review: schemas.VerificationReviewUpdate,
    ) -> None:
        verification_request.status = review.status
        verification_request.review_notes = review.review_notes
        verification_request.reviewed_by = review.reviewed_by
        verification_request.reviewed_at = utcnow()
