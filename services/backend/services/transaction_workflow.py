from datetime import datetime, timezone
from typing import Any, Dict

from services.backend.models.transaction import TransactionStatus, TransactionType, WorkflowState


class WorkflowError(ValueError):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def initialize_transfer_fields(transfer: Any) -> Dict[str, Any]:
    data = transfer.model_dump()
    data["type"] = TransactionType.TRANSFER
    data["workflow_state"] = (
        WorkflowState.ESCROW_PENDING if transfer.escrow_amount else WorkflowState.DRAFT
    )
    data["escrow_status"] = "Pending" if transfer.escrow_amount else "None"
    data["next_step"] = (
        "Awaiting escrow funding" if transfer.escrow_amount else "Provide transfer details"
    )
    return data


def apply_lawyer_decision(transaction: Any, approval: Any) -> Any:
    if transaction.workflow_state == WorkflowState.CANCELLED:
        raise WorkflowError("Cancelled transfers cannot be approved")

    if approval.action == "reject":
        transaction.status = TransactionStatus.REJECTED
        transaction.workflow_state = WorkflowState.CANCELLED
        transaction.lawyer_id = approval.lawyer_id
        transaction.legal_opinion = approval.legal_opinion
        transaction.approved_at = _utc_now()
        transaction.next_step = "Rejected by lawyer"
        return transaction

    if transaction.escrow_amount and transaction.workflow_state not in {
        WorkflowState.ESCROW_FUNDED,
        WorkflowState.ESCROW_PENDING,
    }:
        raise WorkflowError("Transfer must be in escrow review before legal approval")

    transaction.workflow_state = WorkflowState.REGISTRAR_PENDING
    transaction.lawyer_id = approval.lawyer_id
    transaction.legal_opinion = approval.legal_opinion
    transaction.approved_at = _utc_now()
    transaction.next_step = "Final Registrar verification"
    return transaction


def complete_registrar_transfer(transaction: Any) -> Any:
    if transaction.workflow_state != WorkflowState.REGISTRAR_PENDING:
        raise WorkflowError("Transfer must be approved by lawyer first")

    transaction.status = TransactionStatus.REGISTERED
    transaction.workflow_state = WorkflowState.COMPLETED
    transaction.escrow_status = "Released"
    transaction.next_step = "Transfer completed successfully"
    return transaction


def workflow_queue_state_for_role(role: str) -> WorkflowState:
    queue_map = {
        "clerk": WorkflowState.DRAFT,
        "surveyor": WorkflowState.SURVEY_PENDING,
        "registrar": WorkflowState.REGISTRAR_PENDING,
    }
    try:
        return queue_map[role.lower()]
    except KeyError as exc:
        raise WorkflowError(
            "Unsupported queue role. Use clerk, surveyor, or registrar.",
            status_code=400,
        ) from exc


def escalate_transaction(transaction: Any) -> Any:
    if transaction.workflow_state in {WorkflowState.COMPLETED, WorkflowState.CANCELLED}:
        raise WorkflowError("Completed or cancelled transactions cannot be escalated")

    transaction.priority = 3
    transaction.escalated_at = _utc_now()
    transaction.next_step = "Escalated to senior supervisor"
    return transaction


def advance_registrar_workflow(transaction: Any) -> Any:
    if transaction.workflow_state == WorkflowState.REGISTRAR_PENDING:
        transaction.workflow_state = WorkflowState.COMPLETED
        transaction.status = TransactionStatus.APPROVED
        transaction.next_step = "Workflow approved by registrar"
    else:
        transaction.workflow_state = WorkflowState.REGISTRAR_PENDING
        transaction.next_step = "Final Registrar verification"
    return transaction
