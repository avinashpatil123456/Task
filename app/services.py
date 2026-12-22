"""LLM integration and ticket summarization logic."""

import asyncio
import json
import logging
import re
from abc import ABC, abstractmethod

from pydantic import ValidationError

from app.prompts import SYSTEM_PROMPT, build_user_prompt
from app.schemas import TicketResponse, TicketSummary

logger = logging.getLogger(__name__)

LLM_TIMEOUT_SECONDS = 10.0

FALLBACK_SUMMARY = TicketSummary(
    summary="Automatic summary is unavailable for this ticket.",
    category="general",
    # "medium" so that a ticket is not ignored just because the LLM failed.
    priority="medium",
    suggested_action="Review the ticket manually.",
)


class LLMClient(ABC):
    """Interface that every LLM provider must implement."""

    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Send the prompts to a model and return its raw text reply."""


class MockLLMClient(LLMClient):
    """MOCK implementation: simple keyword rules, NOT artificial intelligence.

    It lets the project run locally without an API key. It ignores the
    system prompt and only looks for keywords in the ticket text.
    """

    CATEGORY_KEYWORDS = {
        "billing": ("charged", "payment", "refund", "invoice", "billing"),
        "account": ("password", "login", "log in", "account"),
        "technical": ("error", "crash", "crashes", "bug", "not working"),
    }
    HIGH_PRIORITY_KEYWORDS = (
        "urgent", "immediately", "charged twice", "hacked", "crash", "crashes",
    )
    ACTIONS = {
        "billing": "Check the payment records and contact the customer.",
        "account": "Verify the customer's identity and help restore access.",
        "technical": "Collect error details and pass to technical support.",
        "general": "Reply to the customer and ask for more details if needed.",
    }

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Return a JSON string shaped like a real model's reply."""
        # The ticket is the JSON object on the last line of the user prompt.
        ticket = json.loads(user_prompt.splitlines()[-1])["ticket"]
        lowered = ticket.lower()

        category = next(
            (
                name
                for name, words in self.CATEGORY_KEYWORDS.items()
                if self._contains_any(lowered, words)
            ),
            "general",
        )
        is_urgent = self._contains_any(lowered, self.HIGH_PRIORITY_KEYWORDS)
        short_text = " ".join(ticket.split())[:150]

        return json.dumps(
            {
                "summary": f"[MOCK] Customer wrote: {short_text}",
                "category": category,
                "priority": "high" if is_urgent else "medium",
                "suggested_action": self.ACTIONS[category],
            }
        )

    @staticmethod
    def _contains_any(text: str, keywords: tuple) -> bool:
        """Check whether any keyword appears in the text as a whole word."""
        return any(re.search(rf"\b{re.escape(k)}\b", text) for k in keywords)


def get_llm_client() -> LLMClient:
    """Return the LLM client in use. Change this to plug in a real provider."""
    return MockLLMClient()


async def summarize_ticket(
    ticket_id: int,
    text: str,
    client: LLMClient,
    timeout: float = LLM_TIMEOUT_SECONDS,
) -> TicketResponse:
    """Ask the LLM for a summary and fall back safely if anything fails."""
    try:
        raw_reply = await asyncio.wait_for(
            client.generate(SYSTEM_PROMPT, build_user_prompt(text)),
            timeout=timeout,
        )
        # Checks both that the reply is JSON and that all fields are valid.
        summary = TicketSummary.model_validate_json(raw_reply)
    except asyncio.TimeoutError:
        logger.warning("Ticket %s: LLM request timed out", ticket_id)
    except ValidationError:
        # The error details are not logged: they may contain customer data.
        logger.warning("Ticket %s: LLM returned an invalid reply", ticket_id)
    except Exception as error:  # Any provider error must not reach the user.
        logger.error(
            "Ticket %s: LLM service failed (%s)",
            ticket_id,
            type(error).__name__,
        )
    else:
        return TicketResponse(
            ticket_id=ticket_id, status="success", data=summary
        )

    return TicketResponse(
        ticket_id=ticket_id, status="fallback", data=FALLBACK_SUMMARY
    )
