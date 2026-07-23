"""
Minimal knowledge base for the Research Agent.

This uses simple keyword overlap so the project has zero extra
dependencies out of the box. Swap `search()` for a real vector store
(Chroma, Pinecone, pgvector, etc.) + embeddings to upgrade this to true
RAG -- the rest of the graph doesn't need to change.
"""

from __future__ import annotations

_DOCS = [
    "Refund policy: Orders can be refunded within 30 days of delivery. "
    "Refunds are processed to the original payment method within 5-7 business days.",

    "Password resets: Customers can reset their password via the 'Forgot "
    "Password' link. Reset links expire after 1 hour for security reasons.",

    "Shipping delays: Standard shipping takes 3-5 business days. If an "
    "order is delayed beyond 10 business days, offer a refund or store credit.",

    "Escalation policy: Any ticket involving legal threats, safety issues, "
    "or repeated unresolved complaints should be escalated to a human agent "
    "immediately rather than auto-resolved.",

    "Account security: Never share account details or reset links over "
    "email. Always verify identity via the registered email address only.",
]


def search(query: str, top_k: int = 2) -> list[str]:
    query_words = set(query.lower().split())
    scored = []
    for doc in _DOCS:
        doc_words = set(doc.lower().split())
        overlap = len(query_words & doc_words)
        if overlap > 0:
            scored.append((overlap, doc))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [doc for _, doc in scored[:top_k]] or [_DOCS[3]]  # fallback: escalation policy