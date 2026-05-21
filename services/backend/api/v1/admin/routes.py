from typing import List
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from services.backend import models, schemas
from services.backend.api.deps import RoleChecker
from services.backend.core.config import settings
from services.backend.core.database import get_db
from services.backend.core.datetime_utils import utcnow
from services.backend.models.user_role import UserRole
from services.backend.repositories import get_or_404
from services.backend.services import admin_service
from services.backend.services.webhook_service import WebhookService

router = APIRouter()


@router.post(
    "/bulk-import/parcels",
    dependencies=[Depends(RoleChecker([UserRole.ADMIN]))],
)
def bulk_import_parcels(data: List[schemas.ParcelCreate], db: Session = Depends(get_db)):
    return admin_service.bulk_import_parcels(
        parcels_data=[d.model_dump() for d in data], db=db
    )


@router.get(
    "/data-quality/report",
    dependencies=[Depends(RoleChecker([UserRole.ADMIN]))],
)
def get_data_quality_report(db: Session = Depends(get_db)):
    return admin_service.get_data_quality_report(db=db)


@router.get(
    "/stats",
    dependencies=[Depends(RoleChecker([UserRole.ADMIN]))],
)
def get_system_stats(db: Session = Depends(get_db)):
    return admin_service.get_system_metrics(db=db)


@router.get("/health")
def get_health():
    return {
        "status": "ok",
        "service": settings.PROJECT_NAME,
        "environment": settings.ENVIRONMENT,
        "release": settings.API_VERSION_LABEL,
        "timestamp": utcnow(),
    }


@router.get("/readiness")
def get_readiness(db: Session = Depends(get_db)):
    from sqlalchemy import text
    from fastapi import HTTPException, status

    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not ready",
        ) from exc

    return {"status": "ready", "database": "ok", "timestamp": utcnow()}


@router.get(
    "/audit/parcels/{id}",
    response_model=List[schemas.AuditLog],
    dependencies=[Depends(RoleChecker([UserRole.AUDITOR, UserRole.ADMIN]))],
)
def get_parcel_audit_log(
    id: UUID,
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    search_pattern = f"%/parcels/{id}%"
    return db.query(models.AuditLog).filter(models.AuditLog.url.ilike(search_pattern)).offset(skip).limit(limit).all()


@router.get(
    "/audit/users/{user_id}",
    response_model=List[schemas.AuditLog],
    dependencies=[Depends(RoleChecker([UserRole.AUDITOR, UserRole.ADMIN]))],
)
def get_user_audit_log(
    user_id: str,
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return db.query(models.AuditLog).filter(models.AuditLog.user_id == user_id).offset(skip).limit(limit).all()


@router.get(
    "/queues/surveyor",
    response_model=List[schemas.Transaction],
    dependencies=[Depends(RoleChecker([UserRole.SURVEYOR, UserRole.ADMIN]))],
)
def get_surveyor_queue(
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return admin_service.get_workflow_queue(role=UserRole.SURVEYOR, db=db, skip=skip, limit=limit)


@router.get(
    "/queues/registrar",
    response_model=List[schemas.Transaction],
    dependencies=[Depends(RoleChecker([UserRole.REGISTRAR, UserRole.ADMIN]))],
)
def get_registrar_queue(
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return admin_service.get_workflow_queue(role=UserRole.REGISTRAR, db=db, skip=skip, limit=limit)


@router.post(
    "/webhooks/subscriptions",
    response_model=schemas.WebhookSubscription,
    dependencies=[Depends(RoleChecker([UserRole.ADMIN]))],
)
def subscribe_webhook(sub: schemas.WebhookSubscriptionCreate, db: Session = Depends(get_db)):
    db_sub = models.WebhookSubscription(**sub.model_dump())
    db.add(db_sub)
    db.commit()
    db.refresh(db_sub)
    return db_sub


@router.get(
    "/webhooks/subscriptions",
    response_model=List[schemas.WebhookSubscription],
    dependencies=[Depends(RoleChecker([UserRole.AUDITOR, UserRole.ADMIN]))],
)
def list_webhook_subscriptions(
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return db.query(models.WebhookSubscription).offset(skip).limit(limit).all()


@router.delete(
    "/webhooks/subscriptions/{id}",
    dependencies=[Depends(RoleChecker([UserRole.ADMIN]))],
)
def delete_webhook_subscription(id: UUID, db: Session = Depends(get_db)):
    sub = get_or_404(db, models.WebhookSubscription, id, detail="Subscription not found")
    db.delete(sub)
    db.commit()
    return {"message": "Unsubscribed successfully"}


@router.post(
    "/webhooks/events/test",
    dependencies=[Depends(RoleChecker([UserRole.ADMIN]))],
)
def test_webhook_event(background_tasks: BackgroundTasks, event_name: str = "test.event"):
    payload = {"message": "This is a test event from Land Registry API", "test": True}
    background_tasks.add_task(WebhookService.dispatch_event, event_name, payload)
    return {"message": f"Test event {event_name} queued for dispatch"}
