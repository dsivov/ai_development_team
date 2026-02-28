"""Comprehensive unit tests for cg_integration.cg_http_client.

Tests the CGHttpClient wrapper, CGClientConfig, and custom exceptions.
All HTTP interactions are mocked — no live server needed.
"""

import os
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from cg_integration.cg_http_client import (
    CGClientConfig,
    CGHttpClient,
    CGHttpClientError,
    CGServiceUnavailable,
)


# ======================================================================
# CGClientConfig
# ======================================================================


class TestCGClientConfig:
    """Tests for CGClientConfig dataclass."""

    def test_defaults(self):
        config = CGClientConfig()
        assert config.base_url == os.getenv(
            "CG_SERVER_URL", "http://localhost:9621"
        )
        assert config.timeout == float(os.getenv("CG_REQUEST_TIMEOUT", "300"))
        assert config.max_connections == int(
            os.getenv("CG_MAX_CONNECTIONS", "20")
        )
        assert config.workspace is None

    def test_custom_values(self):
        config = CGClientConfig(
            base_url="http://custom:8080",
            api_key="test-key-123",
            timeout=60.0,
            max_connections=10,
            workspace="acme",
        )
        assert config.base_url == "http://custom:8080"
        assert config.api_key == "test-key-123"
        assert config.timeout == 60.0
        assert config.max_connections == 10
        assert config.workspace == "acme"

    @patch.dict(os.environ, {"CG_SERVER_URL": "http://env:1234"})
    def test_env_var_base_url(self):
        config = CGClientConfig()
        assert config.base_url == "http://env:1234"


# ======================================================================
# Custom exceptions
# ======================================================================


class TestExceptions:
    """Tests for CGHttpClientError and CGServiceUnavailable."""

    def test_client_error_attributes(self):
        err = CGHttpClientError(400, "Bad request body")
        assert err.status_code == 400
        assert err.detail == "Bad request body"
        assert "400" in str(err)
        assert "Bad request" in str(err)

    def test_service_unavailable_is_subclass(self):
        err = CGServiceUnavailable(503, "CG mode not enabled")
        assert isinstance(err, CGHttpClientError)
        assert err.status_code == 503

    def test_client_error_is_exception(self):
        with pytest.raises(CGHttpClientError):
            raise CGHttpClientError(500, "Internal error")


# ======================================================================
# CGHttpClient lifecycle
# ======================================================================


class TestCGHttpClientLifecycle:
    """Tests for client creation, context manager, and close."""

    @pytest.mark.asyncio
    async def test_get_client_creates_httpx_client(self):
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        http = await client._get_client()
        assert isinstance(http, httpx.AsyncClient)
        await client.close()

    @pytest.mark.asyncio
    async def test_get_client_reuses_existing(self):
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        http1 = await client._get_client()
        http2 = await client._get_client()
        assert http1 is http2
        await client.close()

    @pytest.mark.asyncio
    async def test_close_sets_client_none(self):
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        await client._get_client()
        assert client._client is not None
        await client.close()
        assert client._client is None

    @pytest.mark.asyncio
    async def test_close_idempotent(self):
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        await client.close()  # no-op, no client created
        await client._get_client()
        await client.close()
        await client.close()  # should not raise
        assert client._client is None

    @pytest.mark.asyncio
    async def test_context_manager(self):
        async with CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        ) as client:
            assert client._client is not None
        assert client._client is None

    @pytest.mark.asyncio
    async def test_api_key_header_set(self):
        config = CGClientConfig(
            base_url="http://test:9621", api_key="secret-key"
        )
        client = CGHttpClient(config=config)
        http = await client._get_client()
        assert http.headers.get("X-API-Key") == "secret-key"
        await client.close()

    @pytest.mark.asyncio
    async def test_no_api_key_header_when_none(self):
        config = CGClientConfig(
            base_url="http://test:9621", api_key=None
        )
        client = CGHttpClient(config=config)
        http = await client._get_client()
        assert "X-API-Key" not in http.headers
        await client.close()

    @pytest.mark.asyncio
    async def test_workspace_header_set(self):
        config = CGClientConfig(
            base_url="http://test:9621", workspace="acme_corp"
        )
        client = CGHttpClient(config=config)
        http = await client._get_client()
        assert http.headers.get("LIGHTRAG-WORKSPACE") == "acme_corp"
        await client.close()

    @pytest.mark.asyncio
    async def test_recreates_client_after_close(self):
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        http1 = await client._get_client()
        await client.close()
        http2 = await client._get_client()
        assert http1 is not http2
        await client.close()


