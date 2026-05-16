from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from sqlalchemy import func
from geoalchemy2 import functions as spatial_func
from typing import List, Dict

from services.backend import models


"""Fraud detection and risk scoring engine for property verification requests.

Analyzes documents, spatial data, ownership history, agent status, and
transaction patterns to produce a trust score (0-100) with detailed
fraud signals and risk level classification.
"""

ACTIVE_REVIEW_STATUSES = (
    models.VerificationRequestStatus.SUBMITTED,
    models.VerificationRequestStatus.IN_REVIEW,
    models.VerificationRequestStatus.NEEDS_INFORMATION,
)

SEVERITY_IMPACT = {
    "low": 5,
    "medium": 12,
    "high": 22,
    "critical": 35,
}


def risk_level_for_score(score: int) -> models.FraudRiskLevel:
    if score >= 85:
        return models.FraudRiskLevel.LOW
    if score >= 70:
        return models.FraudRiskLevel.MEDIUM
    if score >= 50:
        return models.FraudRiskLevel.HIGH
    return models.FraudRiskLevel.CRITICAL


def risk_level_for_signals(signals: List[Dict]) -> models.FraudRiskLevel:
    if any(signal["severity"] == "critical" for signal in signals):
        return models.FraudRiskLevel.CRITICAL
    if any(signal["severity"] == "high" for signal in signals):
        return models.FraudRiskLevel.HIGH
    if any(signal["severity"] == "medium" for signal in signals):
        return models.FraudRiskLevel.MEDIUM
    return models.FraudRiskLevel.LOW


def score_impact_for_signals(signals: List[Dict]) -> int:
    return sum(SEVERITY_IMPACT.get(signal["severity"], 0) for signal in signals)


