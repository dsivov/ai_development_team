"""Comprehensive unit tests for cg_integration.cg_manager.

Tests the CGManager singleton, LRU eviction, per-company client isolation,
shutdown lifecycle, introspection properties, and the get_manager factory.
"""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from cg_integration.cg_http_client import CGHttpClient
from cg_integration.cg_manager import CGManager, get_manager, reset_manager


# ======================================================================
# Singleton (get_manager / reset_manager)
# ======================================================================


class TestSingleton:
    """Tests for the module-level singleton pattern."""

    def test_get_manager_returns_same_instance(self):
        mgr1 = get_manager()
        mgr2 = get_manager()
        assert mgr1 is mgr2

    def test_reset_manager_clears_singleton(self):
        mgr1 = get_manager()
        reset_manager()
        mgr2 = get_manager()
        assert mgr1 is not mgr2

    def test_get_manager_ignores_args_after_first(self):
        mgr1 = get_manager(base_url="http://first:1111")
        mgr2 = get_manager(base_url="http://second:2222")
        assert mgr1 is mgr2
        assert mgr1._base_url == "http://first:1111"

    def test_get_manager_custom_params(self):
        mgr = get_manager(
            base_url="http://custom:8080",
            api_key="key-abc",
            max_instances=10,
        )
        assert mgr._base_url == "http://custom:8080"
        assert mgr._api_key == "key-abc"
        assert mgr._max_instances == 10


# ======================================================================
# CGManager.__init__
# ======================================================================


class TestCGManagerInit:
    """Tests for CGManager initialization."""

    def test_defaults(self):
        mgr = CGManager()
        assert mgr._base_url == "http://localhost:9621"
        assert mgr._max_instances == 50
        assert mgr._clients == {}

    def test_custom_params(self):
        mgr = CGManager(
            base_url="http://test:1234",
            api_key="my-key",
            max_instances=5,
        )
        assert mgr._base_url == "http://test:1234"
        assert mgr._api_key == "my-key"
        assert mgr._max_instances == 5

    @patch.dict("os.environ", {"CG_MAX_INSTANCES": "10"})
    def test_max_instances_from_env(self):
        mgr = CGManager()
        assert mgr._max_instances == 10


# ======================================================================
# get_cg
# ======================================================================


class TestGetCg:
    """Tests for CGManager.get_cg() — client creation and caching."""

    def test_returns_cg_http_client(self):
        mgr = CGManager(base_url="http://test:9621")
        client = mgr.get_cg("acme")
        assert isinstance(client, CGHttpClient)

    def test_caches_client_for_same_company(self):
        mgr = CGManager(base_url="http://test:9621")
        client1 = mgr.get_cg("acme")
        client2 = mgr.get_cg("acme")
        assert client1 is client2

    def test_different_company_different_client(self):
        mgr = CGManager(base_url="http://test:9621")
        c1 = mgr.get_cg("acme")
        c2 = mgr.get_cg("globex")
        assert c1 is not c2

    def test_client_config_uses_workspace(self):
        mgr = CGManager(base_url="http://test:9621", api_key="key-x")
        client = mgr.get_cg("acme_corp")
        assert client._config.workspace == "acme_corp"
        assert client._config.base_url == "http://test:9621"
        assert client._config.api_key == "key-x"

    def test_size_reflects_client_count(self):
        mgr = CGManager(base_url="http://test:9621")
        assert mgr.size == 0
        mgr.get_cg("a")
        assert mgr.size == 1
        mgr.get_cg("b")
        assert mgr.size == 2
        mgr.get_cg("a")  # cache hit
        assert mgr.size == 2


# ======================================================================
# LRU eviction
# ======================================================================