# ======================================================================
# _raise_for_status
# ======================================================================


class TestRaiseForStatus:
    """Tests for the static error translation method."""

    def test_success_no_raise(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"status": "ok"})
        CGHttpClient._raise_for_status(resp)  # should not raise

    def test_503_raises_service_unavailable(self, mock_httpx_response):
        resp = mock_httpx_response(
            503, {"detail": "Context Graph mode is not enabled"}
        )
        with pytest.raises(CGServiceUnavailable) as exc_info:
            CGHttpClient._raise_for_status(resp)
        assert exc_info.value.status_code == 503
        assert "not enabled" in exc_info.value.detail

    def test_400_raises_client_error(self, mock_httpx_response):
        resp = mock_httpx_response(400, {"detail": "Invalid query mode"})
        with pytest.raises(CGHttpClientError) as exc_info:
            CGHttpClient._raise_for_status(resp)
        assert exc_info.value.status_code == 400

    def test_500_raises_client_error(self, mock_httpx_response):
        resp = mock_httpx_response(500, {"message": "Internal server error"})
        with pytest.raises(CGHttpClientError) as exc_info:
            CGHttpClient._raise_for_status(resp)
        assert exc_info.value.status_code == 500
        assert "Internal server error" in exc_info.value.detail

    def test_non_json_error_uses_text(self, mock_httpx_response):
        resp = mock_httpx_response(502, text="Bad Gateway")
        with pytest.raises(CGHttpClientError) as exc_info:
            CGHttpClient._raise_for_status(resp)
        assert "Bad Gateway" in exc_info.value.detail


# ======================================================================
# API endpoint methods (mocked HTTP)
# ======================================================================


class TestHealthEndpoint:
    """Tests for the health() method."""

    @pytest.mark.asyncio
    async def test_health_success(self, mock_httpx_response):
        health_data = {"status": "healthy", "version": "1.0"}
        resp = mock_httpx_response(200, health_data)

        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.get = AsyncMock(return_value=resp)

        result = await client.health()
        assert result == health_data
        client._client.get.assert_called_once_with("/health")

    @pytest.mark.asyncio
    async def test_health_error(self, mock_httpx_response):
        resp = mock_httpx_response(503, {"detail": "Server starting"})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.get = AsyncMock(return_value=resp)

        with pytest.raises(CGServiceUnavailable):
            await client.health()


class TestInsertText:
    """Tests for insert_text()."""

    @pytest.mark.asyncio
    async def test_insert_text_basic(self, mock_httpx_response):
        resp = mock_httpx_response(
            200, {"status": "ok", "message": "inserted", "track_id": "t123"}
        )
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.post = AsyncMock(return_value=resp)

        result = await client.insert_text("hello world")
        assert result["track_id"] == "t123"
        client._client.post.assert_called_once_with(
            "/documents/text", json={"text": "hello world"}
        )

    @pytest.mark.asyncio
    async def test_insert_text_with_file_source(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"status": "ok", "track_id": "t456"})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.post = AsyncMock(return_value=resp)

        result = await client.insert_text(
            "doc text", file_source="luna:conversation:OPP-123"
        )
        assert result["track_id"] == "t456"
        call_payload = client._client.post.call_args[1]["json"]
        assert call_payload["file_source"] == "luna:conversation:OPP-123"

    @pytest.mark.asyncio
    async def test_insert_text_no_file_source(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"status": "ok"})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.post = AsyncMock(return_value=resp)

        await client.insert_text("text only")
        call_payload = client._client.post.call_args[1]["json"]
        assert "file_source" not in call_payload


