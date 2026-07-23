import json

from src.llm import complete
from src.state import TicketState, log

SYSTEM_PROMPT = """You are a Triage Agent for a customer support pipeline.
Classify the incoming ticket. Respond with ONLY a JSON object, no other text:
{"category": "refund" | "password_reset" | "shipping" | "general",
 "urgency": "low" | "medium" | "high"}"""


def triage_node(state: TicketState) -> dict:
    ticket = state["ticket_text"]

    raw = complete(SYSTEM_PROMPT, f"Ticket:\n{ticket}")

    try:
        parsed = json.loads(raw)
        category = parsed.get("category", "general")
        urgency = parsed.get("urgency", "medium")
    except json.JSONDecodeError:
        category, urgency = "general", "medium"

    return {
        "category": category,
        "urgency": urgency,
        "trace": log(
            state, f"[Triage] category='{category}' urgency='{urgency}'"
        ),
    }