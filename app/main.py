"""FastAPI application and routes."""

import logging

from fastapi import Depends, FastAPI

from app.schemas import TicketRequest, TicketResponse
from app.services import LLMClient, get_llm_client, summarize_ticket

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="AI-Based Support Ticket Summarization API",
    description=(
        "Summarizes customer support tickets.\n\n"
        "**Note:** this version uses a MOCK LLM based on keyword rules. "
        "No real AI model is connected."
    ),
    version="1.0.0",
)


@app.post(
    "/summarize-ticket",
    response_model=TicketResponse,
    summary="Summarize a support ticket",
    tags=["Tickets"],
)
async def summarize_ticket_endpoint(
    ticket: TicketRequest,
    client: LLMClient = Depends(get_llm_client),
) -> TicketResponse:
    """Return a summary, category, priority and suggested action.

    Invalid input returns HTTP 422. If the LLM fails, the response is
    HTTP 200 with `status` set to `fallback`.
    """
    return await summarize_ticket(ticket.ticket_id, ticket.text, client)
