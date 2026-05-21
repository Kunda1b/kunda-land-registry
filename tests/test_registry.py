from fastapi.testclient import TestClient
from services.backend.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_registry_property_lookup_requires_auth():
    response = client.get("/api/v1.0.0/registry/properties/LR10001")
    assert response.status_code in [401, 403]


def test_registry_title_lookup_requires_auth():
    response = client.get("/api/v1.0.0/registry/titles/T10001")
    assert response.status_code in [401, 403]


def test_registry_ownership_verify_requires_auth():
    response = client.post("/api/v1.0.0/registry/ownership/verify", json={})
    assert response.status_code in [401, 403, 422]


def test_registry_parcel_search_requires_auth():
    response = client.get("/api/v1.0.0/registry/parcels/search", params={"description": "test"})
    assert response.status_code in [401, 403, 422]


def test_registry_notifications_requires_auth():
    response = client.get("/api/v1.0.0/registry/notifications/subscriptions")
    assert response.status_code in [401, 403]


def test_registry_with_valid_auth():
    response = client.get(
        "/api/v1.0.0/registry/properties/LR10001",
        headers={"X-User-Role": "Registrar", "X-User-ID": "reg-001"},
    )
    assert response.status_code in [200, 404, 500]
