"""
FastAPI wrapper around the multi-agent graph.

Run locally:
    uvicorn src.api:app --reload

Deployed to AWS Lambda behind API Gateway (see template.yaml), Mangum
adapts the same FastAPI `app` object into a Lambda-compatible handler
with zero code duplication -- local dev and production run identical code.
"""

from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

from src.service import resolve_ticket

app = FastAPI(
    title="Multi-Agent Customer Support Resolver",
    description="LangGraph + Anthropic multi-agent ticket resolution API",
    version="1.0.0",
)


class TicketRequest(BaseModel):
    ticket_text: str
    customer_email: str = "alice@example.com"


class TicketResponse(BaseModel):
    final_response: str
    category: str
    urgency: str
    approved: bool
    trace: list[str]
    tool_calls_made: list[str]


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/resolve", response_model=TicketResponse)
def resolve(request: TicketRequest) -> TicketResponse:
    result = resolve_ticket(request.ticket_text, request.customer_email)
    return TicketResponse(
        final_response=result.get("final_response", ""),
        category=result.get("category", ""),
        urgency=result.get("urgency", ""),
        approved=result.get("approved", False),
        trace=result.get("trace", []),
        tool_calls_made=result.get("tool_calls_made", []),
    )


# --- AWS Lambda entrypoint -------------------------------------------------
# Only imported/used when deployed; local `uvicorn src.api:app` never touches it.
try:
    from mangum import Mangum

    handler = Mangum(app)
except ImportError:
    handler = None