def build_verification_context(
    db: Session,
    verification_request: models.PropertyVerificationRequest,
) -> dict:
    # 1. Document Analysis
    documents = db.query(models.Document).filter(
        models.Document.entity_id == verification_request.id,
        models.Document.entity_type == "property_verification_request",
    ).all()
    document_count = len(documents)
    
    # Duplicate Document Detection (Global)
    duplicate_document_count = 0
    if documents:
        checksums = [d.checksum for d in documents]
        duplicate_document_count = db.query(models.Document).filter(
            models.Document.checksum.in_(checksums),
            models.Document.entity_id != verification_request.id
        ).count()

    # 2. Spatial Analysis
    boundary_query = db.query(models.ParcelBoundaryDrawing).filter(
        models.ParcelBoundaryDrawing.verification_request_id == verification_request.id
    )
    if verification_request.parcel_id:
        boundary_query = boundary_query.union(
            db.query(models.ParcelBoundaryDrawing).filter(
                models.ParcelBoundaryDrawing.parcel_id == verification_request.parcel_id
            )
        )
    boundary_drawing_count = boundary_query.count()

    # Overlapping Parcel Detection (if coordinates provided)
    overlapping_parcel_count = 0
    if verification_request.requested_boundary is not None:
        overlapping_parcel_count = db.query(models.LandParcel).filter(
            spatial_func.ST_Intersects(models.LandParcel.coordinates, verification_request.requested_boundary)
        ).count()
        # Exclude self if already registered
        if verification_request.parcel_id:
            overlapping_parcel_count = max(0, overlapping_parcel_count - 1)

    # 3. Ownership & Transaction Analysis
    ownership_history_count = 0
    current_owners = []
    if verification_request.parcel_id:
        ownership_history_count = (
            db.query(models.OwnershipHistory)
            .filter(models.OwnershipHistory.parcel_id == verification_request.parcel_id)
            .count()
        )
        current_owners = db.query(models.Owner).join(models.OwnershipHistory).filter(
            models.OwnershipHistory.parcel_id == verification_request.parcel_id,
            models.OwnershipHistory.valid_to == None
        ).all()

    # Multiple Active Transactions Detection
    active_transaction_count = 0
    if verification_request.parcel_id:
        active_transaction_count = db.query(models.Transaction).filter(
            models.Transaction.parcel_id == verification_request.parcel_id,
            models.Transaction.status == models.TransactionStatus.PENDING
        ).count()

    # Rapid Succession Detection (Flipping)
    recent_transfer_count = 0
    if verification_request.parcel_id:
        one_year_ago = datetime.utcnow() - timedelta(days=365)
        recent_transfer_count = db.query(models.Transaction).filter(
            models.Transaction.parcel_id == verification_request.parcel_id,
            models.Transaction.type == models.TransactionType.TRANSFER,
            models.Transaction.status == models.TransactionStatus.REGISTERED,
            models.Transaction.created_at >= one_year_ago
        ).count()

    # 4. Agent & Request History
    duplicate_query = db.query(models.PropertyVerificationRequest).filter(
        models.PropertyVerificationRequest.id != verification_request.id,
        models.PropertyVerificationRequest.status.in_(ACTIVE_REVIEW_STATUSES),
    )
    if verification_request.parcel_id:
        duplicate_query = duplicate_query.filter(
            models.PropertyVerificationRequest.parcel_id == verification_request.parcel_id
        )
    elif verification_request.lr_number:
        duplicate_query = duplicate_query.filter(
            models.PropertyVerificationRequest.lr_number == verification_request.lr_number
        )
    else:
        duplicate_query = duplicate_query.filter(False)
    duplicate_active_request_count = duplicate_query.count()

    agent_status = None
    if verification_request.agent_id:
        agent = (
            db.query(models.VerificationAgent)
            .filter(models.VerificationAgent.id == verification_request.agent_id)
            .first()
        )
        agent_status = agent.status if agent else None

    open_fraud_case_count = (
        db.query(models.FraudDetectionCase)
        .filter(
            models.FraudDetectionCase.verification_request_id == verification_request.id,
            models.FraudDetectionCase.status.in_(
                (models.FraudCaseStatus.OPEN, models.FraudCaseStatus.ESCALATED)
            ),
        )
        .count()
    )

    return {
        "request_id": verification_request.id,
        "requester_name": verification_request.requester_name,
        "purpose": verification_request.purpose,
        "status": verification_request.status,
        "priority": verification_request.priority,
        "parcel_id": verification_request.parcel_id,
        "lr_number": verification_request.lr_number,
        "has_coordinates": verification_request.has_coordinates,
        "document_count": document_count,
        "duplicate_document_count": duplicate_document_count,
        "boundary_drawing_count": boundary_drawing_count,
        "overlapping_parcel_count": overlapping_parcel_count,
        "ownership_history_count": ownership_history_count,
        "current_owner_names": [o.name for o in current_owners],
        "active_transaction_count": active_transaction_count,
        "recent_transfer_count": recent_transfer_count,
        "duplicate_active_request_count": duplicate_active_request_count,
        "agent_status": agent_status,
        "open_fraud_case_count": open_fraud_case_count,
    }