class TestInsertTexts:
    """Tests for insert_texts()."""

    @pytest.mark.asyncio
    async def test_insert_texts_basic(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"status": "ok", "track_id": "t789"})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.post = AsyncMock(return_value=resp)

        result = await client.insert_texts(["doc1", "doc2"])
        call_payload = client._client.post.call_args[1]["json"]
        assert call_payload["texts"] == ["doc1", "doc2"]
        assert "file_sources" not in call_payload

    @pytest.mark.asyncio
    async def test_insert_texts_with_sources(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"status": "ok"})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.post = AsyncMock(return_value=resp)

        await client.insert_texts(
            ["doc1", "doc2"], file_sources=["src1", "src2"]
        )
        call_payload = client._client.post.call_args[1]["json"]
        assert call_payload["file_sources"] == ["src1", "src2"]


class TestTrackStatus:
    """Tests for track_status()."""

    @pytest.mark.asyncio
    async def test_track_status(self, mock_httpx_response):
        resp = mock_httpx_response(
            200, {"status": "completed", "message": "done"}
        )
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.get = AsyncMock(return_value=resp)

        result = await client.track_status("track-abc")
        assert result["status"] == "completed"
        client._client.get.assert_called_once_with(
            "/documents/track_status/track-abc"
        )


class TestQuery:
    """Tests for query()."""

    @pytest.mark.asyncio
    async def test_query_basic(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"response": "Answer text"})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.post = AsyncMock(return_value=resp)

        result = await client.query("What happened?")
        assert result["response"] == "Answer text"
        call_payload = client._client.post.call_args[1]["json"]
        assert call_payload["query"] == "What happened?"
        assert call_payload["mode"] == "hybrid"  # default
        assert "only_need_context" not in call_payload

    @pytest.mark.asyncio
    async def test_query_with_all_options(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"response": "context data"})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.post = AsyncMock(return_value=resp)

        history = [{"role": "user", "content": "previous turn"}]
        await client.query(
            "Tell me more",
            mode="local",
            only_need_context=True,
            top_k=10,
            conversation_history=history,
        )
        call_payload = client._client.post.call_args[1]["json"]
        assert call_payload["mode"] == "local"
        assert call_payload["only_need_context"] is True
        assert call_payload["top_k"] == 10
        assert call_payload["conversation_history"] == history

    @pytest.mark.asyncio
    async def test_query_omits_none_options(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"response": ""})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.post = AsyncMock(return_value=resp)

        await client.query("test", mode="global")
        call_payload = client._client.post.call_args[1]["json"]
        assert "top_k" not in call_payload
        assert "conversation_history" not in call_payload
        assert "only_need_context" not in call_payload


class TestCgr3Query:
    """Tests for cgr3_query()."""

    @pytest.mark.asyncio
    async def test_cgr3_query_basic(self, mock_httpx_response):
        resp = mock_httpx_response(
            200, {"response": "Reasoning chain answer"}
        )
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.post = AsyncMock(return_value=resp)

        result = await client.cgr3_query("Complex question")
        assert result["response"] == "Reasoning chain answer"
        call_payload = client._client.post.call_args[1]["json"]
        assert call_payload["query"] == "Complex question"
        assert call_payload["mode"] == "hybrid"
        assert call_payload["max_iterations"] == 3

    @pytest.mark.asyncio
    async def test_cgr3_query_custom_params(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"response": "answer"})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.post = AsyncMock(return_value=resp)

        await client.cgr3_query(
            "Why?", mode="local", max_iterations=5, top_k=30
        )
        call_payload = client._client.post.call_args[1]["json"]
        assert call_payload["max_iterations"] == 5
        assert call_payload["top_k"] == 30
        assert call_payload["mode"] == "local"

    @pytest.mark.asyncio
    async def test_cgr3_query_endpoint_path(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"response": ""})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.post = AsyncMock(return_value=resp)

        await client.cgr3_query("test")
        client._client.post.assert_called_once()
        assert client._client.post.call_args[0][0] == "/cgr3/query"


class TestEmitDecision:
    """Tests for emit_decision()."""

    @pytest.mark.asyncio
    async def test_emit_decision(self, mock_httpx_response):
        resp = mock_httpx_response(
            200, {"status": "ok", "edge": "agent -> opp"}
        )
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.post = AsyncMock(return_value=resp)

        context = {"decision_trace": "Approved after review"}
        result = await client.emit_decision(
            "agent_bob", "opp:123", "CLOSED_WON", context
        )
        assert result["status"] == "ok"
        call_payload = client._client.post.call_args[1]["json"]
        assert call_payload["src"] == "agent_bob"
        assert call_payload["tgt"] == "opp:123"
        assert call_payload["relation_type"] == "CLOSED_WON"
        assert call_payload["relation_context"] == context

    @pytest.mark.asyncio
    async def test_emit_decision_endpoint_path(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"status": "ok"})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.post = AsyncMock(return_value=resp)

        await client.emit_decision("a", "b", "REL", {})
        assert (
            client._client.post.call_args[0][0] == "/graph/decision/emit"
        )


