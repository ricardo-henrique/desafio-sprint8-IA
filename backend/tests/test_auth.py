import uuid

from fastapi.testclient import TestClient

from backend.app import app


def test_health_live() -> None:
    with TestClient(app) as client:
        response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_register_and_login() -> None:
    email = f"test-{uuid.uuid4()}@example.com"

    with TestClient(app) as client:
        register_response = client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": "ValidPass123!"},
        )
        login_response = client.post(
            "/api/v1/auth/login",
            data={"username": email, "password": "ValidPass123!"},
        )

    assert register_response.status_code == 201
    assert register_response.json()["email"] == email
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()
