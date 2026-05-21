import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from services.backend import models, schemas
from services.backend.core.datetime_utils import utcnow
from services.backend.repositories import get_or_404
from services.backend.services.verification_scoring import (
    build_verification_context,
    detect_fraud_for_request,
    detect_fraud_signals,
    risk_level_for_signals,
    score_impact_for_signals,
    score_verification_context,
)

# ---------------------------------------------------------------------------
# In-memory watchlist / alert store (replace with DB models in production)
# ---------------------------------------------------------------------------
_lock = threading.Lock()
_watchlist_store: Dict[str, List[dict]] = {}
_alert_store: Dict[str, List[dict]] = {}
_watchlist_id_counter = 0
_alert_id_counter = 0


def _next_wid() -> int:
    global _watchlist_id_counter
    with _lock:
        _watchlist_id_counter += 1
        return _watchlist_id_counter


def _next_aid() -> int:
    global _alert_id_counter
    with _lock:
        _alert_id_counter += 1
        return _alert_id_counter


def _parcel_summary(db: Session, parcel_id: UUID) -> dict:
    parcel = db.query(models.LandParcel).filter(models.LandParcel.id == parcel_id).first()
    if not parcel:
        raise HTTPException(status_code=404, detail="Parcel not found")
    return {
        "id": parcel.id,
        "lr_number": parcel.lr_number,
        "physical_address": parcel.physical_address,
        "region": parcel.region.value if parcel.region else None,
    }


# ---------------------------------------------------------------------------
# Property-level fraud context builder (independent of a verification request)
# ---------------------------------------------------------------------------