class TestLRUEviction:
    """Tests for the LRU eviction policy."""

    def test_evicts_oldest_when_over_max(self):
        mgr = CGManager(base_url="http://test:9621", max_instances=2)
        mgr.get_cg("a")
        mgr.get_cg("b")
        assert mgr.size == 2

        # Adding a third should evict "a" (oldest)
        mgr.get_cg("c")
        assert mgr.size == 2
        assert "a" not in mgr.active_companies
        assert "b" in mgr.active_companies
        assert "c" in mgr.active_companies

    def test_lru_refresh_on_access(self):
        mgr = CGManager(base_url="http://test:9621", max_instances=2)
        mgr.get_cg("a")
        mgr.get_cg("b")
        mgr.get_cg("a")  # refresh "a" — now "b" is oldest

        mgr.get_cg("c")  # should evict "b"
        assert "a" in mgr.active_companies
        assert "b" not in mgr.active_companies
        assert "c" in mgr.active_companies

    def test_eviction_order_multiple(self):
        mgr = CGManager(base_url="http://test:9621", max_instances=3)
        for name in ["a", "b", "c"]:
            mgr.get_cg(name)

        # Access "a" to make it most recent
        mgr.get_cg("a")
        # Now order is b, c, a (b is oldest)

        mgr.get_cg("d")  # evicts "b"
        assert mgr.active_companies == ["c", "a", "d"]

    def test_max_instances_one(self):
        mgr = CGManager(base_url="http://test:9621", max_instances=1)
        mgr.get_cg("a")
        mgr.get_cg("b")
        assert mgr.size == 1
        assert mgr.active_companies == ["b"]


# ======================================================================
# Introspection
# ======================================================================


class TestIntrospection:
    """Tests for active_companies and size properties."""

    def test_active_companies_empty(self):
        mgr = CGManager()
        assert mgr.active_companies == []

    def test_active_companies_order(self):
        mgr = CGManager(base_url="http://test:9621")
        mgr.get_cg("alpha")
        mgr.get_cg("beta")
        mgr.get_cg("gamma")
        assert mgr.active_companies == ["alpha", "beta", "gamma"]

    def test_active_companies_after_refresh(self):
        mgr = CGManager(base_url="http://test:9621")
        mgr.get_cg("alpha")
        mgr.get_cg("beta")
        mgr.get_cg("alpha")  # refresh
        assert mgr.active_companies == ["beta", "alpha"]

    def test_size_property(self):
        mgr = CGManager(base_url="http://test:9621")
        assert mgr.size == 0
        mgr.get_cg("x")
        assert mgr.size == 1


# ======================================================================
# Shutdown
# ======================================================================


class TestShutdown:
    """Tests for CGManager.shutdown() and context manager."""

    @pytest.mark.asyncio
    async def test_shutdown_closes_all_clients(self):
        mgr = CGManager(base_url="http://test:9621")
        c1 = mgr.get_cg("a")
        c2 = mgr.get_cg("b")
        c1.close = AsyncMock()
        c2.close = AsyncMock()

        await mgr.shutdown()
        c1.close.assert_awaited_once()
        c2.close.assert_awaited_once()
        assert mgr.size == 0

    @pytest.mark.asyncio
    async def test_shutdown_clears_cache(self):
        mgr = CGManager(base_url="http://test:9621")
        mgr.get_cg("a")
        mgr.get_cg("b")
        assert mgr.size == 2

        # Mock close to avoid real HTTP
        for client in mgr._clients.values():
            client.close = AsyncMock()

        await mgr.shutdown()
        assert mgr.size == 0
        assert mgr.active_companies == []

    @pytest.mark.asyncio
    async def test_shutdown_handles_close_error(self):
        mgr = CGManager(base_url="http://test:9621")
        c1 = mgr.get_cg("a")
        c2 = mgr.get_cg("b")
        c1.close = AsyncMock(side_effect=Exception("connection reset"))
        c2.close = AsyncMock()

        # Should not raise — logs warning instead
        await mgr.shutdown()
        assert mgr.size == 0

    @pytest.mark.asyncio
    async def test_shutdown_idempotent(self):
        mgr = CGManager(base_url="http://test:9621")
        c1 = mgr.get_cg("a")
        c1.close = AsyncMock()

        await mgr.shutdown()
        await mgr.shutdown()  # should be a no-op, no error
        assert mgr.size == 0

    @pytest.mark.asyncio
    async def test_context_manager(self):
        async with CGManager(base_url="http://test:9621") as mgr:
            c = mgr.get_cg("a")
            c.close = AsyncMock()
        # After exiting context, shutdown should have been called
        c.close.assert_awaited_once()
        assert mgr.size == 0

    @pytest.mark.asyncio
    async def test_context_manager_aenter_returns_self(self):
        mgr = CGManager(base_url="http://test:9621")
        result = await mgr.__aenter__()
        assert result is mgr
        await mgr.shutdown()
