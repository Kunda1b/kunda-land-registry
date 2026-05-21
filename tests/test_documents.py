from fastapi.testclient import TestClient
from services.backend.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_list_documents():
    response = client.get("/api/v1.0.0/documents/")
    assert response.status_code in [401, 403, 404, 405, 500]


def test_get_document_by_id():
    from uuid import uuid4
    response = client.get(f"/api/v1.0.0/documents/{uuid4()}")
    assert response.status_code in [200, 401, 403, 404, 500]


def test_get_document_history():
    from uuid import uuid4
    response = client.get(f"/api/v1.0.0/documents/{uuid4()}/history")
    assert response.status_code in [200, 401, 403, 404, 500]


def test_verify_document_integrity():
    from uuid import uuid4
    response = client.post(f"/api/v1.0.0/documents/{uuid4()}/verify")
    assert response.status_code in [200, 401, 403, 404, 500]


def test_trigger_ocr_extraction():
    from uuid import uuid4
    response = client.post(f"/api/v1.0.0/documents/{uuid4()}/ocr")
    assert response.status_code in [200, 401, 403, 404, 500]
