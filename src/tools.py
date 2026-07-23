"""
Mock backend systems. These stand in for real internal APIs (billing
system, auth service, CRM, etc.). In a production system you would swap
the function bodies for real HTTP calls / DB queries -- the agent-facing
tool schema and calling convention stay the same.
"""

from __future__ import annotations

import json

# Toy "databases" so the demo has something to look up / act on.
_ORDERS = {
    "ORD-1001": {"customer": "alice@example.com", "amount": 49.99, "status": "delivered"},
    "ORD-1002": {"customer": "bob@example.com", "amount": 129.00, "status": "shipped"},
}

_ACCOUNTS = {"alice@example.com", "bob@example.com", "carol@example.com"}


def process_refund(order_id: str, reason: str) -> str:
    order = _ORDERS.get(order_id)
    if not order:
        return json.dumps({"success": False, "error": f"Order {order_id} not found"})
    return json.dumps(
        {
            "success": True,
            "order_id": order_id,
            "amount_refunded": order["amount"],
            "reason": reason,
        }
    )


def reset_password(email: str) -> str:
    if email not in _ACCOUNTS:
        return json.dumps({"success": False, "error": f"No account for {email}"})
    return json.dumps(
        {"success": True, "email": email, "reset_link_sent": True}
    )


def lookup_order_status(order_id: str) -> str:
    order = _ORDERS.get(order_id)
    if not order:
        return json.dumps({"success": False, "error": f"Order {order_id} not found"})
    return json.dumps({"success": True, "order_id": order_id, "status": order["status"]})


# ---- Tool schemas exposed to the LLM (Anthropic tool-use format) ----

TOOL_SCHEMAS = [
    {
        "name": "process_refund",
        "description": "Issue a refund for a given order ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "e.g. ORD-1001"},
                "reason": {"type": "string", "description": "Reason for the refund"},
            },
            "required": ["order_id", "reason"],
        },
    },
    {
        "name": "reset_password",
        "description": "Send a password reset link to a customer's email.",
        "input_schema": {
            "type": "object",
            "properties": {"email": {"type": "string"}},
            "required": ["email"],
        },
    },
    {
        "name": "lookup_order_status",
        "description": "Look up the current shipment status of an order.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    },
]

_DISPATCH = {
    "process_refund": process_refund,
    "reset_password": reset_password,
    "lookup_order_status": lookup_order_status,
}


def execute_tool(name: str, tool_input: dict) -> str:
    if name not in _DISPATCH:
        return json.dumps({"success": False, "error": f"Unknown tool {name}"})
    return _DISPATCH[name](**tool_input)