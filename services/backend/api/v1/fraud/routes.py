from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from services.backend import schemas
from services.backend.api.deps import RoleChecker
from services.backend.core.database import get_db
from services.backend.models.user_role import UserRole
from services.backend.models.verification import FraudCaseStatus, FraudRiskLevel
from services.backend.services.fraud_service import FraudService

router = APIRouter()

AUTHENTICATED = [
    UserRole.SURVEYOR,
    UserRole.CLERK,
    UserRole.REGISTRAR,
    UserRole.AUDITOR,
    UserRole.ADMIN,
    UserRole.MINISTRY_OFFICIAL,
]


def _service(db: Session = Depends(get_db)) -> FraudService:
    return FraudService(db)


# ---------------------------------------------------------------------------
# Watchlist
# ---------------------------------------------------------------------------


@router.post(
    "/watchlist/properties",
    response_model=schemas.WatchlistEntry,
    dependencies=[Depends(RoleChecker(AUTHENTICATED))],
)
def add_to_watchlist(
    body: schemas.WatchlistAddRequest,
    request: Request,
    service: FraudService = Depends(_service),
):
    return service.add_to_watchlist(
        parcel_id=body.parcel_id,
        user_id=request.state.user_id,
        notes=body.notes,
    )


@router.delete(
    "/watchlist/properties/{parcel_id}",
    status_code=204,
    dependencies=[Depends(RoleChecker(AUTHENTICATED))],
)
def remove_from_watchlist(
    parcel_id: UUID,
    request: Request,
    service: FraudService = Depends(_service),
):
    service.remove_from_watchlist(parcel_id=parcel_id, user_id=request.state.user_id)


@router.get(
    "/watchlist",
    response_model=List[schemas.WatchlistEntry],
    dependencies=[Depends(RoleChecker(AUTHENTICATED))],
)
def get_watchlist(
    request: Request,
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    service: FraudService = Depends(_service),
):
    return service.get_watchlist(user_id=request.state.user_id, skip=skip, limit=limit)


# ---------------------------------------------------------------------------
# Alerts
# ---------------------------------------------------------------------------


@router.get(
    "/alerts",
    response_model=List[schemas.FraudAlert],
    dependencies=[Depends(RoleChecker(AUTHENTICATED))],
)
def get_alerts(
    request: Request,
    skip: int = 0,
    limit: int = Query(100, ge=1, le=1000),
    service: FraudService = Depends(_service),
):
    return service.get_alerts(user_id=request.state.user_id, skip=skip, limit=limit)


# ---------------------------------------------------------------------------
# Fraud Cases
# ---------------------------------------------------------------------------


@router.get(
    "/cases",
    response_model=List[schemas.FraudCaseDetail],
    dependencies=[Depends(RoleChecker([UserRole.AUDITOR, UserRole.ADMIN]))],
)
def list_fraud_cases(
    status: Optional[FraudCaseStatus] = None,
    risk_level: Optional[FraudRiskLevel] = None,
    parcel_id: Optional[UUID] = None,
    skip: int = 0,
    limit: int = 100,
    service: FraudService = Depends(_service),
):
    return service.list_fraud_cases(
        status=status,
        risk_level=risk_level,
        parcel_id=parcel_id,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/cases/{case_id}",
    response_model=schemas.FraudCaseDetail,
    dependencies=[Depends(RoleChecker([UserRole.AUDITOR, UserRole.ADMIN]))],
)
def get_fraud_case(
    case_id: UUID,
    service: FraudService = Depends(_service),
):
    return service.get_fraud_case(case_id=case_id)


@router.post(
    "/cases/{case_id}/review",
    response_model=schemas.FraudCaseDetail,
    dependencies=[Depends(RoleChecker([UserRole.ADMIN, UserRole.REGISTRAR]))],
)
def review_fraud_case(
    case_id: UUID,
    review: schemas.FraudCaseReview,
    service: FraudService = Depends(_service),
):
    case = service.review_fraud_case(case_id=case_id, review=review)
    return service.get_fraud_case(case_id=case.id)


# ---------------------------------------------------------------------------
# Fraud Checks
# ---------------------------------------------------------------------------


@router.post(
    "/checks/property",
    response_model=schemas.FraudCheckResult,
    dependencies=[Depends(RoleChecker(AUTHENTICATED))],
)
def run_fraud_check(
    body: schemas.FraudCheckRequest,
    service: FraudService = Depends(_service),
):
    return service.run_fraud_check(
        lr_number=body.lr_number,
        parcel_id=body.parcel_id,
    )


@router.get(
    "/checks/{request_id}/signals",
    response_model=schemas.FraudDetectionPreview,
    dependencies=[Depends(RoleChecker(AUTHENTICATED))],
)
def get_fraud_signals(
    request_id: UUID,
    service: FraudService = Depends(_service),
):
    return service.get_fraud_signals(request_id=request_id)


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------


@router.get(
    "/stats",
    response_model=schemas.FraudStats,
    dependencies=[Depends(RoleChecker([UserRole.AUDITOR, UserRole.ADMIN]))],
)
def get_fraud_stats(
    service: FraudService = Depends(_service),
):
    return service.get_fraud_stats()
