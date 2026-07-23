"""
Shared state that flows through the LangGraph graph.

Each node (agent) receives the current TicketState, does its job, and
returns a partial dict of updates. LangGraph merges those back into
the state before routing to the next node.
"""

from __future__ import annotations

from typing import List, TypedDict


class TicketState(TypedDict, total=False):
    # ---- input ----
    ticket_text: str
    customer_email: str

    # ---- Triage Agent output ----
    category: str            # e.g. "refund", "password_reset", "general"
    urgency: str              # "low" | "medium" | "high"

    # ---- Research Agent output ----
    kb_matches: List[str]     # relevant knowledge-base snippets

    # ---- Action Agent output ----
    draft_response: str
    tool_calls_made: List[str]   # human-readable log of tools invoked
    revision_count: int

    # ---- Reviewer Agent output ----
    review_feedback: str
    approved: bool

    # ---- final ----
    final_response: str

    # ---- observability ----
    trace: List[str]


def log(state: TicketState, message: str) -> List[str]:
    """Append a message to the trace and return the updated list."""
    trace = list(state.get("trace", []))
    trace.append(message)
    return trace