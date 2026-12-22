"""Tests for authentication, JWT protection, and health endpoints."""

from fastapi.testclient import TestClient

from app.models import User
from tests.conftest import auth_headers


def test_health_check(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["service"] == "NexDesk AI"


def test_register_and_login_flow(client: TestClient) -> None:
    reg_payload = {
        "full_name": "Aarav Mehta",
        "email": "aarav@company.com",
        "department": "QA",
        "password": "StrongPassword123",
    }
    reg_res = client.post("/api/auth/register", json=reg_payload)
    assert reg_res.status_code == 201
    data = reg_res.json()
    assert "access_token" in data
    assert data["user"]["role"] == "employee"
    assert "password_hash" not in data["user"]

    # Duplicate email should return 409 Conflict
    dup_res = client.post("/api/auth/register", json=reg_payload)
    assert dup_res.status_code == 409

    # Valid login
    login_res = client.post(
        "/api/auth/login",
        json={"email": "aarav@company.com", "password": "StrongPassword123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Access protected /me endpoint
    me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "aarav@company.com"


def test_login_invalid_password(client: TestClient, employee_user: User) -> None:
    res = client.post(
        "/api/auth/login",
        json={"email": employee_user.email, "password": "WrongPassword"},
    )
    assert res.status_code == 401


def test_me_requires_auth(client: TestClient) -> None:
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer bad.token"}).status_code == 401


def test_employee_dashboard(client: TestClient, employee_user: User) -> None:
    res = client.get("/api/auth/dashboard", headers=auth_headers(employee_user))
    assert res.status_code == 200
    assert res.json()["total_tickets"] == 0
