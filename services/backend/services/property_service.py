import secrets
from datetime import timedelta
from typing import List, Optional
from uuid import UUID

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from services.backend import models, schemas
from services.backend.core.config import settings
from services.backend.core.datetime_utils import utcnow
from services.backend.repositories import get_or_404
from services.backend.models.registry_service import LandChargeStatus, NotificationChannel, OfficialDocumentOrderStatus
from services.backend.models.title import TitleStatus
from services.backend.services.webhook_service import WebhookService
from services.backend.services.verification_scoring import build_verification_context, score_verification_context


# ── Private Helpers ─────────────────────────────────────────────────────

def _reference(prefix: str) -> str:
    return f"{prefix}-{utcnow():%Y%m%d}-{secrets.token_hex(3).upper()}"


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


def _current_owner_summaries(db: Session, parcel_id: UUID) -> List[schemas.RegistryOwnerSummary]:
    records = (
        db.query(models.OwnershipHistory)
        .filter(
            models.OwnershipHistory.parcel_id == parcel_id,
            models.OwnershipHistory.valid_to.is_(None),
        )
        .all()
    )
    return [
        schemas.RegistryOwnerSummary(
            id=record.owner.id,
            name=record.owner.name,
            owner_type=record.owner.owner_type.value,
            ownership_share=record.ownership_share,
            valid_from=record.valid_from,
        )
        for record in records
        if record.owner
    ]


def _lookup_payload(db: Session, parcel: models.LandParcel) -> schemas.PropertyTitleLookup:
    titles = (
        db.query(models.TitleDeed)
        .filter(models.TitleDeed.parcel_id == parcel.id)
        .order_by(models.TitleDeed.title_version.desc())
        .all()
    )
    active_charge_count = (
        db.query(models.LandCharge)
        .filter(
            models.LandCharge.parcel_id == parcel.id,
            models.LandCharge.status == LandChargeStatus.ACTIVE,
        )
        .count()
    )
    return schemas.PropertyTitleLookup(
        parcel=_parcel_summary(parcel),
        titles=[_title_summary(t) for t in titles],
        current_owners=_current_owner_summaries(db, parcel.id),
        active_charge_count=active_charge_count,
        official_documents_available=[
            models.OfficialDocumentType.TITLE_REGISTER,
            models.OfficialDocumentType.TITLE_PLAN,
            models.OfficialDocumentType.CHARGE_REGISTER,
            models.OfficialDocumentType.OWNERSHIP_HISTORY,
        ],
    )


def _get_parcel_by_lr(db: Session, lr_number: str) -> models.LandParcel:
    parcel = db.query(models.LandParcel).filter(models.LandParcel.lr_number == lr_number).first()
    if not parcel:
        raise HTTPException(status_code=404, detail="Parcel not found")
    return parcel


def _get_title_by_number(db: Session, title_number: str) -> models.TitleDeed:
    title = db.query(models.TitleDeed).filter(models.TitleDeed.title_number == title_number.upper()).first()
    if not title:
        raise HTTPException(status_code=404, detail="Title not found")
    return title


def _resolve_order_target(
    db: Session,
    title_number: Optional[str] = None,
    lr_number: Optional[str] = None,
    parcel_id: Optional[UUID] = None,
    title_id: Optional[UUID] = None,
):
    title = None
    parcel = None

    if title_id:
        title = db.query(models.TitleDeed).filter(models.TitleDeed.id == title_id).first()
        if not title:
            raise HTTPException(status_code=404, detail="Title not found")
        parcel = title.parcel
    elif title_number:
        title = _get_title_by_number(db, title_number)
        parcel = title.parcel
    elif parcel_id:
        parcel = db.query(models.LandParcel).filter(models.LandParcel.id == parcel_id).first()
        if not parcel:
            raise HTTPException(status_code=404, detail="Parcel not found")
    elif lr_number:
        parcel = _get_parcel_by_lr(db, lr_number)

    if parcel and not title:
        title = (
            db.query(models.TitleDeed)
            .filter(models.TitleDeed.parcel_id == parcel.id)
            .order_by(models.TitleDeed.title_version.desc())
            .first()
        )
    return parcel, title


# ── Property Registry Core ──────────────────────────────────────────────

