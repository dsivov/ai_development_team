"""Singleton manager for per-company ContextGraph HTTP clients.

Provides :class:`CGManager`, which lazily creates and caches
:class:`CGHttpClient` instances keyed by company name. Each client is
configured with a ``LIGHTRAG-WORKSPACE`` header so the LightRAG API server
routes requests to the correct per-company storage directory.

An LRU eviction policy ensures memory stays bounded when many companies
are active.

Usage::

    from cg_integration.cg_manager import get_manager

    mgr = get_manager()
    client = mgr.get_cg("acme_corp")
    result = await client.query("latest deals", mode="hybrid")

    # At shutdown
    await mgr.shutdown()
"""

from __future__ import annotations

import logging
import os
from collections import OrderedDict
from typing import Optional

from cg_integration.cg_http_client import CGClientConfig, CGHttpClient

logger = logging.getLogger(__name__)

_instance: Optional[CGManager] = None


class CGManager:
    """Singleton manager for per-company ContextGraph HTTP clients.

    Parameters
    ----------
    base_url : str, optional
        LightRAG API server URL. Defaults to ``CG_SERVER_URL`` env var
        or ``http://localhost:9621``.
    api_key : str, optional
        API key for authentication. Defaults to ``CG_API_KEY`` env var.
    max_instances : int, optional
        Maximum cached clients before LRU eviction. Defaults to
        ``CG_MAX_INSTANCES`` env var or 50.
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        max_instances: Optional[int] = None,
    ):
        self._base_url = base_url or os.getenv(
            "CG_SERVER_URL", "http://localhost:9621"
        )
        self._api_key = api_key or os.getenv("CG_API_KEY")
        self._max_instances = max_instances or int(
            os.getenv("CG_MAX_INSTANCES", "50")
        )
        self._clients: OrderedDict[str, CGHttpClient] = OrderedDict()

    # ------------------------------------------------------------------
    # Client access
    # ------------------------------------------------------------------

    def get_cg(self, company: str) -> CGHttpClient:
        """Return an HTTP client scoped to *company*.

        Creates a new :class:`CGHttpClient` on first access. Subsequent
        calls return the cached instance and refresh its LRU position.
        When the cache exceeds ``max_instances``, the least-recently-used
        client is evicted (and its connection pool scheduled for close).

        Parameters
        ----------
        company : str
            Company identifier used as the ``LIGHTRAG-WORKSPACE`` header
            value, routing requests to the company's isolated storage.

        Returns
        -------
        CGHttpClient
            Configured HTTP client for the given company.
        """
        if company in self._clients:
            self._clients.move_to_end(company)
            return self._clients[company]

        config = CGClientConfig(
            base_url=self._base_url,
            api_key=self._api_key,
            workspace=company,
        )
        client = CGHttpClient(config=config)
        self._clients[company] = client

        if len(self._clients) > self._max_instances:
            self._evict_oldest()

        logger.debug("Created CG client for company=%s", company)
        return client

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def shutdown(self) -> None:
        """Close all active HTTP clients and clear the cache."""
        for company, client in list(self._clients.items()):
            try:
                await client.close()
            except Exception:
                logger.warning(
                    "Error closing CG client for company=%s", company,
                    exc_info=True,
                )
        self._clients.clear()
        logger.info("CGManager shut down — all clients closed")

    async def __aenter__(self) -> CGManager:
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.shutdown()

    # ------------------------------------------------------------------
    # Introspection
    # ------------------------------------------------------------------

    @property
    def active_companies(self) -> list[str]:
        """Return list of companies with active clients (most recent last)."""
        return list(self._clients.keys())

    @property
    def size(self) -> int:
        """Return number of cached clients."""
        return len(self._clients)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _evict_oldest(self) -> None:
        """Remove the least-recently-used client from the cache."""
        company, client = self._clients.popitem(last=False)
        logger.info("Evicted CG client for company=%s (LRU)", company)
        # Schedule close in a fire-and-forget manner; if we're in an async
        # context the caller can await shutdown() later for a clean exit.
        try:
            import asyncio
            loop = asyncio.get_running_loop()
            loop.create_task(client.close())
        except RuntimeError:
            # No running loop — caller is responsible for cleanup.
            pass


def get_manager(
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    max_instances: Optional[int] = None,
) -> CGManager:
    """Return the singleton :class:`CGManager` instance.

    On first call, creates the instance with the given (or default) config.
    Subsequent calls return the existing instance (arguments are ignored).
    """
    global _instance
    if _instance is None:
        _instance = CGManager(
            base_url=base_url,
            api_key=api_key,
            max_instances=max_instances,
        )
    return _instance


def reset_manager() -> None:
    """Reset the singleton (for testing only)."""
    global _instance
    _instance = None
