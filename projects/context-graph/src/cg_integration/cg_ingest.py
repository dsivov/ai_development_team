"""Conversation ingestion and decision tracking for the Knowledge Graph.

Provides functions for ingesting conversations and documents into a company's
Knowledge Graph, and for recording decision events with full audit trails.

All operations route through the :func:`~cg_integration.cg_manager.get_manager`
singleton, which manages per-company HTTP clients to the LightRAG API server.

Usage::

    from cg_integration.cg_ingest import (
        ingest_conversation, ingest_document, track_decision, RelationContext,
    )

    # Ingest a conversation (messages pre-fetched by caller)
    result = await ingest_conversation(
        company="acme_corp",
        opp_id="OPP-12345",
        messages=[
            {"role": "customer", "content": "Hi", "timestamp": "2026-01-15T10:00:00Z"},
            {"role": "agent", "content": "Hello!", "timestamp": "2026-01-15T10:01:00Z"},
        ],
    )

    # Track a decision
    await track_decision(
        company="acme_corp",
        src_entity="agent_bob",
        tgt_entity="opportunity:OPP-12345",
        relation_type="CLOSED_WON",
        context=RelationContext(
            decision_trace="Contract signed after final negotiation",
            approved_by="bob@company.com",
            confidence_score=1.0,
            provenance="luna:opportunity_update",
        ),
    )
"""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from typing import Any, Optional

from cg_integration.cg_manager import get_manager

logger = logging.getLogger(__name__)


@dataclass
class RelationContext:
    """Context metadata for a decision trace edge.

    Maps to the LightRAG RelationContext structure with 11 fields
    organized into 4 categories: Evidence & Provenance, Temporal Validity,
    Decision Lineage, and Quantitative Data.
    """

    # Evidence & Provenance
    supporting_sentences: list[str] = field(default_factory=list)
    provenance: Optional[str] = None
    confidence_score: float = 1.0

    # Temporal Validity
    temporal_info: Optional[str] = None
    valid_from: Optional[str] = None
    valid_until: Optional[str] = None

    # Decision Lineage
    decision_trace: Optional[str] = None
    approved_by: Optional[str] = None
    approved_via: Optional[str] = None
    policy_ref: Optional[str] = None

    # Quantitative Data
    quantitative_data: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dict, omitting ``None`` values."""
        return {k: v for k, v in asdict(self).items() if v is not None}


async def ingest_conversation(
    company: str,
    opp_id: str,
    messages: list[dict[str, str]],
    *,
    customer_name: str = "Customer",
    agent_name: str = "Agent",
) -> dict[str, Any]:
    """Ingest a full conversation into the company's Knowledge Graph.

    Formats conversation messages into a structured document and sends it
    to the LightRAG API for entity/relation extraction.

    The caller is responsible for fetching conversation messages (e.g. via
    Luna's ``build_chat_no_wait(opp_id)``). This keeps the module decoupled
    from Luna internals.

    Parameters
    ----------
    company : str
        Company identifier for multi-tenant isolation.
    opp_id : str
        Opportunity ID for provenance tracking.
    messages : list[dict[str, str]]
        Pre-fetched conversation messages. Each dict should contain:
        ``role`` ("customer", "agent", or "system"), ``content`` (text),
        and optionally ``timestamp`` (ISO-8601).
    customer_name : str
        Customer display name for the document header.
    agent_name : str
        Agent display name for the document header.

    Returns
    -------
    dict
        LightRAG response with ``status``, ``message``, and ``track_id``.
    """
    document = _format_conversation(
        messages, customer_name=customer_name, agent_name=agent_name,
    )

    mgr = get_manager()
    client = mgr.get_cg(company)
    result = await client.insert_text(
        document, file_source=f"luna:conversation:{opp_id}",
    )

    logger.info(
        "Ingested conversation opp_id=%s for company=%s", opp_id, company,
    )
    return result


async def ingest_document(
    company: str,
    text: str,
    metadata: Optional[dict[str, str]] = None,
) -> dict[str, Any]:
    """Ingest an arbitrary document into the company's Knowledge Graph.

    Useful for onboarding product catalogs, policy documents, pricing
    guides, and other reference material.

    Parameters
    ----------
    company : str
        Company identifier for multi-tenant isolation.
    text : str
        Document text content.
    metadata : dict, optional
        Document metadata (e.g. ``{"source": "policy_doc", "date": "..."}``).
        If provided, prepended as a header to the document text.

    Returns
    -------
    dict
        LightRAG response with ``status``, ``message``, and ``track_id``.
    """
    document = text
    file_source = None

    if metadata:
        header_lines = [f"{k}: {v}" for k, v in metadata.items()]
        document = "\n".join(header_lines) + "\n\n" + text
        file_source = metadata.get("source")

    mgr = get_manager()
    client = mgr.get_cg(company)
    result = await client.insert_text(document, file_source=file_source)

    logger.info(
        "Ingested document for company=%s (source=%s)", company, file_source,
    )
    return result


async def track_decision(
    company: str,
    src_entity: str,
    tgt_entity: str,
    relation_type: str,
    context: RelationContext,
) -> dict[str, Any]:
    """Record a decision event in the Knowledge Graph.

    Creates a directed edge from *src_entity* to *tgt_entity* with the
    given *relation_type* and full decision context. The decision is also
    indexed in the decision vector store for semantic precedent search.

    Parameters
    ----------
    company : str
        Company identifier for multi-tenant isolation.
    src_entity : str
        Source entity (e.g. ``"agent_bob"`` or ``"system"``).
    tgt_entity : str
        Target entity (e.g. ``"opportunity:OPP-12345"``).
    relation_type : str
        Decision type keyword (e.g. ``"CLOSED_WON"``, ``"APPROVED_DISCOUNT"``).
    context : RelationContext
        Full decision context with supporting evidence, temporal info,
        approval chain, and quantitative data.

    Returns
    -------
    dict
        ``{"status": "ok", "edge": "src -> tgt"}``.
    """
    mgr = get_manager()
    client = mgr.get_cg(company)
    result = await client.emit_decision(
        src=src_entity,
        tgt=tgt_entity,
        relation_type=relation_type,
        relation_context=context.to_dict(),
    )

    logger.info(
        "Tracked decision: %s -[%s]-> %s for company=%s",
        src_entity, relation_type, tgt_entity, company,
    )
    return result


def _format_conversation(
    messages: list[dict[str, str]],
    *,
    customer_name: str = "Customer",
    agent_name: str = "Agent",
) -> str:
    """Format conversation messages into a structured document for KG ingestion."""
    lines = [f"Conversation: {customer_name} ↔ {agent_name}", ""]

    for msg in messages:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        timestamp = msg.get("timestamp", "")

        if role == "customer":
            display_role = customer_name
        elif role == "agent":
            display_role = agent_name
        else:
            display_role = role.capitalize()

        if timestamp:
            lines.append(f"[{timestamp}] {display_role}: {content}")
        else:
            lines.append(f"{display_role}: {content}")

    return "\n".join(lines)
