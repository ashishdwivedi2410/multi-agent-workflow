from src.knowledge_base import search
from src.state import TicketState, log


def research_node(state: TicketState) -> dict:
    ticket = state["ticket_text"]
    category = state.get("category", "")

    matches = search(f"{category} {ticket}")

    return {
        "kb_matches": matches,
        "trace": log(
            state, f"[Research] found {len(matches)} relevant knowledge-base snippet(s)"
        ),
    }