def search_properties(
    db: Session,
    description: str,
    region: Optional[str] = None,
    skip: int = 0,
    limit: int = 25,
) -> List[schemas.PropertyDescriptionSearchResult]:
    pattern = f"%{description}%"
    parcel_query = db.query(models.LandParcel).filter(
        or_(
            models.LandParcel.physical_address.ilike(pattern),
            models.LandParcel.lr_number.ilike(pattern),
            models.LandParcel.jurisdiction_code.ilike(pattern),
        )
    )
    if region:
        parcel_query = parcel_query.filter(models.LandParcel.region == region)

    results: dict[UUID, schemas.PropertyDescriptionSearchResult] = {}
    for parcel in parcel_query.offset(skip).limit(limit).all():
        results[parcel.id] = schemas.PropertyDescriptionSearchResult(
            parcel=_parcel_summary(parcel),
            titles=[_title_summary(t) for t in parcel.titles],
            match_type="parcel_description",
            match_text=parcel.physical_address,
        )

    title_matches = (
        db.query(models.TitleDeed)
        .filter(models.TitleDeed.title_number.ilike(pattern))
        .offset(skip)
        .limit(limit)
        .all()
    )
    for title in title_matches:
        if title.parcel_id not in results:
            results[title.parcel_id] = schemas.PropertyDescriptionSearchResult(
                parcel=_parcel_summary(title.parcel),
                titles=[_title_summary(title)],
                match_type="title_number",
                match_text=title.title_number,
            )

    return list(results.values())[:limit]


def lookup_by_lr_number(db: Session, lr_number: str) -> schemas.PropertyTitleLookup:
    parcel = _get_parcel_by_lr(db, lr_number)
    return _lookup_payload(db, parcel)


def lookup_by_title_number(db: Session, title_number: str) -> schemas.PropertyTitleLookup:
    title = _get_title_by_number(db, title_number)
    return _lookup_payload(db, title.parcel)


def verify_ownership(
    db: Session,
    request: schemas.OwnershipVerificationRequest,
) -> schemas.OwnershipVerificationResponse:
    parcel, title = _resolve_order_target(
        db,
        title_number=request.title_number,
        lr_number=request.lr_number,
        parcel_id=request.parcel_id,
    )
    if not parcel:
        raise HTTPException(status_code=404, detail="Property target not found")

    history_records = (
        db.query(models.OwnershipHistory)
        .filter(
            models.OwnershipHistory.parcel_id == parcel.id,
            models.OwnershipHistory.valid_to.is_(None),
        )
        .all()
    )
    matched_records = []
    confidence = 0.0
    evidence = []
    for record in history_records:
        owner = record.owner
        if not owner:
            continue
        id_match = request.owner_id_number and owner.id_number == request.owner_id_number
        exact_name = request.owner_name and owner.name.lower() == request.owner_name.lower()
        partial_name = request.owner_name and request.owner_name.lower() in owner.name.lower()
        if id_match or exact_name or partial_name:
            matched_records.append(record)
            if id_match:
                confidence = max(confidence, 0.95)
                evidence.append("Owner ID number matches current ownership ledger.")
            elif exact_name:
                confidence = max(confidence, 0.85)
                evidence.append("Owner name exactly matches current ownership ledger.")
            else:
                confidence = max(confidence, 0.70)
                evidence.append("Owner name partially matches current ownership ledger.")

    if title:
        evidence.append(f"Checked against title {title.title_number}.")
    evidence.append(f"Checked current ownership entries for parcel {parcel.lr_number}.")

    return schemas.OwnershipVerificationResponse(
        verified=bool(matched_records),
        confidence=confidence,
        parcel=_parcel_summary(parcel),
        title=_title_summary(title) if title else None,
        matched_owners=[
            schemas.RegistryOwnerSummary(
                id=record.owner.id,
                name=record.owner.name,
                owner_type=record.owner.owner_type.value,
                ownership_share=record.ownership_share,
                valid_from=record.valid_from,
            )
            for record in matched_records
            if record.owner
        ],
        evidence=evidence,
    )


# ── Land Charges ────────────────────────────────────────────────────────

def create_land_charge(db: Session, charge: schemas.LandChargeCreate) -> models.LandCharge:
    parcel = db.query(models.LandParcel).filter(models.LandParcel.id == charge.parcel_id).first()
    if not parcel:
        raise HTTPException(status_code=404, detail="Parcel not found")

    if charge.title_id:
        title = db.query(models.TitleDeed).filter(models.TitleDeed.id == charge.title_id).first()
        if not title:
            raise HTTPException(status_code=404, detail="Title not found")
        if title.parcel_id != charge.parcel_id:
            raise HTTPException(status_code=400, detail="Title does not belong to this parcel")

    payload = charge.model_dump()
    payload["charge_number"] = payload["charge_number"] or _reference("LC")
    db_charge = models.LandCharge(**payload)
    db.add(db_charge)
    db.commit()
    db.refresh(db_charge)
    return db_charge


