"""Tests for administrator-only analytics and user directory endpoints."""

from fastapi.testclient import TestClient

from app.models import User
from tests.conftest import auth_headers


def test_admin_endpoints_forbidden_for_employee(
    client: TestClient,
    employee_user: User,
) -> None:
    headers = auth_headers(employee_user)
    assert client.get("/api/admin/dashboard", headers=headers).status_code == 403
    assert client.get("/api/admin/users", headers=headers).status_code == 403


def test_admin_dashboard_and_users(
    client: TestClient,
    admin_user: User,
    employee_user: User,
) -> None:
    # Seed one ticket via API
    client.post(
        "/api/tickets",
        json={
            "title": "Printer offline on 2nd floor",
            "description": "Cannot print invoices from the main HR laptop.",
            "category": "Printer Configuration",
            "priority": "Critical",
        },
        headers=auth_headers(employee_user),
    )

    admin_headers = auth_headers(admin_user)
    dash = client.get("/api/admin/dashboard", headers=admin_headers)
    assert dash.status_code == 200
    body = dash.json()
    assert body["total_tickets"] == 1
    assert body["critical_tickets"] == 1
    assert body["total_users"] == 2
    assert body["tickets_by_category"][0]["label"] == "Printer Configuration"

    users = client.get("/api/admin/users", headers=admin_headers)
    assert users.status_code == 200
    assert len(users.json()) == 2