class TestSearchDecisions:
    """Tests for search_decisions()."""

    @pytest.mark.asyncio
    async def test_search_decisions(self, mock_httpx_response):
        resp = mock_httpx_response(
            200, {"query": "discount", "total_count": 2, "results": [1, 2]}
        )
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.get = AsyncMock(return_value=resp)

        result = await client.search_decisions(
            "discount approval", top_k=5, min_confidence=0.7
        )
        assert result["total_count"] == 2
        call_params = client._client.get.call_args[1]["params"]
        assert call_params["q"] == "discount approval"
        assert call_params["top_k"] == 5
        assert call_params["min_confidence"] == 0.7

    @pytest.mark.asyncio
    async def test_search_decisions_defaults(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"results": []})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.get = AsyncMock(return_value=resp)

        await client.search_decisions("query")
        call_params = client._client.get.call_args[1]["params"]
        assert call_params["top_k"] == 10
        assert call_params["min_confidence"] == 0.0


class TestListDecisions:
    """Tests for list_decisions()."""

    @pytest.mark.asyncio
    async def test_list_decisions_no_filters(self, mock_httpx_response):
        resp = mock_httpx_response(
            200, {"total_count": 0, "decisions": []}
        )
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.get = AsyncMock(return_value=resp)

        result = await client.list_decisions()
        assert result["decisions"] == []
        call_params = client._client.get.call_args[1]["params"]
        assert call_params == {}

    @pytest.mark.asyncio
    async def test_list_decisions_all_filters(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"total_count": 1, "decisions": [{}]})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.get = AsyncMock(return_value=resp)

        await client.list_decisions(
            approved_by="bob",
            approved_via="email",
            policy_ref="POL-001",
            min_confidence=0.8,
            active_as_of="2026-02-28",
        )
        call_params = client._client.get.call_args[1]["params"]
        assert call_params["approved_by"] == "bob"
        assert call_params["approved_via"] == "email"
        assert call_params["policy_ref"] == "POL-001"
        assert call_params["min_confidence"] == 0.8
        assert call_params["active_as_of"] == "2026-02-28"


class TestGetEdgeContext:
    """Tests for get_edge_context()."""

    @pytest.mark.asyncio
    async def test_get_edge_context(self, mock_httpx_response):
        edge_data = {"src": "A", "tgt": "B", "relation_context": {"k": "v"}}
        resp = mock_httpx_response(200, edge_data)
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.get = AsyncMock(return_value=resp)

        result = await client.get_edge_context("EntityA", "EntityB")
        assert result["relation_context"] == {"k": "v"}
        call_params = client._client.get.call_args[1]["params"]
        assert call_params["src"] == "EntityA"
        assert call_params["tgt"] == "EntityB"


class TestGetEntityEdges:
    """Tests for get_entity_edges()."""

    @pytest.mark.asyncio
    async def test_get_entity_edges(self, mock_httpx_response):
        resp = mock_httpx_response(
            200,
            {"entity_name": "CompanyX", "total_count": 3, "edges": [1, 2, 3]},
        )
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.get = AsyncMock(return_value=resp)

        result = await client.get_entity_edges("CompanyX")
        assert result["total_count"] == 3
        call_params = client._client.get.call_args[1]["params"]
        assert call_params["entity_name"] == "CompanyX"

    @pytest.mark.asyncio
    async def test_get_entity_edges_endpoint_path(self, mock_httpx_response):
        resp = mock_httpx_response(200, {"edges": []})
        client = CGHttpClient(
            config=CGClientConfig(base_url="http://test:9621")
        )
        client._client = AsyncMock()
        client._client.is_closed = False
        client._client.get = AsyncMock(return_value=resp)

        await client.get_entity_edges("X")
        assert (
            client._client.get.call_args[0][0]
            == "/graph/entity/edges-with-context"
        )
