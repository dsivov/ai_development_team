"""Comprehensive unit tests for cg_integration.cg_query.

Tests query_kg, cgr3_query_kg, find_kg_precedents, get_decision_trail,
including edge cases (empty KG, no results, field naming variants).
All external HTTP calls are mocked.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from cg_integration.cg_manager import get_manager
from cg_integration.cg_query import (
    cgr3_query_kg,
    find_kg_precedents,
    get_decision_trail,
    query_kg,
)


# ======================================================================
# query_kg
# ======================================================================


class TestQueryKg:
    """Tests for query_kg()."""

    @pytest.mark.asyncio
    async def test_basic_query(self):
        mock_client = AsyncMock()
        mock_client.query = AsyncMock(
            return_value={"response": "MegaCorp is a large enterprise."}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await query_kg("acme", "What do we know about MegaCorp?")
        assert result == "MegaCorp is a large enterprise."

    @pytest.mark.asyncio
    async def test_returns_str(self):
        mock_client = AsyncMock()
        mock_client.query = AsyncMock(return_value={"response": "answer"})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await query_kg("acme", "test")
        assert isinstance(result, str)

    @pytest.mark.asyncio
    async def test_empty_response(self):
        mock_client = AsyncMock()
        mock_client.query = AsyncMock(return_value={})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await query_kg("acme", "unknown topic")
        assert result == ""

    @pytest.mark.asyncio
    async def test_mode_passed_through(self):
        mock_client = AsyncMock()
        mock_client.query = AsyncMock(return_value={"response": ""})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await query_kg("acme", "test", mode="local")
        mock_client.query.assert_awaited_once()
        call_kwargs = mock_client.query.call_args[1]
        assert call_kwargs["mode"] == "local"

    @pytest.mark.asyncio
    async def test_default_mode_is_hybrid(self):
        mock_client = AsyncMock()
        mock_client.query = AsyncMock(return_value={"response": ""})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await query_kg("acme", "test")
        call_kwargs = mock_client.query.call_args[1]
        assert call_kwargs["mode"] == "hybrid"

    @pytest.mark.asyncio
    async def test_all_options_passed(self):
        mock_client = AsyncMock()
        mock_client.query = AsyncMock(return_value={"response": "ctx"})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        history = [{"role": "user", "content": "prev"}]
        await query_kg(
            "acme",
            "follow-up",
            mode="global",
            only_need_context=True,
            top_k=5,
            conversation_history=history,
        )
        call_kwargs = mock_client.query.call_args[1]
        assert call_kwargs["only_need_context"] is True
        assert call_kwargs["top_k"] == 5
        assert call_kwargs["conversation_history"] == history

    @pytest.mark.asyncio
    async def test_routes_to_correct_company(self):
        mock_client = AsyncMock()
        mock_client.query = AsyncMock(return_value={"response": ""})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await query_kg("globex_corp", "test")
        mgr.get_cg.assert_called_once_with("globex_corp")


# ======================================================================
# cgr3_query_kg
# ======================================================================


class TestCgr3QueryKg:
    """Tests for cgr3_query_kg()."""

    @pytest.mark.asyncio
    async def test_basic_cgr3(self):
        mock_client = AsyncMock()
        mock_client.cgr3_query = AsyncMock(
            return_value={"response": "Multi-hop reasoning answer"}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await cgr3_query_kg("acme", "Why was discount approved?")
        assert result == "Multi-hop reasoning answer"

    @pytest.mark.asyncio
    async def test_returns_str(self):
        mock_client = AsyncMock()
        mock_client.cgr3_query = AsyncMock(return_value={"response": "ans"})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await cgr3_query_kg("acme", "test")
        assert isinstance(result, str)

    @pytest.mark.asyncio
    async def test_default_params(self):
        mock_client = AsyncMock()
        mock_client.cgr3_query = AsyncMock(return_value={"response": ""})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await cgr3_query_kg("acme", "test")
        call_kwargs = mock_client.cgr3_query.call_args[1]
        assert call_kwargs["max_iterations"] == 3
        assert call_kwargs["top_k"] == 60
        assert call_kwargs["mode"] == "hybrid"

    @pytest.mark.asyncio
    async def test_custom_params(self):
        mock_client = AsyncMock()
        mock_client.cgr3_query = AsyncMock(return_value={"response": ""})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await cgr3_query_kg(
            "acme", "complex Q", max_iterations=7, top_k=100, mode="local"
        )
        call_kwargs = mock_client.cgr3_query.call_args[1]
        assert call_kwargs["max_iterations"] == 7
        assert call_kwargs["top_k"] == 100
        assert call_kwargs["mode"] == "local"

    @pytest.mark.asyncio
    async def test_empty_response(self):
        mock_client = AsyncMock()
        mock_client.cgr3_query = AsyncMock(return_value={})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await cgr3_query_kg("acme", "test")
        assert result == ""

    @pytest.mark.asyncio
    async def test_routes_to_correct_company(self):
        mock_client = AsyncMock()
        mock_client.cgr3_query = AsyncMock(return_value={"response": ""})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await cgr3_query_kg("globex", "test")
        mgr.get_cg.assert_called_once_with("globex")


# ======================================================================
# find_kg_precedents
# ======================================================================


class TestFindKgPrecedents:
    """Tests for find_kg_precedents()."""

    @pytest.mark.asyncio
    async def test_returns_results_list(self):
        precedent_results = [
            {"src": "agent_1", "tgt": "opp:1", "confidence": 0.9},
            {"src": "agent_2", "tgt": "opp:2", "confidence": 0.8},
        ]
        mock_client = AsyncMock()
        mock_client.search_decisions = AsyncMock(
            return_value={"results": precedent_results, "total_count": 2}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await find_kg_precedents(
            "acme", "Customer wants 20% discount"
        )
        assert isinstance(result, list)
        assert len(result) == 2
        assert result[0]["confidence"] == 0.9

    @pytest.mark.asyncio
    async def test_default_params(self):
        mock_client = AsyncMock()
        mock_client.search_decisions = AsyncMock(
            return_value={"results": []}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await find_kg_precedents("acme", "test query")
        call_kwargs = mock_client.search_decisions.call_args[1]
        assert call_kwargs["top_k"] == 5
        assert call_kwargs["min_confidence"] == 0.5

    @pytest.mark.asyncio
    async def test_custom_params(self):
        mock_client = AsyncMock()
        mock_client.search_decisions = AsyncMock(
            return_value={"results": []}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await find_kg_precedents(
            "acme", "discount scenario", top_k=10, min_confidence=0.8
        )
        call_kwargs = mock_client.search_decisions.call_args[1]
        assert call_kwargs["top_k"] == 10
        assert call_kwargs["min_confidence"] == 0.8

    @pytest.mark.asyncio
    async def test_empty_results(self):
        mock_client = AsyncMock()
        mock_client.search_decisions = AsyncMock(
            return_value={"results": []}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await find_kg_precedents("acme", "nonexistent scenario")
        assert result == []

    @pytest.mark.asyncio
    async def test_missing_results_key(self):
        mock_client = AsyncMock()
        mock_client.search_decisions = AsyncMock(return_value={})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await find_kg_precedents("acme", "test")
        assert result == []

    @pytest.mark.asyncio
    async def test_routes_to_correct_company(self):
        mock_client = AsyncMock()
        mock_client.search_decisions = AsyncMock(
            return_value={"results": []}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await find_kg_precedents("globex", "query")
        mgr.get_cg.assert_called_once_with("globex")


# ======================================================================
# get_decision_trail
# ======================================================================


class TestGetDecisionTrail:
    """Tests for get_decision_trail()."""

    @pytest.mark.asyncio
    async def test_basic_trail(self):
        edges = [
            {
                "src": "agent_bob",
                "tgt": "opp:123",
                "relation_type": "CLOSED_WON",
                "relation_context": {
                    "decision_trace": "Contract signed",
                    "approved_by": "bob",
                    "valid_from": "2026-01-15",
                    "confidence_score": 1.0,
                },
            }
        ]
        mock_client = AsyncMock()
        mock_client.get_entity_edges = AsyncMock(
            return_value={"edges": edges}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await get_decision_trail("acme", "opp:123")
        assert len(result) == 1
        assert result[0]["source_entity"] == "agent_bob"
        assert result[0]["target_entity"] == "opp:123"
        assert result[0]["relation_type"] == "CLOSED_WON"
        assert result[0]["decision_trace"] == "Contract signed"
        assert result[0]["approved_by"] == "bob"
        assert result[0]["valid_from"] == "2026-01-15"
        assert result[0]["confidence_score"] == 1.0

    @pytest.mark.asyncio
    async def test_filters_edges_without_context(self):
        edges = [
            {
                "src": "A",
                "tgt": "B",
                "relation_type": "HAS_CONTEXT",
                "relation_context": {"decision_trace": "approved"},
            },
            {
                "src": "A",
                "tgt": "C",
                "relation_type": "KNOWS",
                "relation_context": None,
            },
            {
                "src": "A",
                "tgt": "D",
                "relation_type": "WORKS_AT",
                # no relation_context key at all
            },
        ]
        mock_client = AsyncMock()
        mock_client.get_entity_edges = AsyncMock(
            return_value={"edges": edges}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await get_decision_trail("acme", "A")
        assert len(result) == 1
        assert result[0]["target_entity"] == "B"

    @pytest.mark.asyncio
    async def test_empty_edges(self):
        mock_client = AsyncMock()
        mock_client.get_entity_edges = AsyncMock(
            return_value={"edges": []}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await get_decision_trail("acme", "unknown_entity")
        assert result == []

    @pytest.mark.asyncio
    async def test_missing_edges_key(self):
        mock_client = AsyncMock()
        mock_client.get_entity_edges = AsyncMock(return_value={})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await get_decision_trail("acme", "entity")
        assert result == []

    @pytest.mark.asyncio
    async def test_chronological_sort_by_valid_from(self):
        edges = [
            {
                "src": "A",
                "tgt": "B",
                "relation_context": {
                    "decision_trace": "third",
                    "valid_from": "2026-03-01",
                },
            },
            {
                "src": "A",
                "tgt": "C",
                "relation_context": {
                    "decision_trace": "first",
                    "valid_from": "2026-01-01",
                },
            },
            {
                "src": "A",
                "tgt": "D",
                "relation_context": {
                    "decision_trace": "second",
                    "valid_from": "2026-02-01",
                },
            },
        ]
        mock_client = AsyncMock()
        mock_client.get_entity_edges = AsyncMock(
            return_value={"edges": edges}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await get_decision_trail("acme", "A")
        assert [d["decision_trace"] for d in result] == [
            "first",
            "second",
            "third",
        ]

    @pytest.mark.asyncio
    async def test_edges_without_valid_from_sort_first(self):
        edges = [
            {
                "src": "A",
                "tgt": "B",
                "relation_context": {
                    "decision_trace": "dated",
                    "valid_from": "2026-06-01",
                },
            },
            {
                "src": "A",
                "tgt": "C",
                "relation_context": {
                    "decision_trace": "undated",
                    # no valid_from
                },
            },
        ]
        mock_client = AsyncMock()
        mock_client.get_entity_edges = AsyncMock(
            return_value={"edges": edges}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await get_decision_trail("acme", "A")
        # Undated edges sort to beginning (empty string < any date)
        assert result[0]["decision_trace"] == "undated"
        assert result[1]["decision_trace"] == "dated"

    @pytest.mark.asyncio
    async def test_field_naming_variants_src_source(self):
        """Test that both 'src' and 'source' field names are handled."""
        edges = [
            {
                "source": "EntityA",
                "target": "EntityB",
                "keywords": "DECIDED",
                "relation_context": {"decision_trace": "variant test"},
            }
        ]
        mock_client = AsyncMock()
        mock_client.get_entity_edges = AsyncMock(
            return_value={"edges": edges}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await get_decision_trail("acme", "EntityA")
        assert result[0]["source_entity"] == "EntityA"
        assert result[0]["target_entity"] == "EntityB"
        assert result[0]["relation_type"] == "DECIDED"

    @pytest.mark.asyncio
    async def test_normalized_output_fields(self):
        """Verify all expected fields are present in output."""
        edges = [
            {
                "src": "X",
                "tgt": "Y",
                "relation_type": "REL",
                "relation_context": {
                    "decision_trace": "trace",
                    "approved_by": "alice",
                    "approved_via": "meeting",
                    "temporal_info": "Q1",
                    "valid_from": "2026-01-01",
                    "valid_until": "2026-12-31",
                    "confidence_score": 0.95,
                    "supporting_sentences": ["s1"],
                    "quantitative_data": "$100",
                    "policy_ref": "POL-1",
                    "provenance": "test",
                },
            }
        ]
        mock_client = AsyncMock()
        mock_client.get_entity_edges = AsyncMock(
            return_value={"edges": edges}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await get_decision_trail("acme", "X")
        expected_keys = {
            "source_entity",
            "target_entity",
            "relation_type",
            "decision_trace",
            "approved_by",
            "approved_via",
            "temporal_info",
            "valid_from",
            "valid_until",
            "confidence_score",
            "supporting_sentences",
            "quantitative_data",
            "policy_ref",
            "provenance",
        }
        assert set(result[0].keys()) == expected_keys

    @pytest.mark.asyncio
    async def test_missing_context_fields_default(self):
        """Fields missing from relation_context get None/default values."""
        edges = [
            {
                "src": "X",
                "tgt": "Y",
                "relation_context": {
                    # minimal context — only decision_trace
                    "decision_trace": "minimal",
                },
            }
        ]
        mock_client = AsyncMock()
        mock_client.get_entity_edges = AsyncMock(
            return_value={"edges": edges}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await get_decision_trail("acme", "X")
        d = result[0]
        assert d["decision_trace"] == "minimal"
        assert d["approved_by"] is None
        assert d["approved_via"] is None
        assert d["temporal_info"] is None
        assert d["valid_from"] is None
        assert d["valid_until"] is None
        assert d["confidence_score"] == 0.0  # default
        assert d["supporting_sentences"] == []  # default
        assert d["quantitative_data"] is None
        assert d["policy_ref"] is None
        assert d["provenance"] is None

    @pytest.mark.asyncio
    async def test_routes_to_correct_company(self):
        mock_client = AsyncMock()
        mock_client.get_entity_edges = AsyncMock(
            return_value={"edges": []}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await get_decision_trail("globex", "entity")
        mgr.get_cg.assert_called_once_with("globex")


# ======================================================================
# Module exports
# ======================================================================


class TestModuleExports:
    """Verify expected symbols are importable from cg_integration."""

    def test_query_kg_importable(self):
        from cg_integration import query_kg as qk
        assert callable(qk)

    def test_cgr3_query_kg_importable(self):
        from cg_integration import cgr3_query_kg as cq
        assert callable(cq)

    def test_find_kg_precedents_importable(self):
        from cg_integration import find_kg_precedents as fp
        assert callable(fp)

    def test_get_decision_trail_importable(self):
        from cg_integration import get_decision_trail as gdt
        assert callable(gdt)