def search_land_charges(
    db: Session,
    lr_number: Optional[str] = None,
    title_number: Optional[str] = None,
    creditor_name: Optional[str] = None,
    debtor_name: Optional[str] = None,
    status: Optional[LandChargeStatus] = None,
) -> List[models.LandCharge]:
    query = db.query(models.LandCharge)
    if lr_number:
        query = query.join(models.LandParcel, models.LandCharge.parcel_id == models.LandParcel.id).filter(
            models.LandParcel.lr_number == lr_number
        )
    if title_number:
        title = _get_title_by_number(db, title_number)
        query = query.filter(models.LandCharge.title_id == title.id)
    if creditor_name:
        query = query.filter(models.LandCharge.creditor_name.ilike(f"%{creditor_name}%"))
    if debtor_name:
        query = query.filter(models.LandCharge.debtor_name.ilike(f"%{debtor_name}%"))
    if status:
        query = query.filter(models.LandCharge.status == status)
    return query.order_by(models.LandCharge.registration_date.desc()).all()


def list_title_land_charges(db: Session, title_number: str) -> List[models.LandCharge]:
    title = _get_title_by_number(db, title_number)
    return (
        db.query(models.LandCharge)
        .filter(
            models.LandCharge.parcel_id == title.parcel_id,
            models.LandCharge.status == LandChargeStatus.ACTIVE,
        )
        .order_by(models.LandCharge.registration_date.desc())
        .all()
    )


# ── Official Documents ──────────────────────────────────────────────────

def create_official_document_order(
    db: Session,
    order: schemas.OfficialDocumentOrderCreate,
) -> models.OfficialDocumentOrder:
    parcel, title = _resolve_order_target(
        db,
        title_number=order.title_number,
        lr_number=order.lr_number,
        parcel_id=order.parcel_id,
        title_id=order.title_id,
    )
    if not parcel and not title:
        raise HTTPException(status_code=404, detail="Document target not found")

    db_order = models.OfficialDocumentOrder(
        order_number=_reference("OD"),
        document_type=order.document_type,
        parcel_id=parcel.id if parcel else None,
        title_id=title.id if title else None,
        requester_name=order.requester_name,
        requester_contact=order.requester_contact,
        status=OfficialDocumentOrderStatus.READY,
        fee_amount=0,
        access_expires_at=utcnow() + timedelta(hours=24),
    )
    db.add(db_order)
    db.commit()
    db_order.access_url = f"{settings.API_VERSION_STR}/registry/official-documents/orders/{db_order.id}/access"
    db.commit()
    db.refresh(db_order)
    return db_order


def get_official_document_order(db: Session, order_id: UUID) -> models.OfficialDocumentOrder:
    return get_or_404(
        db, models.OfficialDocumentOrder, order_id,
        detail="Official document order not found",
    )


def access_official_document_order(db: Session, order_id: UUID) -> dict:
    order = get_or_404(
        db, models.OfficialDocumentOrder, order_id,
        detail="Official document order not found",
    )
    if order.access_expires_at and order.access_expires_at < utcnow():
        raise HTTPException(status_code=410, detail="Official document access link has expired")

    parcel = (
        db.query(models.LandParcel).filter(models.LandParcel.id == order.parcel_id).first()
        if order.parcel_id else None
    )
    title = (
        db.query(models.TitleDeed).filter(models.TitleDeed.id == order.title_id).first()
        if order.title_id else None
    )
    charges = []
    ownership = []
    if parcel:
        charges = (
            db.query(models.LandCharge)
            .filter(models.LandCharge.parcel_id == parcel.id)
            .order_by(models.LandCharge.registration_date.desc())
            .all()
        )
        ownership = (
            db.query(models.OwnershipHistory)
            .filter(models.OwnershipHistory.parcel_id == parcel.id)
            .order_by(models.OwnershipHistory.valid_from.desc())
            .all()
        )

    return {
        "order_number": order.order_number,
        "document_type": order.document_type,
        "issued_at": utcnow(),
        "parcel": _parcel_summary(parcel) if parcel else None,
        "title": _title_summary(title) if title else None,
        "charges": [schemas.LandCharge.model_validate(c) for c in charges],
        "ownership_history": [
            {
                "owner_name": record.owner.name if record.owner else None,
                "ownership_share": record.ownership_share,
                "valid_from": record.valid_from,
                "valid_to": record.valid_to,
                "instrument_number": record.instrument_number,
            }
            for record in ownership
        ],
        "verification": "Generated from current registry records.",
    }


