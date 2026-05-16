from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from services.backend.models.transaction import Transaction, TransactionStatus, TransactionType, WorkflowState
from services.backend.repositories import BaseRepository


class TransferRepository(BaseRepository[Transaction]):
    def __init__(self, db: Session) -> None:
        super().__init__(Transaction, db)

    def list_transactions(
        self,
        type: Optional[TransactionType] = None,
        status: Optional[TransactionStatus] = None,
        workflow_state: Optional[WorkflowState] = None,
        parcel_id: Optional[UUID] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Transaction]:
        query = self.db.query(Transaction)
        if type is not None:
            query = query.filter(Transaction.type == type)
        if status is not None:
            query = query.filter(Transaction.status == status)
        if workflow_state is not None:
            query = query.filter(Transaction.workflow_state == workflow_state)
        if parcel_id is not None:
            query = query.filter(Transaction.parcel_id == parcel_id)
        return query.offset(skip).limit(limit).all()
