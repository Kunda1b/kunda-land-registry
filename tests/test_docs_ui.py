from fastapi.testclient import TestClient
from services.backend.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_docs_page_returns_html():
    response = client.get("/docs")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "Kunda Land Registry API" in response.text


def test_docs_contains_api_title():
    response = client.get("/docs")
    assert "KUNDA" in response.text or "Kunda" in response.text


def test_openapi_json_has_expected_structure():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    data = response.json()
    assert data["info"]["title"] == "Gambian Land Registry API"
    assert "paths" in data
    assert len(data["paths"]) > 0