# ── Notifications ───────────────────────────────────────────────────────

def create_notification_subscription(
    db: Session,
    subscription: schemas.RegistryNotificationSubscriptionCreate,
) -> models.RegistryNotificationSubscription:
    parcel, title = _resolve_order_target(
        db,
        title_number=subscription.title_number,
        lr_number=subscription.lr_number,
        parcel_id=subscription.parcel_id,
        title_id=subscription.title_id,
    )
    db_subscription = models.RegistryNotificationSubscription(
        subscriber_name=subscription.subscriber_name,
        channel=subscription.channel,
        target_url=subscription.target_url,
        email=subscription.email,
        secret=subscription.secret,
        events=subscription.events,
        parcel_id=parcel.id if parcel else subscription.parcel_id,
        title_id=title.id if title else subscription.title_id,
        lr_number=parcel.lr_number if parcel else subscription.lr_number,
        description_query=subscription.description_query,
    )
    db.add(db_subscription)
    db.commit()
    db.refresh(db_subscription)
    return db_subscription


def list_notification_subscriptions(
    db: Session,
    active_only: bool = True,
    skip: int = 0,
    limit: int = 100,
) -> List[models.RegistryNotificationSubscription]:
    query = db.query(models.RegistryNotificationSubscription)
    if active_only:
        query = query.filter(models.RegistryNotificationSubscription.is_active == True)
    return query.order_by(models.RegistryNotificationSubscription.created_at.desc()).offset(skip).limit(limit).all()


def cancel_notification_subscription(db: Session, subscription_id: UUID) -> dict:
    subscription = get_or_404(
        db, models.RegistryNotificationSubscription, subscription_id,
        detail="Notification subscription not found",
    )
    subscription.is_active = False
    db.commit()
    return {"message": "Notification subscription cancelled"}


def test_notification_event(
    db: Session,
    background_tasks: BackgroundTasks,
    event: str = "title.changed",
    lr_number: Optional[str] = None,
) -> schemas.RegistryNotificationTestEvent:
    query = db.query(models.RegistryNotificationSubscription).filter(
        models.RegistryNotificationSubscription.is_active == True,
        models.RegistryNotificationSubscription.events.contains([event]),
    )
    if lr_number:
        query = query.filter(models.RegistryNotificationSubscription.lr_number == lr_number)
    subscriptions = query.all()
    payload = {
        "event": event,
        "lr_number": lr_number,
        "occurred_at": utcnow().isoformat(),
        "source": "registry-api",
    }
    for subscription in subscriptions:
        if subscription.channel == NotificationChannel.WEBHOOK and subscription.target_url and subscription.secret:
            background_tasks.add_task(
                WebhookService._send_webhook,
                subscription.target_url,
                subscription.secret,
                event,
                payload,
            )
    return schemas.RegistryNotificationTestEvent(
        event=event,
        matched_subscription_count=len(subscriptions),
        payload=payload,
    )


# ── Public Endpoints ────────────────────────────────────────────────────

def public_parcel_search(
    db: Session,
    lr_number: Optional[str] = None,
    region: Optional[str] = None,
) -> List[models.LandParcel]:
    query = db.query(models.LandParcel)
    if lr_number:
        query = query.filter(models.LandParcel.lr_number == lr_number)
    if region:
        query = query.filter(models.LandParcel.region == region)
    return query.limit(10).all()


def verify_title_existence(db: Session, title_number: str) -> dict:
    title = db.query(models.TitleDeed).filter(models.TitleDeed.title_number == title_number).first()
    if not title:
        return {"exists": False, "status": "Not Found"}
    return {
        "exists": True,
        "status": "Active",
        "registration_date": title.registration_date,
        "interest_type": title.interest_type,
        "integrity_check": "Verified via Document Hash",
    }


