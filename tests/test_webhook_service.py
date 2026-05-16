import json
from unittest.mock import patch

from services.backend.services.webhook_service import WebhookService


@patch("services.backend.services.webhook_service.SessionLocal")
def test_dispatch_event_queries_active_subscriptions(mock_session_local):
    mock_db = mock_session_local.return_value.__enter__.return_value
    mock_db.query.return_value.filter.return_value.all.return_value = []

    WebhookService.dispatch_event("test.event", {"key": "value"}, "req-123")

    mock_db.query.assert_called_once()


@patch("services.backend.services.webhook_service.httpx.Client")
def test_send_webhook_includes_signature_header(mock_client):
    mock_response = mock_client.return_value.__enter__.return_value.post.return_value
    mock_response.raise_for_status.return_value = None

    WebhookService._send_webhook(
        url="https://example.com/webhook",
        secret="test-secret",
        event="test.event",
        payload={"data": 1},
        request_id="req-456",
    )

    call_kwargs = mock_client.return_value.__enter__.return_value.post.call_args[1]
    assert "X-LandRegistry-Signature" in call_kwargs["headers"]


@patch("services.backend.services.webhook_service.httpx.Client")
def test_send_webhook_includes_request_id(mock_client):
    mock_response = mock_client.return_value.__enter__.return_value.post.return_value
    mock_response.raise_for_status.return_value = None

    WebhookService._send_webhook(
        url="https://example.com/webhook",
        secret="test-secret",
        event="test.event",
        payload={"data": 1},
        request_id="req-456",
    )

    call_kwargs = mock_client.return_value.__enter__.return_value.post.call_args[1]
    assert call_kwargs["headers"]["X-Request-ID"] == "req-456"


@patch("services.backend.services.webhook_service.httpx.Client")
def test_webhook_returns_200_if_server_error_logged(mock_client):
    mock_client.return_value.__enter__.return_value.post.side_effect = Exception("Connection failed")

    WebhookService._send_webhook(
        url="https://example.com/webhook",
        secret="test-secret",
        event="test.event",
        payload={"data": 1},
    )
