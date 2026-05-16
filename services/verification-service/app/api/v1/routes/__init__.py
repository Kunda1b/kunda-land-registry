from fastapi import APIRouter
from typing import List, Optional
from uuid import UUID

from services.backend.application.services import verification_service

router = APIRouter()


@router.post("/agents")
def create_agent(agent: dict):
    return verification_service.create_agent(agent)


@router.get("/agents")
def list_agents():
    return verification_service.list_agents()


@router.get("/agents/{agent_id}")
def get_agent(agent_id: UUID):
    return verification_service.get_agent(agent_id)


@router.post("/requests")
def create_verification_request(request: dict):
    return verification_service.create_verification_request(request)


@router.get("/requests")
def list_verification_requests(
    status: Optional[str] = None,
    lr_number: Optional[str] = None,
    agent_id: Optional[UUID] = None,
):
    return verification_service.list_verification_requests(status=status, lr_number=lr_number, agent_id=agent_id)


@router.get("/requests/{request_id}")
def get_verification_request(request_id: UUID):
    return verification_service.get_request_detail(request_id)


@router.post("/requests/{request_id}/score")
def create_score(request_id: UUID):
    return verification_service.create_score(request_id)


@router.post("/requests/{request_id}/fraud-preview")
def preview_fraud(request_id: UUID):
    return verification_service.preview_fraud_detection(request_id)


@router.get("/admin/dashboard")
def admin_dashboard():
    return verification_service.count_all_by_status()
