"""Tests for the AI chatbot endpoints, escalation detection, and Groq parsing."""

from fastapi.testclient import TestClient

from app.models import User
from app.services.ai_service import _parse_escalation_tag
from tests.conftest import auth_headers


def test_chat_creates_session_and_returns_troubleshooting(
    client: TestClient,
    employee_user: User,
) -> None:
    headers = auth_headers(employee_user)

    res = client.post(
        "/api/chat/message",
        json={"message": "My VPN keeps disconnecting when working from home."},
        headers=headers,
    )
    assert res.status_code == 200
    data = res.json()
    session_id = data["session_id"]
    assert data["assistant_message"]["role"] == "assistant"
    assert "VPN" in data["assistant_message"]["content"]
    assert data["assistant_message"]["suggested_category"] == "VPN Connectivity"

    # Follow-up message indicating troubleshooting failed triggers escalation flag
    follow_up = client.post(
        "/api/chat/message",
        json={
            "session_id": session_id,
            "message": "I already tried that and it is still not working, need a ticket.",
        },
        headers=headers,
    )
    assert follow_up.status_code == 200
    assert follow_up.json()["assistant_message"]["should_escalate"] is True

    # Verify history persisted
    history = client.get(f"/api/chat/sessions/{session_id}", headers=headers)
    assert history.status_code == 200
    assert len(history.json()["messages"]) == 4

    # Delete session
    assert client.delete(f"/api/chat/sessions/{session_id}", headers=headers).status_code == 204


def test_chat_session_isolation(
    client: TestClient,
    employee_user: User,
    second_employee: User,
) -> None:
    res = client.post(
        "/api/chat/message",
        json={"message": "Outlook email is not syncing."},
        headers=auth_headers(employee_user),
    )
    session_id = res.json()["session_id"]

    assert (
        client.get(f"/api/chat/sessions/{session_id}", headers=auth_headers(second_employee)).status_code
        == 403
    )


def test_parse_escalation_tag_extracts_metadata() -> None:
    raw = (
        "Please contact IT so they can unlock your account.\n"
        "[[ESCALATE: category=Account Access | priority=High | title=Unlock corporate employee account]]"
    )
    reply = _parse_escalation_tag(raw, "My account is locked")
    assert "[[ESCALATE" not in reply.content
    assert reply.should_escalate is True
    assert reply.suggested_category == "Account Access"
    assert reply.suggested_priority == "High"
    assert reply.suggested_title == "Unlock corporate employee account"
