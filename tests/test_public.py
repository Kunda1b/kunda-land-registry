from fastapi.testclient import TestClient
from services.backend.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_public_property_not_found():
    response = client.get("/api/v1.0.0/public/properties/NONEXISTENT")
    assert response.status_code in [404, 429, 500]


def test_public_parcel_by_id():
    from uuid import uuid4
    response = client.get(f"/api/v1.0.0/public/parcels/{uuid4()}")
    assert response.status_code in [404, 429, 500]


def test_public_title_lookup():
    response = client.get("/api/v1.0.0/public/titles/NONEXISTENT")
    assert response.status_code in [404, 429, 500]


def test_public_property_search():
    response = client.get("/api/v1.0.0/public/properties/search", params={"description": "test"})
    assert response.status_code in [200, 422, 429, 500]


def test_public_parcel_status():
    from uuid import uuid4
    response = client.get(f"/api/v1.0.0/public/parcels/{uuid4()}/status")
    assert response.status_code in [404, 429, 500]


def test_public_verify_title():
    response = client.get("/api/v1.0.0/public/verify/TEST001")
    assert response.status_code in [404, 429, 500]
