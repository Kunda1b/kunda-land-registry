from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from services.backend import schemas
from services.backend.api.deps import RoleChecker
from services.backend.core.database import get_db
from services.backend.models.transaction import TransactionStatus, TransactionType, WorkflowState
from services.backend.models.user_role import UserRole
from services.backend.services.transaction_workflow import WorkflowError
from services.backend.services.transfer_service import TransferService

router = APIRouter()


def _raise_workflow_error(exc: WorkflowError):
    raise HTTPException(status_code=exc.status_code, detail=str(exc))


def _get_service(db: Session = Depends(get_db)) -> TransferService:
    return TransferService(db)


@router.post(
    "/",
    response_model=schemas.Transaction,
    dependencies=[Depends(RoleChecker([UserRole.CLERK, UserRole.REGISTRAR, UserRole.ADMIN]))],
)
def create_transaction(
    transaction_in: schemas.TransactionCreate,
    background_tasks: BackgroundTasks,
    request: Request,
    service: TransferService = Depends(_get_service),
):
    return service.create_transaction(transaction_in, background_tasks, request)


@router.get(
    "/",
    response_model=List[schemas.Transaction],
    dependencies=[Depends(RoleChecker([UserRole.CLERK, UserRole.REGISTRAR, UserRole.AUDITOR, UserRole.ADMIN]))],
)
def list_transactions(
    type: Optional[TransactionType] = None,
    status: Optional[TransactionStatus] = None,
    workflow_state: Optional[WorkflowState] = None,
    parcel_id: Optional[UUID] = None,
    skip: int = 0,
    limit: int = 100,
    service: TransferService = Depends(_get_service),
):
    return service.list_transactions(
        type=type,
        status=status,
        workflow_state=workflow_state,
        parcel_id=parcel_id,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{id}",
    response_model=schemas.Transaction,
    dependencies=[Depends(RoleChecker([UserRole.CLERK, UserRole.REGISTRAR, UserRole.AUDITOR, UserRole.ADMIN]))],
)
def get_transaction(
    id: UUID,
    service: TransferService = Depends(_get_service),
):
    return service.get_transaction(id)


@router.patch(
    "/{id}/approve",
    response_model=schemas.Transaction,
    dependencies=[Depends(RoleChecker([UserRole.CLERK, UserRole.REGISTRAR, UserRole.ADMIN]))],
)
def approve_transaction(
    id: UUID,
    service: TransferService = Depends(_get_service),
):
    try:
        return service.approve_transaction(id)
    except WorkflowError as exc:
        _raise_workflow_error(exc)


@router.patch(
    "/{id}/register",
    response_model=schemas.Transaction,
    dependencies=[Depends(RoleChecker([UserRole.REGISTRAR, UserRole.ADMIN]))],
)
def register_transaction(
    id: UUID,
    service: TransferService = Depends(_get_service),
):
    try:
        return service.register_transaction(id)
    except WorkflowError as exc:
        _raise_workflow_error(exc)


@router.get(
    "/queues/{role}",
    response_model=List[schemas.Transaction],
    dependencies=[Depends(RoleChecker([UserRole.CLERK, UserRole.SURVEYOR, UserRole.REGISTRAR, UserRole.ADMIN]))],
)
def get_workflow_queue(
    role: str,
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    service: TransferService = Depends(_get_service),
):
    try:
        return service.get_workflow_queue(role, skip=skip, limit=limit)
    except WorkflowError as exc:
        _raise_workflow_error(exc)


@router.post(
    "/{id}/escalate",
    response_model=schemas.Transaction,
    dependencies=[Depends(RoleChecker([UserRole.REGISTRAR, UserRole.ADMIN]))],
)
def escalate_workflow(
    id: UUID,
    background_tasks: BackgroundTasks,
    request: Request,
    service: TransferService = Depends(_get_service),
):
    try:
        return service.escalate_transaction(id, background_tasks, request)
    except WorkflowError as exc:
        _raise_workflow_error(exc)


@router.patch(
    "/{id}/workflow/approve",
    response_model=schemas.Transaction,
    dependencies=[Depends(RoleChecker([UserRole.REGISTRAR, UserRole.ADMIN]))],
)
def approve_workflow(
    id: UUID,
    background_tasks: BackgroundTasks,
    request: Request,
    service: TransferService = Depends(_get_service),
):
    try:
        return service.approve_workflow(id, background_tasks, request)
    except WorkflowError as exc:
        _raise_workflow_error(exc)


@router.post(
    "/{id}/complete",
    response_model=schemas.Transaction,
    dependencies=[Depends(RoleChecker([UserRole.REGISTRAR, UserRole.ADMIN]))],
)
def complete_transfer(
    id: UUID,
    service: TransferService = Depends(_get_service),
):
    try:
        return service.complete_transfer(id)
    except WorkflowError as exc:
        _raise_workflow_error(exc)
