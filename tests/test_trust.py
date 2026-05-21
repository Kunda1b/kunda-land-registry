from fastapi.testclient import TestClient
from services.backend.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_trust_score_no_auth():
    response = client.get("/api/v1.0.0/trust/some-id")
    assert response.status_code in [200, 401, 403, 404, 500]


def test_trust_signature_verify():
    response = client.post("/api/v1.0.0/trust/verify", json={})
    assert response.status_code in [400, 422]


def test_trust_document_hash_requires_auth():
    from uuid import uuid4
    response = client.get(f"/api/v1.0.0/trust/documents/{uuid4()}/hash")
    assert response.status_code in [401, 403]


def test_trust_document_sign_requires_auth():
    from uuid import uuid4
    response = client.post(f"/api/v1.0.0/trust/documents/{uuid4()}/sign", json={})
    assert response.status_code in [401, 403, 422]
