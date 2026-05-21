from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from sqlalchemy.orm import Session

from services.backend import schemas
from services.backend.api.deps import RoleChecker
from services.backend.core.database import get_db
from services.backend.models.user_role import UserRole
from services.backend.services import property_service, registry_service

router = APIRouter()
_auth = Depends(RoleChecker([
    UserRole.CLERK,
    UserRole.REGISTRAR,
    UserRole.ADMIN,
    UserRole.MINISTRY_OFFICIAL,
    UserRole.AUDITOR,
]))


@router.get(
    "/properties/{lr_number}",
    response_model=schemas.PropertyTitleLookup,
    dependencies=[_auth],
)
def certified_lookup_by_lr_number(
    lr_number: str,
    request: Request,
    db: Session = Depends(get_db),
):
    return property_service.lookup_by_lr_number(db, lr_number)


@router.get(
    "/titles/{title_number}",
    response_model=schemas.PropertyTitleLookup,
    dependencies=[_auth],
)
def certified_lookup_by_title_number(
    title_number: str,
    request: Request,
    db: Session = Depends(get_db),
):
    return property_service.lookup_by_title_number(db, title_number)


@router.post(
    "/ownership/verify",
    response_model=schemas.OwnershipVerificationResponse,
    dependencies=[_auth],
)
def certified_verify_ownership(
    body: schemas.OwnershipVerificationRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return property_service.verify_ownership(db, body)


@router.get(
    "/parcels/search",
    response_model=List[schemas.PropertyDescriptionSearchResult],
    dependencies=[_auth],
)
def certified_parcel_search(
    description: str = Query(..., min_length=2),
    region: Optional[str] = None,
    skip: int = 0,
    limit: int = Query(25, ge=1, le=100),
    request: Request = None,
    db: Session = Depends(get_db),
):
    return property_service.search_properties(db, description=description, region=region, skip=skip, limit=limit)


@router.post(
    "/official-documents/orders",
    response_model=schemas.OfficialDocumentOrder,
    dependencies=[_auth],
)
def order_official_document(
    order: schemas.OfficialDocumentOrderCreate,
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    return registry_service.order_official_document(db, order, background_tasks, request)


@router.get(
    "/official-documents/orders/{order_id}",
    response_model=schemas.OfficialDocumentOrder,
    dependencies=[_auth],
)
def get_official_document_order(
    order_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
):
    return property_service.get_official_document_order(db, order_id)


@router.get(
    "/official-documents/orders/{order_id}/access",
    dependencies=[_auth],
)
def access_official_document(
    order_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
):
    return registry_service.access_official_document(db, order_id, request)


@router.post(
    "/notifications/subscriptions",
    response_model=schemas.RegistryNotificationSubscription,
    dependencies=[_auth],
)
def subscribe_notifications(
    subscription: schemas.RegistryNotificationSubscriptionCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    return registry_service.subscribe_notifications(db, subscription, request)


@router.get(
    "/notifications/subscriptions",
    response_model=List[schemas.RegistryNotificationSubscription],
    dependencies=[_auth],
)
def list_notification_subscriptions(
    active_only: bool = True,
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    request: Request = None,
    db: Session = Depends(get_db),
):
    return registry_service.list_subscriptions(db, active_only, request, skip=skip, limit=limit)


@router.delete(
    "/notifications/subscriptions/{subscription_id}",
    dependencies=[_auth],
)
def cancel_notification_subscription(
    subscription_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
):
    return registry_service.cancel_subscription(db, subscription_id, request)


@router.post(
    "/notifications/events/test",
    response_model=schemas.RegistryNotificationTestEvent,
    dependencies=[_auth],
)
def test_notification_event(
    background_tasks: BackgroundTasks,
    event: str = "title.changed",
    lr_number: Optional[str] = None,
    request: Request = None,
    db: Session = Depends(get_db),
):
    return registry_service.test_notification_event(
        db, background_tasks, event=event, lr_number=lr_number, request=request,
    )


@router.get(
    "/proprietors/{parcel_id}",
    dependencies=[_auth],
)
def get_proprietors(
    parcel_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
):
    return registry_service.get_proprietors(db, parcel_id, request)
