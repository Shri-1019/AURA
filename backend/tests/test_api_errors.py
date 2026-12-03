
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

import main
from services.gemini_service import GeminiServiceError


@pytest.fixture
def client():
    return TestClient(main.app)


def test_successful_chat_response(client, monkeypatch):
    monkeypatch.setattr(
        main.orchestrator,
        "handle_request",
        lambda **kwargs: {
            "success": True,
            "agent": "conversation",
            "agent_name": "Conversation Agent",
            "response": "Hello from AURA."
        }
    )

    response = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "message": "Hello"}]}
    )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["aura_reply"] == "Hello from AURA."


@pytest.mark.parametrize(
    "status_code",
    [429, 503, 502]
)
def test_gemini_service_errors(client, monkeypatch, status_code):
    def raise_gemini_error(**kwargs):
        raise GeminiServiceError(
            "Simulated Gemini failure",
            status_code=status_code
        )

    monkeypatch.setattr(
        main.orchestrator,
        "handle_request",
        raise_gemini_error
    )

    response = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "message": "Hello"}]}
    )

    assert response.status_code == status_code
    assert response.json()["success"] is False
    assert response.json()["aura_reply"]


def test_unexpected_internal_error(client, monkeypatch):
    def raise_unexpected_error(**kwargs):
        raise RuntimeError("Simulated internal failure")

    monkeypatch.setattr(
        main.orchestrator,
        "handle_request",
        raise_unexpected_error
    )

    response = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "message": "Hello"}]}
    )

    assert response.status_code == 500
    assert response.json()["success"] is False


def test_missing_user_message(client):
    response = client.post(
        "/api/chat",
        json={"messages": [{"role": "assistant", "message": "Hello"}]}
    )

    assert response.status_code == 422


def test_empty_user_message(client):
    response = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "message": "   "}]}
    )

    assert response.status_code == 422
