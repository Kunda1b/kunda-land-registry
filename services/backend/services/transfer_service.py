import hashlib
from datetime import timedelta
from typing import List, Optional
from uuid import UUID

from fastapi import BackgroundTasks, Request
from sqlalchemy.orm import Session

from services.backend import models, schemas
from services.backend.core.datetime_utils import utcnow
from services.backend.core.hashing import calculate_record_hash
from services.backend.models.ownership_history import OwnershipHistory
from services.backend.models.title import InterestType, TitleDeed, TitleStatus
from services.backend.models.transaction import Transaction, TransactionStatus, TransactionType, WorkflowState
from services.backend.repositories import get_or_404
from services.backend.repositories.transfer_repository import TransferRepository
from services.backend.services.transaction_workflow import (
    WorkflowError,
    advance_registrar_workflow,
    complete_registrar_transfer,
    escalate_transaction,
    workflow_queue_state_for_role,
)
from services.backend.services.webhook_service import WebhookService


class TransferService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = TransferRepository(db)

    def create_transaction(
        self,
        transaction_in: schemas.TransactionCreate,
        background_tasks: BackgroundTasks,
        request: Request,
    ) -> Transaction:
        due_date = utcnow() + timedelta(days=7)
        db_transaction = Transaction(
            **transaction_in.model_dump(),
            workflow_state=WorkflowState.DRAFT,
            next_step="Initial submission",
            due_at=due_date,
            priority=1,
        )
        self.db.add(db_transaction)
        self.db.commit()
        self.db.refresh(db_transaction)

        background_tasks.add_task(
            WebhookService.dispatch_event,
            "transaction.created",
            {"id": str(db_transaction.id), "type": db_transaction.type},
            getattr(request.state, "request_id", None),
        )

        return db_transaction

    def list_transactions(
        self,
        type: Optional[TransactionType] = None,
        status: Optional[TransactionStatus] = None,
        workflow_state: Optional[WorkflowState] = None,
        parcel_id: Optional[UUID] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Transaction]:
        return self.repo.list_transactions(
            type=type,
            status=status,
            workflow_state=workflow_state,
            parcel_id=parcel_id,
            skip=skip,
            limit=limit,
        )

    def get_transaction(self, id: UUID) -> Transaction:
        return get_or_404(self.db, Transaction, id, "Transaction not found")

    def approve_transaction(self, id: UUID) -> Transaction:
        db_transaction = get_or_404(self.db, Transaction, id, "Transaction not found")
        if db_transaction.status != TransactionStatus.PENDING:
            raise WorkflowError("Only pending transactions can be approved")

        db_transaction.status = TransactionStatus.APPROVED
        db_transaction.record_hash = calculate_record_hash({
            "id": str(db_transaction.id),
            "type": db_transaction.type,
            "status": db_transaction.status,
            "parcel_id": str(db_transaction.parcel_id),
            "parties": db_transaction.parties,
        })
        self.db.commit()
        self.db.refresh(db_transaction)
        return db_transaction

    def register_transaction(self, id: UUID) -> Transaction:
        db_transaction = get_or_404(self.db, Transaction, id, "Transaction not found")
        if db_transaction.status != TransactionStatus.APPROVED:
            raise WorkflowError("Transaction must be approved before registration")

        if db_transaction.type == TransactionType.TRANSFER:
            db_transaction.status = TransactionStatus.REGISTERED
            db_transaction.record_hash = calculate_record_hash({
                "id": str(db_transaction.id),
                "type": db_transaction.type,
                "status": db_transaction.status,
                "parcel_id": str(db_transaction.parcel_id),
                "parties": db_transaction.parties,
            })

        self.db.commit()
        self.db.refresh(db_transaction)
        return db_transaction

    def get_workflow_queue(self, role: str, skip: int = 0, limit: int = 100) -> List[Transaction]:
        queue_state = workflow_queue_state_for_role(role)
        return (
            self.db.query(Transaction)
            .filter(Transaction.workflow_state == queue_state)
            .order_by(Transaction.priority.desc(), Transaction.due_at.asc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def escalate_transaction(
        self,
        id: UUID,
        background_tasks: BackgroundTasks,
        request: Request,
    ) -> Transaction:
        transaction = get_or_404(self.db, Transaction, id, "Transaction not found")
        escalate_transaction(transaction)
        self.db.commit()
        self.db.refresh(transaction)

        background_tasks.add_task(
            WebhookService.dispatch_event,
            "workflow.escalated",
            {"id": str(transaction.id), "priority": transaction.priority},
            getattr(request.state, "request_id", None),
        )

        return transaction

    def approve_workflow(
        self,
        id: UUID,
        background_tasks: BackgroundTasks,
        request: Request,
    ) -> Transaction:
        transaction = get_or_404(self.db, Transaction, id, "Transaction not found")
        previous_state = transaction.workflow_state
        advance_registrar_workflow(transaction)

        if previous_state == WorkflowState.REGISTRAR_PENDING:
            background_tasks.add_task(
                WebhookService.dispatch_event,
                "transaction.approved",
                {"id": str(transaction.id), "status": "APPROVED"},
                getattr(request.state, "request_id", None),
            )

        self.db.commit()
        self.db.refresh(transaction)
        return transaction

    def complete_transfer(self, id: UUID) -> Transaction:
        transfer = get_or_404(self.db, Transaction, id, "Transfer not found")
        complete_registrar_transfer(transfer)

        old_title = (
            self.db.query(TitleDeed)
            .filter(
                TitleDeed.parcel_id == transfer.parcel_id,
                TitleDeed.status == TitleStatus.ACTIVE,
            )
            .first()
        )

        self.db.query(OwnershipHistory).filter(
            OwnershipHistory.parcel_id == transfer.parcel_id,
            OwnershipHistory.valid_to == None,
        ).update({"valid_to": utcnow().date()})

        grantees = transfer.parties.get("grantees", [])
        new_title_number = f"T-{hashlib.sha256(str(id).encode()).hexdigest()[:8].upper()}"

        new_title = TitleDeed(
            title_number=new_title_number,
            registration_date=utcnow().date(),
            interest_type=old_title.interest_type if old_title else InterestType.FREEHOLD,
            parcel_id=transfer.parcel_id,
            previous_title_id=old_title.id if old_title else None,
            title_version=(old_title.title_version + 1) if old_title else 1,
            status=TitleStatus.ACTIVE,
            current_owner_id=grantees[0] if grantees else None,
        )
        self.db.add(new_title)
        self.db.flush()

        for owner_id in grantees:
            history = OwnershipHistory(
                parcel_id=transfer.parcel_id,
                owner_id=owner_id,
                title_id=new_title.id,
                valid_from=utcnow().date(),
                change_reason="Transfer of Ownership",
            )
            self.db.add(history)

        if old_title:
            old_title.status = TitleStatus.CANCELLED

        self.db.commit()
        self.db.refresh(transfer)
        return transfer
