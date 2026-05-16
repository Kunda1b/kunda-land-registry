from types import SimpleNamespace
from uuid import uuid4

import pytest

from services.backend.models.transaction import TransactionStatus, TransactionType, WorkflowState
from services.backend.schemas.transaction import TransactionCreate
from services.backend.services.transaction_workflow import (
    WorkflowError,
    advance_registrar_workflow,
    apply_lawyer_decision,
    complete_registrar_transfer,
    escalate_transaction,
    initialize_transfer_fields,
    workflow_queue_state_for_role,
)


def _approval(action: str = "approve") -> SimpleNamespace:
    return SimpleNamespace(
        action=action,
        lawyer_id=uuid4(),
        legal_opinion="Ownership chain reviewed and acceptable.",
    )


def test_transfer_create_contract_requires_distinct_parties() -> None:
    owner_id = uuid4()
    with pytest.raises(ValueError, match="different parties"):
        TransactionCreate(
            type=TransactionType.TRANSFER,
            parcel_id=uuid4(),
            parties={"grantors": [owner_id], "grantees": [owner_id]},
        )


def test_initialize_transfer_with_escrow_sets_expected_next_step() -> None:
    transfer = TransactionCreate(
        type=TransactionType.TRANSFER,
        parcel_id=uuid4(),
        parties={"grantors": [uuid4()], "grantees": [uuid4()]},
        escrow_amount=125000,
    )

    fields = initialize_transfer_fields(transfer)

    assert fields["type"] == TransactionType.TRANSFER
    assert fields["workflow_state"] == WorkflowState.ESCROW_PENDING
    assert fields["escrow_status"] == "Pending"
    assert fields["next_step"] == "Awaiting escrow funding"


def test_lawyer_approval_moves_transfer_to_registrar_queue() -> None:
    transaction = SimpleNamespace(
        escrow_amount=1000,
        workflow_state=WorkflowState.ESCROW_FUNDED,
        status=TransactionStatus.PENDING,
    )

    apply_lawyer_decision(transaction, _approval())

    assert transaction.workflow_state == WorkflowState.REGISTRAR_PENDING
    assert transaction.next_step == "Final Registrar verification"
    assert transaction.lawyer_id is not None


def test_registrar_completion_requires_approved_transfer() -> None:
    transaction = SimpleNamespace(workflow_state=WorkflowState.DRAFT)

    with pytest.raises(WorkflowError, match="approved by lawyer"):
        complete_registrar_transfer(transaction)


def test_workflow_queue_role_mapping_is_strict() -> None:
    assert workflow_queue_state_for_role("clerk") == WorkflowState.DRAFT
    assert workflow_queue_state_for_role("surveyor") == WorkflowState.SURVEY_PENDING
    assert workflow_queue_state_for_role("registrar") == WorkflowState.REGISTRAR_PENDING

    with pytest.raises(WorkflowError, match="Unsupported queue role"):
        workflow_queue_state_for_role("visitor")


def test_escalation_blocks_completed_transactions() -> None:
    transaction = SimpleNamespace(workflow_state=WorkflowState.COMPLETED)

    with pytest.raises(WorkflowError, match="cannot be escalated"):
        escalate_transaction(transaction)


def test_registrar_workflow_approval_completes_pending_transaction() -> None:
    transaction = SimpleNamespace(
        workflow_state=WorkflowState.REGISTRAR_PENDING,
        status=TransactionStatus.PENDING,
        next_step=None,
    )

    advance_registrar_workflow(transaction)

    assert transaction.workflow_state == WorkflowState.COMPLETED
    assert transaction.status == TransactionStatus.APPROVED
    assert transaction.next_step == "Workflow approved by registrar"
