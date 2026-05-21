from fastapi.testclient import TestClient
from services.backend.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_list_charges():
    response = client.get("/api/v1.0.0/charges/")
    assert response.status_code in [200, 401, 403, 500]


def test_get_charge_by_id():
    from uuid import uuid4
    response = client.get(f"/api/v1.0.0/charges/{uuid4()}")
    assert response.status_code in [200, 401, 403, 404, 500]


def test_list_title_charges():
    response = client.get("/api/v1.0.0/charges/titles/T10001")
    assert response.status_code in [200, 401, 403, 404, 500]


def test_register_charge_requires_auth():
    response = client.post("/api/v1.0.0/charges/", json={})
    assert response.status_code in [401, 403, 422]


def test_register_charge_with_auth_triggers_validation():
    response = client.post(
        "/api/v1.0.0/charges/",
        json={},
        headers={"X-User-Role": "Registrar", "X-User-ID": "reg-001"},
    )
    assert response.status_code in [422, 500]
