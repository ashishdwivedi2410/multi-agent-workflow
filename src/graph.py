"""
Wires the four agents into a LangGraph StateGraph:

    triage --> research --> action --> reviewer --+
                               ^                   |
                               |   (not approved,   |
                               |    revisions left)  |
                               +---------------------+
                                                     |
                                        (approved OR max revisions)
                                                     v
                                                    END

This is the orchestration layer: it owns routing/control-flow decisions
(who runs next, when to loop, when to give up and escalate) while each
agent module only knows how to do its own job.
"""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from src.agents.action import action_node
from src.agents.researcher import research_node
from src.agents.reviewer import reviewer_node
from src.agents.triage import triage_node
from src.state import TicketState, log

MAX_REVISIONS = 2


def _route_after_review(state: TicketState) -> str:
    if state.get("approved"):
        return "finalize"
    if state.get("revision_count", 0) >= MAX_REVISIONS:
        return "escalate"
    return "revise"


def _finalize_node(state: TicketState) -> dict:
    return {
        "final_response": state.get("draft_response", ""),
        "trace": log(state, "[Orchestrator] response approved, resolving ticket"),
    }


def _escalate_node(state: TicketState) -> dict:
    return {
        "final_response": (
            "This ticket requires human review: automated resolution did not "
            "pass QA after multiple attempts. Escalating to a human agent."
        ),
        "trace": log(
            state, f"[Orchestrator] max revisions ({MAX_REVISIONS}) reached, escalating to human"
        ),
    }


def build_graph():
    graph = StateGraph(TicketState)

    graph.add_node("triage", triage_node)
    graph.add_node("research", research_node)
    graph.add_node("action", action_node)
    graph.add_node("reviewer", reviewer_node)
    graph.add_node("finalize", _finalize_node)
    graph.add_node("escalate", _escalate_node)

    graph.set_entry_point("triage")
    graph.add_edge("triage", "research")
    graph.add_edge("research", "action")
    graph.add_edge("action", "reviewer")

    graph.add_conditional_edges(
        "reviewer",
        _route_after_review,
        {"finalize": "finalize", "revise": "action", "escalate": "escalate"},
    )

    graph.add_edge("finalize", END)
    graph.add_edge("escalate", END)

    return graph.compile()