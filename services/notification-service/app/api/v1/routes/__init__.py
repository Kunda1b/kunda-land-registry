from fastapi import APIRouter
from typing import List
from uuid import UUID

from services.backend.application.services import webhook_service

router = APIRouter()


@router.post("/webhooks")
def create_webhook(subscription: dict):
    return {"status": "stub", "message": "Webhook created"}


@router.get("/webhooks")
def list_webhooks():
    return {"status": "stub", "webhooks": []}


@router.get("/webhooks/{webhook_id}")
def get_webhook(webhook_id: UUID):
    return {"status": "stub", "webhook_id": str(webhook_id)}


@router.delete("/webhooks/{webhook_id}")
def delete_webhook(webhook_id: UUID):
    return {"status": "deleted"}


@router.post("/test")
def test_event(event: dict):
    return {"status": "stub", "message": "Test event sent"}


@router.get("/health")
def health():
    return {"status": "ok", "service": "notification-service"}
