from fastapi.testclient import TestClient
from services.backend.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_fraud_watchlist_requires_auth():
    response = client.post("/api/v1.0.0/fraud/watchlist/properties", json={"parcel_id": "none"})
    assert response.status_code in [401, 403, 422]


def test_fraud_watchlist_get_requires_auth():
    response = client.get("/api/v1.0.0/fraud/watchlist")
    assert response.status_code in [401, 403]


def test_fraud_alerts_requires_auth():
    response = client.get("/api/v1.0.0/fraud/alerts")
    assert response.status_code in [401, 403]


def test_fraud_cases_requires_auth():
    response = client.get("/api/v1.0.0/fraud/cases")
    assert response.status_code in [401, 403]


def test_fraud_checks_property_requires_auth():
    response = client.post("/api/v1.0.0/fraud/checks/property", json={})
    assert response.status_code in [401, 403, 422]


def test_fraud_stats_requires_auth():
    response = client.get("/api/v1.0.0/fraud/stats")
    assert response.status_code in [401, 403]


def test_fraud_watchlist_add_with_auth():
    response = client.post(
        "/api/v1.0.0/fraud/watchlist/properties",
        json={"parcel_id": "00000000-0000-0000-0000-000000000000"},
        headers={"X-User-Role": "Registrar", "X-User-ID": "reg-001"},
    )
    assert response.status_code in [200, 404, 422, 500]
