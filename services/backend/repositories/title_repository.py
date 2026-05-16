from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from services.backend.models.title import TitleDeed
from services.backend.repositories import BaseRepository


class TitleRepository(BaseRepository[TitleDeed]):
    def __init__(self, db: Session):
        super().__init__(TitleDeed, db)

    def get_by_title_number(self, title_number: str) -> Optional[TitleDeed]:
        return self.db.query(TitleDeed).filter(
            TitleDeed.title_number == title_number
        ).first()

    def get_by_parcel(self, parcel_id: UUID) -> List[TitleDeed]:
        return self.db.query(TitleDeed).filter(
            TitleDeed.parcel_id == parcel_id
        ).order_by(TitleDeed.title_version.desc()).all()

    def get_latest_by_parcel(self, parcel_id: UUID) -> Optional[TitleDeed]:
        return self.db.query(TitleDeed).filter(
            TitleDeed.parcel_id == parcel_id
        ).order_by(TitleDeed.title_version.desc()).first()

    def get_version_chain(self, title_id: UUID) -> List[TitleDeed]:
        chain = []
        current = self.get_or_fail(title_id)
        while current:
            chain.append(current)
            if current.previous_title_id:
                current = self.get(current.previous_title_id)
            else:
                current = None
        return chain
