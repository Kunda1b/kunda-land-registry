from typing import List

from sqlalchemy import func, text
from sqlalchemy.orm import Session

from services.backend import models
from services.backend.core.datetime_utils import utcnow
from services.backend.core.metrics import app_metrics
from services.backend.models.user_role import UserRole
from services.backend.repositories import get_or_404


def bulk_import_parcels(parcels_data: List[dict], db: Session) -> dict:
    results = {"imported": 0, "conflicts": []}
    for parcel_in in parcels_data:
        lr_number = parcel_in.get("lr_number", "")
        if not lr_number.startswith("LR"):
            results["conflicts"].append(
                {"lr_number": lr_number, "reason": "Invalid LR number format"}
            )
            continue
        db_parcel = models.LandParcel(**parcel_in)
        db.add(db_parcel)
        results["imported"] += 1
    db.commit()
    return results


def get_data_quality_report(db: Session) -> dict:
    titles_without_plans = db.query(models.TitleDeed).filter(
        ~models.TitleDeed.parcel_id.in_(
            db.query(models.SurveyPlan.parcel_id).filter(models.SurveyPlan.parcel_id != None)
        )
    ).count()

    parcels_without_coordinates = db.query(models.LandParcel).filter(
        models.LandParcel.coordinates == None
    ).count()

    orphaned_documents = db.query(models.Document).filter(
        models.Document.entity_id == None
    ).count()

    return {
        "titles_missing_survey_plans": titles_without_plans,
        "parcels_missing_coordinates": parcels_without_coordinates,
        "orphaned_documents": orphaned_documents,
        "timestamp": utcnow(),
    }


def get_system_metrics(db: Session) -> dict:
    avg_cycle_time = db.query(func.avg(models.AuditLog.duration_ms)).scalar()

    draft_queue = db.query(models.Transaction).filter(
        models.Transaction.workflow_state == models.WorkflowState.DRAFT
    ).count()
    surveyor_queue = db.query(models.Transaction).filter(
        models.Transaction.workflow_state == models.WorkflowState.SURVEY_PENDING
    ).count()
    registrar_queue = db.query(models.Transaction).filter(
        models.Transaction.workflow_state == models.WorkflowState.REGISTRAR_PENDING
    ).count()

    return {
        "timestamp": utcnow(),
        "performance": {
            "avg_api_latency_ms": round(avg_cycle_time, 2) if avg_cycle_time else 0
        },
        "queues": {
            "draft": draft_queue,
            "survey_pending": surveyor_queue,
            "registrar_pending": registrar_queue,
        },
        "error_rates": app_metrics,
        "health": {"db_status": "healthy"},
    }


def get_workflow_queue(role: UserRole, db: Session, skip: int = 0, limit: int = 100) -> list:
    if role == UserRole.SURVEYOR:
        return db.query(models.Transaction).filter(
            models.Transaction.workflow_state == models.WorkflowState.SURVEY_PENDING
        ).offset(skip).limit(limit).all()
    if role == UserRole.REGISTRAR:
        return db.query(models.Transaction).filter(
            models.Transaction.workflow_state == models.WorkflowState.REGISTRAR_PENDING
        ).offset(skip).limit(limit).all()
    return []
