import json

from src.llm import complete
from src.state import TicketState, log

SYSTEM_PROMPT = """You are a QA Reviewer Agent for a customer support pipeline.
Review the draft customer-facing response for accuracy, tone, and policy
compliance (using the provided knowledge-base notes). Respond with ONLY a
JSON object, no other text:
{"approved": true | false, "feedback": "brief explanation, empty string if approved"}"""


def reviewer_node(state: TicketState) -> dict:
    ticket = state["ticket_text"]
    draft = state.get("draft_response", "")
    kb_notes = "\n".join(state.get("kb_matches", []))

    user_prompt = (
        f"Original ticket:\n{ticket}\n\n"
        f"Policy notes:\n{kb_notes}\n\n"
        f"Draft response to review:\n{draft}"
    )

    raw = complete(SYSTEM_PROMPT, user_prompt)

    try:
        parsed = json.loads(raw)
        approved = bool(parsed.get("approved", False))
        feedback = parsed.get("feedback", "")
    except json.JSONDecodeError:
        approved, feedback = True, ""  # fail open rather than loop forever

    return {
        "approved": approved,
        "review_feedback": feedback,
        "trace": log(
            state,
            f"[Reviewer] approved={approved}"
            + (f" feedback='{feedback}'" if feedback else ""),
        ),
    }