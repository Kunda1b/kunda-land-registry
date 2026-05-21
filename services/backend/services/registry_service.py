import secrets
from datetime import timedelta
from typing import List, Optional
from uuid import UUID

from fastapi import BackgroundTasks, HTTPException, Request
from sqlalchemy.orm import Session

from services.backend import models, schemas
from services.backend.core.config import settings
from services.backend.core.datetime_utils import utcnow
from services.backend.models.registry_service import (
    NotificationChannel,
    OfficialDocumentOrderStatus,
    OfficialDocumentType,
)
from services.backend.repositories import get_or_404
from services.backend.services import property_service
from services.backend.services.webhook_service import WebhookService


def _audit(
    db: Session,
    request: Request,
    action: str,
    detail: str,
    resource_id: Optional[str] = None,
    new_values: Optional[dict] = None,
):
    user = getattr(request.state, "user_id", "anonymous")
    role = getattr(request.state, "user_role", "Public")
    entry = models.AuditLog(
        user_id=user,
        actor_role=role,
        method=request.method,
        url=str(request.url),
        client_ip=request.client.host if request.client else "0.0.0.0",
        user_agent=request.headers.get("user-agent"),
        payload={"action": action, "detail": detail, "resource_id": resource_id},
        new_values=new_values,
        source="registry-api",
        status_code=200,
        duration_ms=0,
    )
    db.add(entry)
    db.commit()


def _parcel_summary(parcel: models.LandParcel) -> schemas.RegistryParcelSummary:
    return schemas.RegistryParcelSummary(
        id=parcel.id,
        lr_number=parcel.lr_number,
        physical_address=parcel.physical_address,
        region=parcel.region,
        land_use=parcel.land_use,
        area_sqm=parcel.area_sqm,
        jurisdiction_code=parcel.jurisdiction_code,
    )


def _title_summary(title: models.TitleDeed) -> schemas.RegistryTitleSummary:
    return schemas.RegistryTitleSummary(
        id=title.id,
        title_number=title.title_number,
        interest_type=title.interest_type,
        registration_date=title.registration_date,
        expiry_date=title.expiry_date,
        title_version=title.title_version,
    )


def order_official_document(
    db: Session,
    order: schemas.OfficialDocumentOrderCreate,
    background_tasks: BackgroundTasks,
    request: Request,
) -> models.OfficialDocumentOrder:
    result = property_service.create_official_document_order(db, order)
    _audit(
        db, request, "order_official_document",
        f"Ordered {order.document_type}",
        resource_id=str(result.id),
        new_values={"order_number": result.order_number, "document_type": order.document_type},
    )
    return result


def access_official_document(
    db: Session,
    order_id: UUID,
    request: Request,
) -> dict:
    order = get_or_404(
        db, models.OfficialDocumentOrder, order_id,
        detail="Official document order not found",
    )
    if order.access_expires_at and order.access_expires_at < utcnow():
        raise HTTPException(
            status_code=410,
            detail="Official copy access link has expired — please place a new order",
        )
    result = property_service.access_official_document_order(db, order_id)
    _audit(
        db, request, "access_official_document",
        f"Accessed {order.document_type} ({order.order_number})",
        resource_id=str(order_id),
    )
    return result


def get_proprietors(
    db: Session,
    parcel_id: UUID,
    request: Request,
) -> dict:
    parcel = db.query(models.LandParcel).filter(models.LandParcel.id == parcel_id).first()
    if not parcel:
        raise HTTPException(status_code=404, detail="Parcel not found")

    records = (
        db.query(models.OwnershipHistory)
        .filter(
            models.OwnershipHistory.parcel_id == parcel_id,
            models.OwnershipHistory.valid_to.is_(None),
        )
        .all()
    )

    proprietors = []
    for record in records:
        owner = record.owner
        if not owner:
            continue
        title = (
            db.query(models.TitleDeed).filter(models.TitleDeed.id == record.title_id).first()
            if record.title_id else None
        )
        proprietors.append({
            "proprietor_id": str(owner.id),
            "name": owner.name,
            "proprietor_type": owner.owner_type.value,
            "id_type": owner.id_type.value if owner.id_type else None,
            "id_number": owner.id_number,
            "ownership_share": record.ownership_share,
            "valid_from": record.valid_from.isoformat() if record.valid_from else None,
            "instrument_number": record.instrument_number,
            "title_number": title.title_number if title else None,
            "contact_info": owner.contact_info,
        })

    _audit(
        db, request, "get_proprietors",
        f"Retrieved {len(proprietors)} proprietor(s) for parcel {parcel.lr_number}",
        resource_id=str(parcel_id),
    )

    return {
        "parcel_id": str(parcel_id),
        "lr_number": parcel.lr_number,
        "physical_address": parcel.physical_address,
        "proprietor_count": len(proprietors),
        "proprietors": proprietors,
    }


def subscribe_notifications(
    db: Session,
    subscription: schemas.RegistryNotificationSubscriptionCreate,
    request: Request,
) -> models.RegistryNotificationSubscription:
    result = property_service.create_notification_subscription(db, subscription)
    _audit(
        db, request, "subscribe_notifications",
        f"Subscription created for {subscription.subscriber_name}",
        resource_id=str(result.id),
    )
    return result


def list_subscriptions(
    db: Session,
    active_only: bool,
    request: Request,
    skip: int = 0,
    limit: int = 100,
) -> List[models.RegistryNotificationSubscription]:
    result = property_service.list_notification_subscriptions(db, active_only=active_only, skip=skip, limit=limit)
    _audit(
        db, request, "list_subscriptions",
        f"Listed {len(result)} subscriptions (active_only={active_only})",
    )
    return result


def cancel_subscription(
    db: Session,
    subscription_id: UUID,
    request: Request,
) -> dict:
    result = property_service.cancel_notification_subscription(db, subscription_id)
    _audit(
        db, request, "cancel_subscription",
        f"Cancelled subscription {subscription_id}",
        resource_id=str(subscription_id),
    )
    return result


def test_notification_event(
    db: Session,
    background_tasks: BackgroundTasks,
    event: str,
    lr_number: Optional[str],
    request: Request,
) -> schemas.RegistryNotificationTestEvent:
    result = property_service.test_notification_event(
        db, background_tasks, event=event, lr_number=lr_number,
    )
    _audit(
        db, request, "test_notification_event",
        f"Test event '{event}' sent to {result.matched_subscription_count} subscription(s)",
        new_values={"event": event, "lr_number": lr_number},
    )
    return result
