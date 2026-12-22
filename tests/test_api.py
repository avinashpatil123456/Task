"""API tests. Fake LLM clients replace the mock to simulate failures."""

import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import LLMClient, get_llm_client, summarize_ticket

client = TestClient(app)

VALID_TICKET = {
    "ticket_id": 101,
    "text": "I was charged twice this month. Please refund me.",
}


class FakeLLMClient(LLMClient):
    """Returns a fixed reply, or raises a given error."""

    def __init__(self, reply="", error=None):
        self.reply = reply
        self.error = error

    async def generate(self, system_prompt, user_prompt):
        if self.error:
            raise self.error
        return self.reply


class SlowLLMClient(LLMClient):
    """Takes too long to answer."""

    async def generate(self, system_prompt, user_prompt):
        await asyncio.sleep(1)
        return "{}"


@pytest.fixture(autouse=True)
def reset_overrides():
    """Remove fake clients after each test."""
    yield
    app.dependency_overrides.clear()


def use_llm(fake):
    """Make the API use the given fake client."""
    app.dependency_overrides[get_llm_client] = lambda: fake


def assert_fallback(response):
    assert response.status_code == 200
    body = response.json()
    assert body["ticket_id"] == 101
    assert body["status"] == "fallback"
    assert body["data"]["suggested_action"] == "Review the ticket manually."


def test_valid_ticket():
    response = client.post("/summarize-ticket", json=VALID_TICKET)

    assert response.status_code == 200
    body = response.json()
    assert body["ticket_id"] == 101
    assert body["status"] == "success"
    assert body["data"]["category"] == "billing"
    assert body["data"]["priority"] == "high"
    assert body["data"]["summary"].startswith("[MOCK]")
    assert body["data"]["suggested_action"]


@pytest.mark.parametrize("ticket_id", [0, -5, "abc", "5", 1.5, True, None])
def test_invalid_ticket_id(ticket_id):
    payload = {**VALID_TICKET, "ticket_id": ticket_id}
    response = client.post("/summarize-ticket", json=payload)

    assert response.status_code == 422


@pytest.mark.parametrize("text", ["", "short", " " * 20, "a" * 5001])
def test_invalid_text_length(text):
    payload = {**VALID_TICKET, "text": text}
    response = client.post("/summarize-ticket", json=payload)

    assert response.status_code == 422


@pytest.mark.parametrize("text", ["a" * 10, "a" * 5000])
def test_text_length_limits_are_accepted(text):
    payload = {**VALID_TICKET, "text": text}
    response = client.post("/summarize-ticket", json=payload)

    assert response.status_code == 200


def test_invalid_json_from_llm():
    use_llm(FakeLLMClient(reply="Sure! Here is your summary."))

    assert_fallback(client.post("/summarize-ticket", json=VALID_TICKET))


def test_missing_fields_from_llm():
    use_llm(FakeLLMClient(reply=json.dumps({"summary": "Double charge"})))

    assert_fallback(client.post("/summarize-ticket", json=VALID_TICKET))


def test_llm_service_failure_hides_details():
    use_llm(FakeLLMClient(error=RuntimeError("secret-api-key-leaked")))
    response = client.post("/summarize-ticket", json=VALID_TICKET)

    assert_fallback(response)
    assert "secret" not in response.text


def test_llm_timeout():
    result = asyncio.run(
        summarize_ticket(101, VALID_TICKET["text"], SlowLLMClient(), 0.01)
    )

    assert result.status == "fallback"
