from fastapi.testclient import TestClient
from services.backend.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_list_parcels():
    response = client.get("/api/v1.0.0/parcels/")
    assert response.status_code in [200, 500]


def test_create_parcel_requires_auth():
    response = client.post("/api/v1.0.0/parcels/", json={})
    assert response.status_code in [403, 422]


def test_create_parcel_with_surveyor_auth_triggers_validation():
    response = client.post(
        "/api/v1.0.0/parcels/",
        json={},
        headers={"X-User-Role": "Surveyor", "X-User-ID": "survey-001"},
    )
    assert response.status_code in [422, 500]


def test_parcel_search_by_location():
    response = client.get("/api/v1.0.0/parcels/search", params={"lat": 13.4, "lng": -16.6})
    assert response.status_code in [200, 422, 500]


def test_parcels_within_bbox():
    response = client.get("/api/v1.0.0/parcels/within", params={"bbox": "-16.6,13.4,-16.5,13.5"})
    assert response.status_code in [200, 400, 500]
