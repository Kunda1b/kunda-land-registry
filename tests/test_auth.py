from fastapi.testclient import TestClient
from services.backend.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_login_returns_token():
    response = client.post("/api/v1.0.0/auth/login", json={
        "username": "admin",
        "password": "password",
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["role"] == "Admin"


def test_login_with_bad_password_returns_401():
    response = client.post("/api/v1.0.0/auth/login", json={
        "username": "admin",
        "password": "wrong",
    })
    assert response.status_code == 401


def test_login_with_unknown_user_returns_401():
    response = client.post("/api/v1.0.0/auth/login", json={
        "username": "nonexistent",
        "password": "password",
    })
    assert response.status_code == 401


def test_auth_me_with_valid_token():
    from services.backend.api.deps import create_access_token
    from services.backend.models.user_role import UserRole
    from datetime import timedelta
    token = create_access_token(subject="admin", role=UserRole.ADMIN, expires_delta=timedelta(hours=1))
    response = client.get(
        "/api/v1.0.0/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "Admin"


def test_auth_me_without_token_returns_public():
    response = client.get("/api/v1.0.0/auth/me")
    assert response.status_code == 200
    assert response.json()["role"] == "Public"


def test_auth_me_with_expired_token_returns_401():
    from services.backend.api.deps import create_access_token
    from services.backend.models.user_role import UserRole
    from datetime import timedelta

    token = create_access_token(
        subject="test",
        role=UserRole.REGISTRAR,
        expires_delta=timedelta(seconds=-1),
    )
    response = client.get(
        "/api/v1.0.0/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401


def test_auth_me_with_malformed_token_returns_401():
    response = client.get(
        "/api/v1.0.0/auth/me",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert response.status_code == 401