def build_property_context(db: Session, parcel_id: UUID) -> dict:
    parcel = get_or_404(db, models.LandParcel, parcel_id, detail="Parcel not found")

    active_request_count = (
        db.query(models.PropertyVerificationRequest)
        .filter(
            models.PropertyVerificationRequest.parcel_id == parcel_id,
            models.PropertyVerificationRequest.status.in_(
                (models.VerificationRequestStatus.SUBMITTED,
                 models.VerificationRequestStatus.IN_REVIEW,
                 models.VerificationRequestStatus.NEEDS_INFORMATION)
            ),
        )
        .count()
    )

    pending_transaction_count = (
        db.query(models.Transaction)
        .filter(
            models.Transaction.parcel_id == parcel_id,
            models.Transaction.status == models.TransactionStatus.PENDING,
        )
        .count()
    )

    one_year_ago = datetime.utcnow() - timedelta(days=365)
    recent_transfer_count = (
        db.query(models.Transaction)
        .filter(
            models.Transaction.parcel_id == parcel_id,
            models.Transaction.type == models.TransactionType.TRANSFER,
            models.Transaction.status == models.TransactionStatus.REGISTERED,
            models.Transaction.created_at >= one_year_ago,
        )
        .count()
    )

    current_owners = (
        db.query(models.Owner)
        .join(models.OwnershipHistory)
        .filter(
            models.OwnershipHistory.parcel_id == parcel_id,
            models.OwnershipHistory.valid_to == None,
        )
        .all()
    )

    open_fraud_case_count = (
        db.query(models.FraudDetectionCase)
        .join(models.PropertyVerificationRequest)
        .filter(
            models.PropertyVerificationRequest.parcel_id == parcel_id,
            models.FraudDetectionCase.status.in_(
                (models.FraudCaseStatus.OPEN, models.FraudCaseStatus.ESCALATED)
            ),
        )
        .count()
    )

    overlapping_parcel_count = 0
    if parcel.coordinates is not None:
        from geoalchemy2 import functions as spatial_func
        overlapping_parcel_count = (
            db.query(models.LandParcel)
            .filter(
                spatial_func.ST_Intersects(models.LandParcel.coordinates, parcel.coordinates),
                models.LandParcel.id != parcel_id,
            )
            .count()
        )

    return {
        "agent_status": None,
        "document_count": 0,
        "duplicate_document_count": 0,
        "has_coordinates": parcel.coordinates is not None,
        "boundary_drawing_count": 0,
        "overlapping_parcel_count": overlapping_parcel_count,
        "duplicate_active_request_count": active_request_count,
        "active_transaction_count": pending_transaction_count,
        "recent_transfer_count": recent_transfer_count,
        "current_owner_names": [o.name for o in current_owners],
        "requester_name": None,
        "purpose": None,
        "open_fraud_case_count": open_fraud_case_count,
    }


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class FraudService:
    def __init__(self, db: Session):
        self.db = db

    # -- Watchlist ----------------------------------------------------------

    def add_to_watchlist(
        self, parcel_id: UUID, user_id: str, notes: Optional[str] = None
    ) -> dict:
        summary = _parcel_summary(self.db, parcel_id)

        with _lock:
            user_entries = _watchlist_store.setdefault(user_id, [])
            for entry in user_entries:
                if entry["parcel_id"] == parcel_id:
                    raise HTTPException(
                        status_code=409,
                        detail="Property is already on your watchlist",
                    )
            wentry = {
                "id": _next_wid(),
                "parcel_id": parcel_id,
                "lr_number": summary["lr_number"],
                "physical_address": summary["physical_address"],
                "region": summary["region"],
                "notes": notes,
                "added_at": utcnow(),
            }
            user_entries.append(wentry)

        return wentry

    def remove_from_watchlist(self, parcel_id: UUID, user_id: str) -> None:
        with _lock:
            user_entries = _watchlist_store.get(user_id, [])
            for i, entry in enumerate(user_entries):
                if entry["parcel_id"] == parcel_id:
                    user_entries.pop(i)
                    return
        raise HTTPException(status_code=404, detail="Watchlist entry not found")

    def get_watchlist(self, user_id: str, skip: int = 0, limit: int = 100) -> List[dict]:
        entries = _watchlist_store.get(user_id, [])
        return entries[skip:skip + limit]

    # -- Alerts -------------------------------------------------------------

    def get_alerts(self, user_id: str, skip: int = 0, limit: int = 100) -> List[dict]:
        watchlist = self.get_watchlist(user_id)
        alerts: List[dict] = []

        for entry in watchlist:
            parcel_id = entry["parcel_id"]
            active_requests = (
                self.db.query(models.PropertyVerificationRequest)
                .filter(
                    models.PropertyVerificationRequest.parcel_id == parcel_id,
                    models.PropertyVerificationRequest.status.in_(
                        (models.VerificationRequestStatus.SUBMITTED,
                         models.VerificationRequestStatus.IN_REVIEW)
                    ),
                )
                .count()
            )
            if active_requests > 0:
                alerts.append({
                    "id": _next_aid(),
                    "watchlist_entry_id": entry["id"],
                    "parcel_id": parcel_id,
                    "lr_number": entry["lr_number"],
                    "alert_type": "active_verification_request",
                    "severity": "medium",
                    "message": f"{active_requests} active verification request(s) detected for this property",
                    "created_at": utcnow(),
                })

            pending_transactions = (
                self.db.query(models.Transaction)
                .filter(
                    models.Transaction.parcel_id == parcel_id,
                    models.Transaction.status == models.TransactionStatus.PENDING,
                )
                .count()
            )
            if pending_transactions > 0:
                alerts.append({
                    "id": _next_aid(),
                    "watchlist_entry_id": entry["id"],
                    "parcel_id": parcel_id,
                    "lr_number": entry["lr_number"],
                    "alert_type": "pending_transaction",
                    "severity": "high",
                    "message": f"{pending_transactions} pending transaction(s) on this property",
                    "created_at": utcnow(),
                })

            recent_year = datetime.utcnow() - timedelta(days=365)
            recent_transfers = (
                self.db.query(models.Transaction)
                .filter(
                    models.Transaction.parcel_id == parcel_id,
                    models.Transaction.type == models.TransactionType.TRANSFER,
                    models.Transaction.status == models.TransactionStatus.REGISTERED,
                    models.Transaction.created_at >= recent_year,
                )
                .count()
            )
            if recent_transfers >= 2:
                alerts.append({
                    "id": _next_aid(),
                    "watchlist_entry_id": entry["id"],
                    "parcel_id": parcel_id,
                    "lr_number": entry["lr_number"],
                    "alert_type": "rapid_transfers",
                    "severity": "high",
                    "message": f"Property transferred {recent_transfers} times in the last year",
                    "created_at": utcnow(),
                })

            open_cases = (
                self.db.query(models.FraudDetectionCase)
                .join(models.PropertyVerificationRequest)
                .filter(
                    models.PropertyVerificationRequest.parcel_id == parcel_id,
                    models.FraudDetectionCase.status.in_(
                        (models.FraudCaseStatus.OPEN, models.FraudCaseStatus.ESCALATED)
                    ),
                )
                .count()
            )
            if open_cases > 0:
                alerts.append({
                    "id": _next_aid(),
                    "watchlist_entry_id": entry["id"],
                    "parcel_id": parcel_id,
                    "lr_number": entry["lr_number"],
                    "alert_type": "open_fraud_case",
                    "severity": "critical",
                    "message": f"{open_cases} open fraud case(s) associated with this property",
                    "created_at": utcnow(),
                })

        return alerts[skip:skip + limit]

    # -- Fraud Cases --------------------------------------------------------

    def create_fraud_case(self, request_id: UUID) -> models.FraudDetectionCase:
        verification_request = get_or_404(
            self.db,
            models.PropertyVerificationRequest,
            request_id,
            detail="Verification request not found",
        )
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
            notes="Automatically generated by fraud detection engine.",
        )
        self.db.add(db_case)
        self.db.commit()
        self.db.refresh(db_case)
        return db_case

    def list_fraud_cases(
        self,
        status: Optional[models.FraudCaseStatus] = None,
        risk_level: Optional[models.FraudRiskLevel] = None,
        parcel_id: Optional[UUID] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[models.FraudDetectionCase]:
        query = (
            self.db.query(models.FraudDetectionCase)
            .join(
                models.PropertyVerificationRequest,
                models.FraudDetectionCase.verification_request_id == models.PropertyVerificationRequest.id,
            )
        )
        if status:
            query = query.filter(models.FraudDetectionCase.status == status)
        if risk_level:
            query = query.filter(models.FraudDetectionCase.risk_level == risk_level)
        if parcel_id:
            query = query.filter(models.PropertyVerificationRequest.parcel_id == parcel_id)
        return (
            query
            .order_by(models.FraudDetectionCase.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_fraud_case(self, case_id: UUID) -> dict:
        case = get_or_404(
            self.db, models.FraudDetectionCase, case_id, detail="Fraud case not found"
        )
        vreq = (
            self.db.query(models.PropertyVerificationRequest)
            .filter(models.PropertyVerificationRequest.id == case.verification_request_id)
            .first()
        )
        result = schemas.FraudCaseDetail.model_validate(case).model_dump()
        if vreq:
            result["request_number"] = vreq.request_number
            result["lr_number"] = vreq.lr_number
            result["requester_name"] = vreq.requester_name
        return result

    def review_fraud_case(
        self, case_id: UUID, review: schemas.FraudCaseReview
    ) -> models.FraudDetectionCase:
        case = get_or_404(
            self.db, models.FraudDetectionCase, case_id, detail="Fraud case not found"
        )
        case.status = review.status
        if review.notes:
            case.notes = review.notes
        case.reviewed_at = utcnow()
        self.db.commit()
        self.db.refresh(case)
        return case

    # -- Fraud Checks -------------------------------------------------------

    def run_fraud_check(
        self,
        lr_number: Optional[str] = None,
        parcel_id: Optional[UUID] = None,
    ) -> dict:
        if not lr_number and not parcel_id:
            raise HTTPException(
                status_code=400,
                detail="Provide either lr_number or parcel_id",
            )

        parcel = None
        if parcel_id:
            parcel = get_or_404(
                self.db, models.LandParcel, parcel_id, detail="Parcel not found"
            )
        elif lr_number:
            parcel = (
                self.db.query(models.LandParcel)
                .filter(models.LandParcel.lr_number == lr_number)
                .first()
            )
            if not parcel:
                raise HTTPException(
                    status_code=404, detail="No parcel found with that LR number"
                )

        context = build_property_context(self.db, parcel.id)
        signals = detect_fraud_signals(context)
        risk_level = risk_level_for_signals(signals)
        score_impact = score_impact_for_signals(signals)

        signal_count = len(signals)
        if signal_count == 0:
            summary = "No fraud signals detected. Property appears clean."
        elif signal_count == 1:
            summary = f"1 fraud signal detected — {risk_level.value} risk."
        else:
            summary = f"{signal_count} fraud signals detected — {risk_level.value} risk."

        return {
            "risk_level": risk_level,
            "signals": signals,
            "score_impact": score_impact,
            "summary": summary,
        }

    def get_fraud_signals(self, request_id: UUID) -> dict:
        verification_request = get_or_404(
            self.db,
            models.PropertyVerificationRequest,
            request_id,
            detail="Verification request not found",
        )
        return detect_fraud_for_request(self.db, verification_request)

    # -- Stats --------------------------------------------------------------

    def get_fraud_stats(self) -> dict:
        total = self.db.query(func.count(models.FraudDetectionCase.id)).scalar() or 0

        by_risk = {}
        for level in models.FraudRiskLevel:
            cnt = (
                self.db.query(func.count(models.FraudDetectionCase.id))
                .filter(models.FraudDetectionCase.risk_level == level)
                .scalar()
            ) or 0
            by_risk[level.value] = cnt

        by_status = {}
        open_count = 0
        closed_count = 0
        escalated_count = 0
        dismissed_count = 0
        resolved_count = 0
        for status in models.FraudCaseStatus:
            cnt = (
                self.db.query(func.count(models.FraudDetectionCase.id))
                .filter(models.FraudDetectionCase.status == status)
                .scalar()
            ) or 0
            by_status[status.value] = cnt
            if status == models.FraudCaseStatus.OPEN:
                open_count = cnt
            elif status == models.FraudCaseStatus.ESCALATED:
                escalated_count = cnt
            elif status == models.FraudCaseStatus.DISMISSED:
                dismissed_count = cnt
            elif status == models.FraudCaseStatus.RESOLVED:
                resolved_count = cnt

        closed_count = dismissed_count + resolved_count

        return {
            "total_cases": total,
            "by_risk_level": by_risk,
            "by_status": by_status,
            "open_count": open_count,
            "closed_count": closed_count,
            "escalated_count": escalated_count,
            "dismissed_count": dismissed_count,
            "resolved_count": resolved_count,
        }
