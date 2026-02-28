"""cg_integration — Luna ↔ LightRAG/ContextGraph HTTP integration layer.

This module provides an async HTTP client for communicating with the LightRAG
API server (running as a sidecar service on port 9621). Luna calls this client
instead of importing the ContextGraph SDK directly, avoiding the Pydantic 1.x
vs 2.x dependency conflict.

Usage::

    from cg_integration import get_manager

    mgr = get_manager()
    client = mgr.get_cg("acme_corp")
    result = await client.query("What happened in the meeting?", mode="hybrid")

    # At shutdown
    await mgr.shutdown()
"""

from cg_integration.cg_http_client import CGHttpClient
from cg_integration.cg_ingest import (
    RelationContext,
    ingest_conversation,
    ingest_document,
    track_decision,
)
from cg_integration.cg_manager import CGManager, get_manager
from cg_integration.cg_query import (
    cgr3_query_kg,
    find_kg_precedents,
    get_decision_trail,
    query_kg,
)

__all__ = [
    "CGHttpClient",
    "CGManager",
    "RelationContext",
    "cgr3_query_kg",
    "find_kg_precedents",
    "get_decision_trail",
    "get_manager",
    "ingest_conversation",
    "ingest_document",
    "query_kg",
    "track_decision",
]
