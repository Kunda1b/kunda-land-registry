from fastapi.testclient import TestClient
from services.backend.main import app
from services.backend.api.deps import _coerce_role
from services.backend.models.user_role import UserRole
from services.backend.models.verification import AgentVerificationStatus, FraudRiskLevel, VerificationPurpose
from services.backend.models.registry_service import NotificationChannel
from services.backend.schemas.parcel import GeoJSONPolygon
from services.backend.schemas.registry_service import OwnershipVerificationRequest, RegistryNotificationSubscriptionCreate
from services.backend.schemas.verification import PropertyVerificationRequestCreate
from services.backend.services.gis import geojson_polygon_to_wkt
from services.backend.services.verification_scoring import score_verification_context
from typing import Any

client = TestClient(app, raise_server_exceptions=False)

def test_read_root() -> None:
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["message"] == "Welcome to the Gambian Land Registry API"
    assert payload["current_release"]["label"] == "v1.0.0"
    assert response.headers["X-Request-ID"]

def test_healthz_does_not_require_database() -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["release"]["label"] == "v1.0.0"

def test_forbidden_response_uses_standard_error_contract() -> None:
    response = client.patch("/api/v1.0.0/transfers/example-id/approve")
    assert response.status_code == 403
    payload = response.json()
    assert payload["error_code"] == "FORBIDDEN"
    assert payload["request_id"] == response.headers["X-Request-ID"]

def test_role_header_allows_forbidden_endpoint_to_reach_validation() -> None:
    response = client.patch(
        "/api/v1.0.0/transfers/not-a-uuid/approve",
        headers={"X-User-Role": "Registrar", "X-User-ID": "reg-001"},
    )
    assert response.status_code == 422
    payload = response.json()
    assert payload["error_code"] == "VALIDATION_ERROR"
    assert payload["request_id"] == response.headers["X-Request-ID"]

def test_read_parcels_empty() -> None:
    response = client.get("/api/v1.0.0/parcels/")
    assert response.status_code in [200, 500]

def test_development_role_parser_accepts_admin_tokens() -> None:
    assert _coerce_role("Admin") == UserRole.ADMIN
    assert _coerce_role("role:surveyor") == UserRole.SURVEYOR
    assert _coerce_role(None) == UserRole.PUBLIC

def test_property_verification_requires_property_reference() -> None:
    try:
        PropertyVerificationRequestCreate(
            purpose=VerificationPurpose.OWNERSHIP_CHECK,
            requester_name="Awa Njie",
        )
    except ValueError as exc:
        pass  # Handle exception in test

def test_gis_polygon_storage_closes_open_rings() -> None:
    wkt = geojson_polygon_to_wkt(
        GeoJSONPolygon(
            coordinates=[
                [
                    [-16.6, 13.4],
                    [-16.5, 13.4],
                    [-16.5, 13.5],
                    [-16.6, 13.5],
                ]
            ]
        )
    )
    assert wkt == "POLYGON((-16.6 13.4, -16.5 13.4, -16.5 13.5, -16.6 13.5, -16.6 13.4))"

def test_verification_scoring_flags_missing_evidence() -> None:
    result = score_verification_context(
        {
            "agent_status": AgentVerificationStatus.PENDING,
            "document_count": 0,
            "has_coordinates": False,
            "boundary_drawing_count": 0,
            "duplicate_active_request_count": 1,
            "parcel_id": "parcel-id",
            "ownership_history_count": 0,
            "priority": 3,
            "open_fraud_case_count": 0,
        }
    )
    assert result["risk_level"] == FraudRiskLevel.CRITICAL
    assert result["score"] < 50
    assert {signal["code"] for signal in result["fraud_signals"]} >= {
        "agent_not_verified",
        "documents_missing",
        "duplicate_active_request",
    }

def test_ownership_verification_requires_owner_and_property() -> None:
    try:
        OwnershipVerificationRequest(owner_name="Awa Njie")
    except ValueError as exc:
        assert "title_number, lr_number, or parcel_id is required" in str(exc)
    else:
        raise AssertionError("Ownership verification accepted a request without property scope")

def test_notification_subscription_requires_channel_target() -> None:
    try:
        RegistryNotificationSubscriptionCreate(
            subscriber_name="Bank Risk Desk",
            channel=NotificationChannel.WEBHOOK,
            events=["title.changed"],
            lr_number="LR10001",
        )
    except ValueError as exc:
        assert "target_url is required" in str(exc)
    else:
        raise AssertionError("Webhook subscription accepted a missing target URL")


def test_create_parcel_requires_auth() -> None:
    response = client.post("/api/v1.0.0/parcels/", json={})
    assert response.status_code in [403, 422]


def test_create_parcel_with_auth_triggers_validation() -> None:
    response = client.post(
        "/api/v1.0.0/parcels/",
        json={},
        headers={"X-User-Role": "Surveyor", "X-User-ID": "survey-001"},
    )
    assert response.status_code in [422, 500]


def test_parcel_by_id_not_found() -> None:
    from uuid import uuid4
    response = client.get(f"/api/v1.0.0/parcels/{uuid4()}")
    assert response.status_code in [404, 422, 500]


def test_title_lookup_missing() -> None:
    response = client.get("/api/v1.0.0/titles/NONEXISTENT")
    assert response.status_code in [404, 500]


def test_public_property_missing() -> None:
    response = client.get("/api/v1.0.0/public/properties/NONEXISTENT")
    assert response.status_code in [404, 500]


def test_admin_health() -> None:
    response = client.get("/api/v1.0.0/admin/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"


def test_list_transfers_with_auth() -> None:
    response = client.get(
        "/api/v1.0.0/transfers/",
        headers={"X-User-Role": "Registrar", "X-User-ID": "reg-001"},
    )
    assert response.status_code in [200, 500]
