"""
Single entrypoint for running the ticket-resolution graph, shared by:
  - main.py          (CLI)
  - src/api.py        (FastAPI, run locally or wrapped for AWS Lambda)

Keeping this logic in one place means the CLI and the deployed API can
never drift apart.
"""

from __future__ import annotations

from typing import Any

from src.graph import build_graph

_app = None  # compiled graph is cached across invocations (cheap to reuse)


def _get_app():
    global _app
    if _app is None:
        _app = build_graph()
    return _app


def resolve_ticket(ticket_text: str, customer_email: str = "alice@example.com") -> dict[str, Any]:
    """Run a single ticket through the full agent graph and return the result state."""
    app = _get_app()
    initial_state = {
        "ticket_text": ticket_text,
        "customer_email": customer_email,
        "revision_count": 0,
        "tool_calls_made": [],
        "trace": [],
    }
    return app.invoke(initial_state)