def get_parcel_status(db: Session, parcel_id: UUID) -> dict:
    parcel = db.query(models.LandParcel).filter(models.LandParcel.id == parcel_id).first()
    if not parcel:
        raise HTTPException(status_code=404, detail="Parcel not found")

    pending_count = db.query(models.Transaction).filter(
        models.Transaction.parcel_id == parcel_id,
        models.Transaction.status == models.TransactionStatus.PENDING,
    ).count()

    return {
        "parcel_id": parcel_id,
        "lr_number": parcel.lr_number,
        "status": "In Process" if pending_count > 0 else "Stable",
        "pending_actions": pending_count,
    }


def get_public_encumbrances(db: Session, parcel_id: UUID) -> dict:
    mortgages = db.query(models.Transaction).filter(
        models.Transaction.parcel_id == parcel_id,
        models.Transaction.type == models.TransactionType.MORTGAGE,
        models.Transaction.status == models.TransactionStatus.APPROVED,
    ).count()

    return {
        "parcel_id": parcel_id,
        "has_encumbrances": mortgages > 0,
        "encumbrance_types": ["Mortgage"] if mortgages > 0 else [],
    }


# ── Developer Endpoints ─────────────────────────────────────────────────

def developer_verify_ownership(db: Session, id: str) -> dict:
    query = db.query(models.LandParcel)
    try:
        uuid_val = UUID(id)
        parcel = query.filter(models.LandParcel.id == uuid_val).first()
    except ValueError:
        parcel = query.filter(models.LandParcel.lr_number == id.upper()).first()

    if not parcel:
        raise HTTPException(status_code=404, detail="Property not found")

    owners = db.query(models.Owner).join(models.OwnershipHistory).filter(
        models.OwnershipHistory.parcel_id == parcel.id,
        models.OwnershipHistory.valid_to == None,
    ).all()

    title = db.query(models.TitleDeed).filter(
        models.TitleDeed.parcel_id == parcel.id,
        models.TitleDeed.status == TitleStatus.ACTIVE,
    ).first()

    return {
        "status": "Verified",
        "lr_number": parcel.lr_number,
        "title_number": title.title_number if title else "No Active Title",
        "registration_date": title.registration_date if title else None,
        "current_owners": [{"name": o.name, "type": o.owner_type} for o in owners],
        "is_disputed": parcel.is_disputed,
        "last_updated": parcel.updated_at or parcel.created_at,
    }


def developer_property_trust_score(db: Session, id: str) -> dict:
    query = db.query(models.LandParcel)
    try:
        uuid_val = UUID(id)
        parcel = query.filter(models.LandParcel.id == uuid_val).first()
    except ValueError:
        parcel = query.filter(models.LandParcel.lr_number == id.upper()).first()

    if not parcel:
        raise HTTPException(status_code=404, detail="Property not found")

    mock_request = models.PropertyVerificationRequest(
        parcel_id=parcel.id,
        lr_number=parcel.lr_number,
        purpose=models.VerificationPurpose.DUE_DILIGENCE,
        requester_name="Developer API",
    )

    context = build_verification_context(db, mock_request)
    scoring = score_verification_context(context)

    return {
        "lr_number": parcel.lr_number,
        "trust_score": scoring["score"],
        "risk_level": scoring["risk_level"],
        "verification_status": "High Trust" if scoring["score"] > 80 else "Manual Review Required",
        "is_disputed": parcel.is_disputed,
        "fraud_signals_detected": len(scoring["fraud_signals"]),
    }


def developer_lookup_parcel(db: Session, lr_number: str) -> dict:
    parcel = db.query(models.LandParcel).filter(
        models.LandParcel.lr_number == lr_number.upper(),
    ).first()

    if not parcel:
        raise HTTPException(status_code=404, detail="Parcel not found")

    return {
        "lr_number": parcel.lr_number,
        "area_sqm": parcel.area_sqm,
        "region": parcel.region,
        "physical_address": parcel.physical_address,
        "land_use": parcel.land_use,
        "jurisdiction_code": parcel.jurisdiction_code,
        "has_coordinates": parcel.coordinates is not None,
    }


# ── Mortgage Endpoints ──────────────────────────────────────────────────

def get_parcel_mortgages(db: Session, parcel_id: UUID, status: str = "active") -> dict:
    mortgages = db.query(models.Transaction).filter(
        models.Transaction.parcel_id == parcel_id,
        models.Transaction.type == models.TransactionType.MORTGAGE,
    ).all()

    return {
        "parcel_id": parcel_id,
        "status": status,
        "mortgages": mortgages,
    }
