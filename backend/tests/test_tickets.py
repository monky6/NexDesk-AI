"""Tests for support tickets CRUD, RBAC ownership rules, and comments."""

from fastapi.testclient import TestClient

from app.models import User
from tests.conftest import auth_headers


def test_employee_ticket_lifecycle_and_isolation(
    client: TestClient,
    employee_user: User,
    second_employee: User,
    admin_user: User,
) -> None:
    emp_headers = auth_headers(employee_user)
    other_headers = auth_headers(second_employee)
    admin_headers = auth_headers(admin_user)

    # Create ticket
    create_res = client.post(
        "/api/tickets",
        json={
            "title": "Laptop Wi-Fi disconnects constantly",
            "description": "Every 10 minutes my laptop drops Wi-Fi in the main building.",
            "category": "Internet & Wi-Fi",
            "priority": "High",
        },
        headers=emp_headers,
    )
    assert create_res.status_code == 201
    ticket = create_res.json()
    assert ticket["ticket_number"].startswith("NXD-")
    assert ticket["status"] == "Open"
    ticket_id = ticket["id"]

    # Another employee CANNOT view or delete it
    assert client.get(f"/api/tickets/{ticket_id}", headers=other_headers).status_code == 403
    assert client.delete(f"/api/tickets/{ticket_id}", headers=other_headers).status_code == 403
    assert len(client.get("/api/tickets", headers=other_headers).json()) == 0

    # Employee cannot change priority (admin-only)
    forbidden_patch = client.patch(
        f"/api/tickets/{ticket_id}",
        json={"priority": "Critical"},
        headers=emp_headers,
    )
    assert forbidden_patch.status_code == 403

    # Admin adds an internal note + updates status
    internal_comment = client.post(
        f"/api/tickets/{ticket_id}/comments",
        json={"content": "Checking AP controller logs.", "is_internal": True},
        headers=admin_headers,
    )
    assert internal_comment.status_code == 201

    public_comment = client.post(
        f"/api/tickets/{ticket_id}/comments",
        json={"content": "We are checking the floor access point now.", "is_internal": False},
        headers=admin_headers,
    )
    assert public_comment.status_code == 201

    # Employee should see only the public comment, NOT the internal note
    emp_view = client.get(f"/api/tickets/{ticket_id}", headers=emp_headers)
    assert emp_view.status_code == 200
    assert len(emp_view.json()["comments"]) == 1

    # Admin sees both comments and can resolve ticket
    admin_update = client.patch(
        f"/api/tickets/{ticket_id}",
        json={"status": "Resolved", "resolution_note": "Firmware updated on AP-4."},
        headers=admin_headers,
    )
    assert admin_update.status_code == 200
    assert admin_update.json()["status"] == "Resolved"
    assert len(admin_update.json()["comments"]) == 2

    # Filtering works
    filtered = client.get("/api/tickets?status=Resolved&search=Wi-Fi", headers=admin_headers)
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1

    # Cleanup
    assert client.delete(f"/api/tickets/{ticket_id}", headers=emp_headers).status_code == 204
    assert client.get(f"/api/tickets/{ticket_id}", headers=admin_headers).status_code == 404