def detect_fraud_signals(context: dict) -> List[Dict]:
    signals = []

    # 1. Agent Verification Checks
    if context["agent_status"] is None:
        signals.append(
            {
                "code": "agent_missing",
                "severity": "medium",
                "message": "Verification request has no assigned verified agent.",
            }
        )
    elif context["agent_status"] != models.AgentVerificationStatus.VERIFIED:
        signals.append(
            {
                "code": "agent_not_verified",
                "severity": "high",
                "message": "Assigned agent is not verified.",
                "evidence": {"agent_status": context["agent_status"].value},
            }
        )

    # 2. Document & Evidence Checks
    if context["document_count"] == 0:
        signals.append(
            {
                "code": "documents_missing",
                "severity": "high",
                "message": "No supporting documents are attached to the request.",
            }
        )
    
    if context.get("duplicate_document_count", 0) > 0:
        signals.append(
            {
                "code": "duplicate_document_checksum",
                "severity": "critical",
                "message": "Documents provided have been used in other verification requests. Possible forgery or document reuse.",
                "evidence": {"duplicate_count": context["duplicate_document_count"]}
            }
        )

    # 3. Spatial Checks
    if not context["has_coordinates"] and context.get("boundary_drawing_count") == 0:
        signals.append(
            {
                "code": "boundary_missing",
                "severity": "medium",
                "message": "No submitted GIS boundary or parcel drawing is available.",
            }
        )
    
    if context.get("overlapping_parcel_count", 0) > 0:
        signals.append(
            {
                "code": "overlapping_parcel",
                "severity": "critical",
                "message": "Submitted boundary overlaps with existing registered parcels.",
                "evidence": {"overlapping_count": context["overlapping_parcel_count"]}
            }
        )

    # 4. Ownership & Transaction Checks
    if context["duplicate_active_request_count"] > 0:
        signals.append(
            {
                "code": "duplicate_active_request",
                "severity": "high",
                "message": "Another active verification request targets the same parcel or LR number.",
                "evidence": {"matches": context["duplicate_active_request_count"]},
            }
        )

    if context.get("active_transaction_count", 0) > 1:
        signals.append(
            {
                "code": "multiple_active_transactions",
                "severity": "critical",
                "message": "Multiple active transactions detected for this parcel. Possible double-selling attempt.",
                "evidence": {"transaction_count": context["active_transaction_count"]}
            }
        )
    
    if context.get("recent_transfer_count", 0) >= 2:
        signals.append(
            {
                "code": "rapid_transfer_flipping",
                "severity": "high",
                "message": "Property has been transferred multiple times in a short period. Suspicious 'flipping' activity.",
                "evidence": {"transfers_in_last_year": context["recent_transfer_count"]}
            }
        )

    # 5. Entity Matching
    if context.get("current_owner_names") and context.get("requester_name"):
        name_match = any(
            context["requester_name"].lower() in owner.lower() or owner.lower() in context["requester_name"].lower()
            for owner in context["current_owner_names"]
        )
        if not name_match and context["purpose"] == models.VerificationPurpose.OWNERSHIP_CHECK:
            signals.append(
                {
                    "code": "owner_name_mismatch",
                    "severity": "high",
                    "message": "Requester name does not match current registered owners in the ledger.",
                    "evidence": {"requester": context["requester_name"], "current_owners": context["current_owner_names"]}
                }
            )

    return signals


def score_verification_context(context: dict) -> dict:
    factors = []
    penalties = {
        "agent_missing": 10,
        "agent_not_verified": 25,
        "documents_missing": 20,
        "duplicate_document_checksum": 50,
        "boundary_missing": 15,
        "overlapping_parcel": 45,
        "duplicate_active_request": 20,
        "multiple_active_transactions": 50,
        "rapid_transfer_flipping": 30,
        "owner_name_mismatch": 35,
        "ownership_history_missing": 15,
        "urgent_low_evidence": 10,
        "open_fraud_case": 20,
    }
    signals = detect_fraud_signals(context)
    score = 100

    for signal in signals:
        penalty = penalties.get(signal["code"], 0)
        score -= penalty
        factors.append(
            {
                "code": signal["code"],
                "points": -penalty,
                "message": signal["message"],
            }
        )

    if context["open_fraud_case_count"] > 0:
        penalty = penalties["open_fraud_case"]
        score -= penalty
        factors.append(
            {
                "code": "open_fraud_case",
                "points": -penalty,
                "message": "Open or escalated fraud case exists for this request.",
            }
        )

    if context["document_count"] >= 2:
        factors.append(
            {
                "code": "documents_present",
                "points": 0,
                "message": "Multiple supporting documents are attached.",
            }
        )

    if context["has_coordinates"] or context.get("boundary_drawing_count", 0) > 0:
        factors.append(
            {
                "code": "boundary_present",
                "points": 0,
                "message": "GIS boundary evidence is available.",
            }
        )

    score = max(0, min(100, score))
    return {
        "score": score,
        "risk_level": risk_level_for_score(score),
        "factors": factors,
        "fraud_signals": signals,
    }


def score_verification_request(
    db: Session,
    verification_request: models.PropertyVerificationRequest,
) -> dict:
    return score_verification_context(build_verification_context(db, verification_request))


def detect_fraud_for_request(
    db: Session,
    verification_request: models.PropertyVerificationRequest,
) -> dict:
    signals = detect_fraud_signals(build_verification_context(db, verification_request))
    return {
        "risk_level": risk_level_for_signals(signals),
        "signals": signals,
        "score_impact": score_impact_for_signals(signals),
    }
