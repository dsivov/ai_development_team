"""Async HTTP client wrapper for the LightRAG/ContextGraph REST API.

Wraps all LightRAG REST endpoints needed by Luna: document ingestion, KG
queries, CGR3 iterative reasoning, decision trace emission, and precedent
search. Communicates over HTTP to avoid Pydantic version conflicts.

The LightRAG API server runs as a sidecar in the ``lightrag`` conda env
(Pydantic 2.x) while Luna runs in its own ``luna`` conda env (Pydantic 1.x).
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)


@dataclass
class CGClientConfig:
    """Configuration for the LightRAG HTTP client."""

    base_url: str = os.getenv("CG_SERVER_URL", "http://localhost:9621")
    api_key: Optional[str] = os.getenv("CG_API_KEY")
    timeout: float = float(os.getenv("CG_REQUEST_TIMEOUT", "300"))
    max_connections: int = int(os.getenv("CG_MAX_CONNECTIONS", "20"))
    workspace: Optional[str] = None


class CGHttpClientError(Exception):
    """Raised when the LightRAG API returns a non-success response."""

    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"LightRAG API error {status_code}: {detail}")


class CGServiceUnavailable(CGHttpClientError):
    """Raised when Context Graph mode is not enabled on the server (HTTP 503)."""


class CGHttpClient:
    """Async HTTP client for the LightRAG/ContextGraph API server.

    Parameters
    ----------
    config : CGClientConfig, optional
        Client configuration. Uses environment defaults if not provided.
    """

    def __init__(self, config: Optional[CGClientConfig] = None):
        self._config = config or CGClientConfig()
        self._client: Optional[httpx.AsyncClient] = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            headers: dict[str, str] = {}
            if self._config.api_key:
                headers["X-API-Key"] = self._config.api_key
            if self._config.workspace:
                headers["LIGHTRAG-WORKSPACE"] = self._config.workspace
            self._client = httpx.AsyncClient(
                base_url=self._config.base_url,
                headers=headers,
                timeout=httpx.Timeout(self._config.timeout),
                limits=httpx.Limits(
                    max_connections=self._config.max_connections,
                    max_keepalive_connections=self._config.max_connections,
                ),
            )
        return self._client

    async def __aenter__(self) -> "CGHttpClient":
        await self._get_client()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close()

    async def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    # ------------------------------------------------------------------
    # Health
    # ------------------------------------------------------------------

    async def health(self) -> dict[str, Any]:
        """Check server health.

        Returns
        -------
        dict
            Server health payload including status, configuration, and version.
        """
        client = await self._get_client()
        resp = await client.get("/health")
        self._raise_for_status(resp)
        return resp.json()

    # ------------------------------------------------------------------
    # Document Ingestion
    # ------------------------------------------------------------------

    async def insert_text(
        self,
        text: str,
        *,
        file_source: Optional[str] = None,
    ) -> dict[str, Any]:
        """Insert a single text document into the knowledge graph.

        Parameters
        ----------
        text : str
            The document text to ingest.
        file_source : str, optional
            Source identifier for provenance tracking.

        Returns
        -------
        dict
            Response with ``status``, ``message``, and ``track_id``.
        """
        payload: dict[str, Any] = {"text": text}
        if file_source is not None:
            payload["file_source"] = file_source
        client = await self._get_client()
        resp = await client.post("/documents/text", json=payload)
        self._raise_for_status(resp)
        return resp.json()

    async def insert_texts(
        self,
        texts: list[str],
        *,
        file_sources: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        """Insert multiple text documents in a single request.

        Parameters
        ----------
        texts : list[str]
            List of document texts.
        file_sources : list[str], optional
            Parallel list of source identifiers.

        Returns
        -------
        dict
            Response with ``status``, ``message``, and ``track_id``.
        """
        payload: dict[str, Any] = {"texts": texts}
        if file_sources is not None:
            payload["file_sources"] = file_sources
        client = await self._get_client()
        resp = await client.post("/documents/texts", json=payload)
        self._raise_for_status(resp)
        return resp.json()

    async def track_status(self, track_id: str) -> dict[str, Any]:
        """Check the processing status of a document insertion.

        Parameters
        ----------
        track_id : str
            The ``track_id`` returned by an insert call.

        Returns
        -------
        dict
            Status payload with ``status``, ``message``, and metadata.
        """
        client = await self._get_client()
        resp = await client.get(f"/documents/track_status/{track_id}")
        self._raise_for_status(resp)
        return resp.json()

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    async def query(
        self,
        query: str,
        *,
        mode: str = "hybrid",
        only_need_context: bool = False,
        top_k: Optional[int] = None,
        conversation_history: Optional[list[dict[str, str]]] = None,
    ) -> dict[str, Any]:
        """Run a standard RAG query against the knowledge graph.

        Parameters
        ----------
        query : str
            The natural language question.
        mode : str
            Query mode: ``local``, ``global``, ``hybrid``, ``naive``,
            ``mix``, or ``bypass``.
        only_need_context : bool
            If True, return raw KG context without LLM generation.
        top_k : int, optional
            Number of top entities/relations to retrieve.
        conversation_history : list, optional
            Prior conversation turns for contextual queries.

        Returns
        -------
        dict
            Response with ``response`` text and optional ``references``.
        """
        payload: dict[str, Any] = {"query": query, "mode": mode}
        if only_need_context:
            payload["only_need_context"] = True
        if top_k is not None:
            payload["top_k"] = top_k
        if conversation_history is not None:
            payload["conversation_history"] = conversation_history
        client = await self._get_client()
        resp = await client.post("/query", json=payload)
        self._raise_for_status(resp)
        return resp.json()

    async def cgr3_query(
        self,
        query: str,
        *,
        mode: str = "hybrid",
        max_iterations: int = 3,
        top_k: Optional[int] = None,
    ) -> dict[str, Any]:
        """Run a CGR3 iterative reasoning query (multi-hop).

        Parameters
        ----------
        query : str
            The natural language question.
        mode : str
            Query mode (default ``hybrid``).
        max_iterations : int
            Maximum reasoning iterations (1–10, default 3).
        top_k : int, optional
            Entities/relations retrieved per iteration.

        Returns
        -------
        dict
            Response with ``response`` text and optional ``references``.
        """
        payload: dict[str, Any] = {
            "query": query,
            "mode": mode,
            "max_iterations": max_iterations,
        }
        if top_k is not None:
            payload["top_k"] = top_k
        client = await self._get_client()
        resp = await client.post("/cgr3/query", json=payload)
        self._raise_for_status(resp)
        return resp.json()

    # ------------------------------------------------------------------
    # Decision Traces
    # ------------------------------------------------------------------

    async def emit_decision(
        self,
        src: str,
        tgt: str,
        relation_type: str,
        relation_context: dict[str, Any],
    ) -> dict[str, Any]:
        """Record a decision trace edge in the knowledge graph.

        Parameters
        ----------
        src : str
            Source (head) entity name.
        tgt : str
            Target (tail) entity name.
        relation_type : str
            Relationship keyword (e.g. ``APPROVED_BUDGET_INCREASE``).
        relation_context : dict
            Context fields: ``supporting_sentences``, ``temporal_info``,
            ``quantitative_data``, ``decision_trace``, ``provenance``,
            ``approved_by``, ``approved_via``, ``valid_from``,
            ``valid_until``, ``policy_ref``, ``confidence_score``.

        Returns
        -------
        dict
            ``{"status": "ok", "edge": "src -> tgt"}``.
        """
        payload = {
            "src": src,
            "tgt": tgt,
            "relation_type": relation_type,
            "relation_context": relation_context,
        }
        client = await self._get_client()
        resp = await client.post("/graph/decision/emit", json=payload)
        self._raise_for_status(resp)
        return resp.json()

    async def search_decisions(
        self,
        query_text: str,
        *,
        top_k: int = 10,
        min_confidence: float = 0.0,
    ) -> dict[str, Any]:
        """Semantic search for decision precedents.

        Parameters
        ----------
        query_text : str
            Natural language description of the decision scenario.
        top_k : int
            Maximum results to return (1–100).
        min_confidence : float
            Minimum confidence threshold (0.0–1.0).

        Returns
        -------
        dict
            ``{"query": ..., "total_count": ..., "results": [...]}``.
        """
        params = {
            "q": query_text,
            "top_k": top_k,
            "min_confidence": min_confidence,
        }
        client = await self._get_client()
        resp = await client.get("/graph/decisions/search", params=params)
        self._raise_for_status(resp)
        return resp.json()

    async def list_decisions(
        self,
        *,
        approved_by: Optional[str] = None,
        approved_via: Optional[str] = None,
        policy_ref: Optional[str] = None,
        min_confidence: Optional[float] = None,
        active_as_of: Optional[str] = None,
    ) -> dict[str, Any]:
        """List and filter decision traces.

        All parameters are optional and ANDed together.

        Returns
        -------
        dict
            ``{"total_count": ..., "decisions": [...]}``.
        """
        params: dict[str, Any] = {}
        if approved_by is not None:
            params["approved_by"] = approved_by
        if approved_via is not None:
            params["approved_via"] = approved_via
        if policy_ref is not None:
            params["policy_ref"] = policy_ref
        if min_confidence is not None:
            params["min_confidence"] = min_confidence
        if active_as_of is not None:
            params["active_as_of"] = active_as_of
        client = await self._get_client()
        resp = await client.get("/graph/decisions", params=params)
        self._raise_for_status(resp)
        return resp.json()

    # ------------------------------------------------------------------
    # Graph Inspection
    # ------------------------------------------------------------------

    async def get_edge_context(
        self,
        src: str,
        tgt: str,
    ) -> dict[str, Any]:
        """Get the relation context for a specific edge.

        Parameters
        ----------
        src : str
            Source entity name.
        tgt : str
            Target entity name.

        Returns
        -------
        dict
            Edge data with ``relation_context`` (or null if none).
        """
        client = await self._get_client()
        resp = await client.get(
            "/graph/edge/context", params={"src": src, "tgt": tgt}
        )
        self._raise_for_status(resp)
        return resp.json()

    async def get_entity_edges(self, entity_name: str) -> dict[str, Any]:
        """Get all context-enriched edges for an entity.

        Parameters
        ----------
        entity_name : str
            The entity to look up.

        Returns
        -------
        dict
            ``{"entity_name": ..., "total_count": ..., "edges": [...]}``.
        """
        client = await self._get_client()
        resp = await client.get(
            "/graph/entity/edges-with-context",
            params={"entity_name": entity_name},
        )
        self._raise_for_status(resp)
        return resp.json()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _raise_for_status(resp: httpx.Response) -> None:
        """Translate HTTP errors into domain-specific exceptions."""
        if resp.is_success:
            return
        try:
            body = resp.json()
            detail = body.get("detail", body.get("message", resp.text))
        except Exception:
            detail = resp.text
        if resp.status_code == 503:
            raise CGServiceUnavailable(resp.status_code, detail)
        raise CGHttpClientError(resp.status_code, detail)