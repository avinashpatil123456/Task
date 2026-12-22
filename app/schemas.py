"""Pydantic models for requests, responses and LLM output."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TicketRequest(BaseModel):
    """Body of POST /summarize-ticket."""

    # Surrounding spaces are removed before the length of `text` is checked,
    # so a string made only of spaces is rejected.
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "ticket_id": 101,
                    "text": (
                        "I was charged twice for my subscription this month. "
                        "Please refund the extra payment."
                    ),
                }
            ]
        },
    )

    # strict=True rejects values such as "5", 5.0 or true.
    ticket_id: int = Field(..., gt=0, strict=True, description="Ticket number")
    text: str = Field(
        ..., min_length=10, max_length=5000, description="Ticket message"
    )


class TicketSummary(BaseModel):
    """The JSON object that the LLM must return."""

    model_config = ConfigDict(str_strip_whitespace=True)

    summary: str = Field(..., min_length=1)
    category: Literal["billing", "technical", "account", "general"]
    priority: Literal["low", "medium", "high"]
    suggested_action: str = Field(..., min_length=1)


class TicketResponse(BaseModel):
    """Response returned to the API client."""

    ticket_id: int
    # "success": the LLM answer passed validation.
    # "fallback": the LLM failed, so a safe default is returned.
    status: Literal["success", "fallback"]
    data: TicketSummary
