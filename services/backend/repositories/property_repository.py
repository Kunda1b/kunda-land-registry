from typing import List, Optional
from uuid import UUID

from sqlalchemy import or_
from sqlalchemy.orm import Session

from services.backend import models
from services.backend.models.registry_service import LandChargeStatus, NotificationChannel
from services.backend.repositories import BaseRepository


class LandChargeRepository(BaseRepository[models.LandCharge]):
    def __init__(self, db: Session):
        super().__init__(models.LandCharge, db)

    def search(
        self,
        lr_number: Optional[str] = None,
        title_number: Optional[str] = None,
        creditor_name: Optional[str] = None,
        debtor_name: Optional[str] = None,
        status: Optional[LandChargeStatus] = None,
    ) -> List[models.LandCharge]:
        query = self.db.query(self.model)
        if lr_number:
            query = query.join(
                models.LandParcel,
                models.LandCharge.parcel_id == models.LandParcel.id,
            ).filter(models.LandParcel.lr_number == lr_number)
        if title_number:
            query = query.join(
                models.TitleDeed,
                models.LandCharge.title_id == models.TitleDeed.id,
            ).filter(models.TitleDeed.title_number == title_number)
        if creditor_name:
            query = query.filter(models.LandCharge.creditor_name.ilike(f"%{creditor_name}%"))
        if debtor_name:
            query = query.filter(models.LandCharge.debtor_name.ilike(f"%{debtor_name}%"))
        if status:
            query = query.filter(models.LandCharge.status == status)
        return query.order_by(models.LandCharge.registration_date.desc()).all()

    def list_by_parcel(self, parcel_id: UUID, active_only: bool = True) -> List[models.LandCharge]:
        query = self.db.query(self.model).filter(models.LandCharge.parcel_id == parcel_id)
        if active_only:
            query = query.filter(models.LandCharge.status == LandChargeStatus.ACTIVE)
        return query.order_by(models.LandCharge.registration_date.desc()).all()

    def list_by_title(self, title_id: UUID, active_only: bool = True) -> List[models.LandCharge]:
        query = self.db.query(self.model).filter(models.LandCharge.title_id == title_id)
        if active_only:
            query = query.filter(models.LandCharge.status == LandChargeStatus.ACTIVE)
        return query.order_by(models.LandCharge.registration_date.desc()).all()


class OfficialDocumentOrderRepository(BaseRepository[models.OfficialDocumentOrder]):
    def __init__(self, db: Session):
        super().__init__(models.OfficialDocumentOrder, db)

    def list_by_parcel(self, parcel_id: UUID) -> List[models.OfficialDocumentOrder]:
        return (
            self.db.query(self.model)
            .filter(models.OfficialDocumentOrder.parcel_id == parcel_id)
            .order_by(models.OfficialDocumentOrder.created_at.desc())
            .all()
        )

    def list_by_title(self, title_id: UUID) -> List[models.OfficialDocumentOrder]:
        return (
            self.db.query(self.model)
            .filter(models.OfficialDocumentOrder.title_id == title_id)
            .order_by(models.OfficialDocumentOrder.created_at.desc())
            .all()
        )


class RegistryNotificationSubscriptionRepository(BaseRepository[models.RegistryNotificationSubscription]):
    def __init__(self, db: Session):
        super().__init__(models.RegistryNotificationSubscription, db)

    def list_active(self) -> List[models.RegistryNotificationSubscription]:
        return (
            self.db.query(self.model)
            .filter(models.RegistryNotificationSubscription.is_active == True)
            .order_by(models.RegistryNotificationSubscription.created_at.desc())
            .all()
        )

    def find_matching_subscriptions(
        self,
        event: str,
        lr_number: Optional[str] = None,
    ) -> List[models.RegistryNotificationSubscription]:
        query = self.db.query(self.model).filter(
            models.RegistryNotificationSubscription.is_active == True,
            models.RegistryNotificationSubscription.events.contains([event]),
        )
        if lr_number:
            query = query.filter(models.RegistryNotificationSubscription.lr_number == lr_number)
        return query.all()

    def cancel(self, subscription_id: UUID) -> models.RegistryNotificationSubscription:
        subscription = self.get_or_fail(
            subscription_id,
            detail="Notification subscription not found",
        )
        subscription.is_active = False
        self.db.commit()
        return subscription


class ParcelRepository(BaseRepository[models.LandParcel]):
    def __init__(self, db: Session):
        super().__init__(models.LandParcel, db)

    def search_by_description(
        self,
        pattern: str,
        region: Optional[str] = None,
        limit: int = 25,
    ) -> List[models.LandParcel]:
        query = self.db.query(self.model).filter(
            or_(
                models.LandParcel.physical_address.ilike(pattern),
                models.LandParcel.lr_number.ilike(pattern),
                models.LandParcel.jurisdiction_code.ilike(pattern),
            )
        )
        if region:
            query = query.filter(models.LandParcel.region == region)
        return query.limit(limit).all()

    def get_by_lr_number(self, lr_number: str) -> Optional[models.LandParcel]:
        return self.db.query(self.model).filter(models.LandParcel.lr_number == lr_number).first()

    def resolve_by_id_or_lr(self, id_or_lr: str) -> Optional[models.LandParcel]:
        query = self.db.query(self.model)
        try:
            uuid_val = UUID(id_or_lr)
            return query.filter(models.LandParcel.id == uuid_val).first()
        except ValueError:
            return query.filter(models.LandParcel.lr_number == id_or_lr.upper()).first()


class OwnerRepository(BaseRepository[models.Owner]):
    def __init__(self, db: Session):
        super().__init__(models.Owner, db)

    def find_current_owners_by_parcel(self, parcel_id: UUID) -> List[models.Owner]:
        return (
            self.db.query(models.Owner)
            .join(
                models.OwnershipHistory,
                models.OwnershipHistory.owner_id == models.Owner.id,
            )
            .filter(
                models.OwnershipHistory.parcel_id == parcel_id,
                models.OwnershipHistory.valid_to.is_(None),
            )
            .all()
        )
