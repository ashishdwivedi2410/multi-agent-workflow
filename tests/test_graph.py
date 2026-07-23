"""
These tests only cover the parts of the system that don't require a real
API key (knowledge base search, mock tool execution, graph structure).
End-to-end agent behavior should be verified by actually running main.py
with a real ANTHROPIC_API_KEY set.
"""

import os

os.environ.setdefault("ANTHROPIC_API_KEY", "sk-test-placeholder")

from src.knowledge_base import search
from src.tools import execute_tool


def test_knowledge_base_returns_relevant_doc():
    results = search("refund order")
    assert any("refund" in doc.lower() for doc in results)


def test_knowledge_base_fallback_never_empty():
    results = search("completely unrelated gibberish query xyz")
    assert len(results) >= 1


def test_process_refund_known_order():
    import json

    result = json.loads(execute_tool("process_refund", {"order_id": "ORD-1001", "reason": "damaged"}))
    assert result["success"] is True
    assert result["order_id"] == "ORD-1001"


def test_process_refund_unknown_order():
    import json

    result = json.loads(execute_tool("process_refund", {"order_id": "ORD-9999", "reason": "damaged"}))
    assert result["success"] is False


def test_graph_compiles_and_has_expected_nodes():
    from src.graph import build_graph

    app = build_graph()
    nodes = set(app.get_graph().nodes.keys())
    expected = {"triage", "research", "action", "reviewer", "finalize", "escalate"}
    assert expected.issubset(nodes)