"""Comprehensive unit tests for cg_integration.cg_ingest.

Tests RelationContext dataclass, ingest_conversation, ingest_document,
track_decision, and the internal _format_conversation helper.
All external HTTP calls are mocked.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from cg_integration.cg_ingest import (
    RelationContext,
    _format_conversation,
    ingest_conversation,
    ingest_document,
    track_decision,
)
from cg_integration.cg_manager import get_manager


# ======================================================================
# RelationContext dataclass
# ======================================================================


class TestRelationContext:
    """Tests for the RelationContext dataclass."""

    def test_defaults(self):
        rc = RelationContext()
        assert rc.supporting_sentences == []
        assert rc.provenance is None
        assert rc.confidence_score == 1.0
        assert rc.temporal_info is None
        assert rc.valid_from is None
        assert rc.valid_until is None
        assert rc.decision_trace is None
        assert rc.approved_by is None
        assert rc.approved_via is None
        assert rc.policy_ref is None
        assert rc.quantitative_data is None

    def test_custom_values(self):
        rc = RelationContext(
            supporting_sentences=["Sentence 1", "Sentence 2"],
            provenance="luna:opportunity_update",
            confidence_score=0.85,
            temporal_info="Q1 2026",
            valid_from="2026-01-01",
            valid_until="2026-12-31",
            decision_trace="Approved after meeting",
            approved_by="alice@company.com",
            approved_via="email",
            policy_ref="POL-001",
            quantitative_data="$50,000 budget increase",
        )
        assert len(rc.supporting_sentences) == 2
        assert rc.confidence_score == 0.85
        assert rc.policy_ref == "POL-001"

    def test_to_dict_omits_none(self):
        rc = RelationContext(
            decision_trace="Closed won",
            confidence_score=0.9,
        )
        d = rc.to_dict()
        assert "decision_trace" in d
        assert "confidence_score" in d
        assert "supporting_sentences" in d  # empty list is not None
        assert "provenance" not in d  # None omitted
        assert "temporal_info" not in d  # None omitted
        assert "approved_by" not in d  # None omitted

    def test_to_dict_all_fields_set(self):
        rc = RelationContext(
            supporting_sentences=["s1"],
            provenance="test",
            confidence_score=1.0,
            temporal_info="now",
            valid_from="2026-01-01",
            valid_until="2026-12-31",
            decision_trace="trace",
            approved_by="bob",
            approved_via="slack",
            policy_ref="P-1",
            quantitative_data="$100",
        )
        d = rc.to_dict()
        assert len(d) == 11  # all 11 fields present

    def test_to_dict_empty_list_not_omitted(self):
        rc = RelationContext()
        d = rc.to_dict()
        assert "supporting_sentences" in d
        assert d["supporting_sentences"] == []

    def test_to_dict_returns_new_dict(self):
        rc = RelationContext(provenance="test")
        d1 = rc.to_dict()
        d2 = rc.to_dict()
        assert d1 == d2
        assert d1 is not d2  # new dict each time

    def test_supporting_sentences_independent(self):
        """Each instance gets its own list (no shared mutable default)."""
        rc1 = RelationContext()
        rc2 = RelationContext()
        rc1.supporting_sentences.append("only in rc1")
        assert rc2.supporting_sentences == []


# ======================================================================
# _format_conversation
# ======================================================================


class TestFormatConversation:
    """Tests for the internal _format_conversation helper."""

    def test_basic_formatting(self):
        messages = [
            {"role": "customer", "content": "Hi", "timestamp": "2026-01-15T10:00:00Z"},
            {"role": "agent", "content": "Hello!", "timestamp": "2026-01-15T10:01:00Z"},
        ]
        result = _format_conversation(messages)
        assert result.startswith("Conversation: Customer ↔ Agent")
        assert "[2026-01-15T10:00:00Z] Customer: Hi" in result
        assert "[2026-01-15T10:01:00Z] Agent: Hello!" in result

    def test_custom_names(self):
        messages = [{"role": "customer", "content": "Test"}]
        result = _format_conversation(
            messages, customer_name="John Doe", agent_name="Support Bot"
        )
        assert "Conversation: John Doe ↔ Support Bot" in result
        assert "John Doe: Test" in result

    def test_no_timestamp(self):
        messages = [{"role": "agent", "content": "No time"}]
        result = _format_conversation(messages)
        lines = result.strip().split("\n")
        assert lines[-1] == "Agent: No time"
        assert "[" not in lines[-1]

    def test_system_role(self):
        messages = [{"role": "system", "content": "System message"}]
        result = _format_conversation(messages)
        assert "System: System message" in result

    def test_unknown_role(self):
        messages = [{"role": "supervisor", "content": "Override"}]
        result = _format_conversation(messages)
        assert "Supervisor: Override" in result

    def test_empty_messages(self):
        result = _format_conversation([])
        assert "Conversation:" in result
        lines = result.strip().split("\n")
        # Header + blank line only
        assert len(lines) == 2

    def test_missing_fields_graceful(self):
        messages = [{"role": "customer"}, {}]
        result = _format_conversation(messages)
        # Should not raise — uses empty defaults
        assert "Customer: " in result
        assert "Unknown: " in result


# ======================================================================
# ingest_conversation
# ======================================================================


class TestIngestConversation:
    """Tests for ingest_conversation()."""

    @pytest.mark.asyncio
    async def test_basic_ingestion(self):
        messages = [
            {"role": "customer", "content": "Hi", "timestamp": "2026-01-15T10:00:00Z"},
            {"role": "agent", "content": "Hello!", "timestamp": "2026-01-15T10:01:00Z"},
        ]

        mock_client = AsyncMock()
        mock_client.insert_text = AsyncMock(
            return_value={"status": "ok", "track_id": "t-001"}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await ingest_conversation(
            company="acme", opp_id="OPP-123", messages=messages
        )

        assert result["track_id"] == "t-001"
        mock_client.insert_text.assert_awaited_once()
        call_kwargs = mock_client.insert_text.call_args
        assert call_kwargs[1]["file_source"] == "luna:conversation:OPP-123"

    @pytest.mark.asyncio
    async def test_formatted_document_content(self):
        messages = [
            {"role": "customer", "content": "Need help", "timestamp": "T1"},
        ]

        mock_client = AsyncMock()
        mock_client.insert_text = AsyncMock(return_value={"status": "ok"})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await ingest_conversation(
            company="acme",
            opp_id="OPP-456",
            messages=messages,
            customer_name="Jane",
            agent_name="Bot",
        )

        doc_text = mock_client.insert_text.call_args[0][0]
        assert "Conversation: Jane ↔ Bot" in doc_text
        assert "Jane: Need help" in doc_text

    @pytest.mark.asyncio
    async def test_routes_to_correct_company(self):
        mock_client = AsyncMock()
        mock_client.insert_text = AsyncMock(return_value={"status": "ok"})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await ingest_conversation(
            company="globex_corp", opp_id="OPP-1", messages=[]
        )
        mgr.get_cg.assert_called_once_with("globex_corp")


# ======================================================================
# ingest_document
# ======================================================================


class TestIngestDocument:
    """Tests for ingest_document()."""

    @pytest.mark.asyncio
    async def test_plain_text(self):
        mock_client = AsyncMock()
        mock_client.insert_text = AsyncMock(
            return_value={"status": "ok", "track_id": "t-doc"}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        result = await ingest_document(company="acme", text="Plain content")
        assert result["track_id"] == "t-doc"
        call_args = mock_client.insert_text.call_args
        assert call_args[0][0] == "Plain content"
        assert call_args[1]["file_source"] is None

    @pytest.mark.asyncio
    async def test_with_metadata_prepends_header(self):
        mock_client = AsyncMock()
        mock_client.insert_text = AsyncMock(return_value={"status": "ok"})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        metadata = {"source": "policy_doc", "date": "2026-02-28"}
        await ingest_document(
            company="acme", text="Body text", metadata=metadata
        )

        doc_text = mock_client.insert_text.call_args[0][0]
        assert "source: policy_doc" in doc_text
        assert "date: 2026-02-28" in doc_text
        assert doc_text.endswith("Body text")

    @pytest.mark.asyncio
    async def test_metadata_source_becomes_file_source(self):
        mock_client = AsyncMock()
        mock_client.insert_text = AsyncMock(return_value={"status": "ok"})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        metadata = {"source": "pricing_guide"}
        await ingest_document(
            company="acme", text="content", metadata=metadata
        )
        call_kwargs = mock_client.insert_text.call_args[1]
        assert call_kwargs["file_source"] == "pricing_guide"

    @pytest.mark.asyncio
    async def test_no_metadata_no_source(self):
        mock_client = AsyncMock()
        mock_client.insert_text = AsyncMock(return_value={"status": "ok"})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await ingest_document(company="acme", text="content")
        call_kwargs = mock_client.insert_text.call_args[1]
        assert call_kwargs["file_source"] is None

    @pytest.mark.asyncio
    async def test_metadata_without_source_key(self):
        mock_client = AsyncMock()
        mock_client.insert_text = AsyncMock(return_value={"status": "ok"})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        metadata = {"author": "alice", "version": "1.0"}
        await ingest_document(
            company="acme", text="content", metadata=metadata
        )
        call_kwargs = mock_client.insert_text.call_args[1]
        assert call_kwargs["file_source"] is None

    @pytest.mark.asyncio
    async def test_routes_to_correct_company(self):
        mock_client = AsyncMock()
        mock_client.insert_text = AsyncMock(return_value={"status": "ok"})

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        await ingest_document(company="globex", text="doc")
        mgr.get_cg.assert_called_once_with("globex")


# ======================================================================
# track_decision
# ======================================================================


class TestTrackDecision:
    """Tests for track_decision()."""

    @pytest.mark.asyncio
    async def test_basic_decision(self):
        mock_client = AsyncMock()
        mock_client.emit_decision = AsyncMock(
            return_value={"status": "ok", "edge": "agent -> opp"}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        ctx = RelationContext(
            decision_trace="Contract signed",
            approved_by="bob@co.com",
            confidence_score=1.0,
        )
        result = await track_decision(
            company="acme",
            src_entity="agent_bob",
            tgt_entity="opportunity:OPP-123",
            relation_type="CLOSED_WON",
            context=ctx,
        )

        assert result["status"] == "ok"
        mock_client.emit_decision.assert_awaited_once()
        call_kwargs = mock_client.emit_decision.call_args[1]
        assert call_kwargs["src"] == "agent_bob"
        assert call_kwargs["tgt"] == "opportunity:OPP-123"
        assert call_kwargs["relation_type"] == "CLOSED_WON"

    @pytest.mark.asyncio
    async def test_context_serialized_via_to_dict(self):
        mock_client = AsyncMock()
        mock_client.emit_decision = AsyncMock(
            return_value={"status": "ok"}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        ctx = RelationContext(
            decision_trace="Approved",
            provenance="luna:status_change",
            confidence_score=0.95,
        )
        await track_decision(
            company="acme",
            src_entity="system",
            tgt_entity="opp:1",
            relation_type="STATUS_CHANGE",
            context=ctx,
        )

        call_kwargs = mock_client.emit_decision.call_args[1]
        rc_dict = call_kwargs["relation_context"]
        # to_dict() omits None values
        assert rc_dict["decision_trace"] == "Approved"
        assert rc_dict["provenance"] == "luna:status_change"
        assert rc_dict["confidence_score"] == 0.95
        assert "temporal_info" not in rc_dict  # None omitted
        assert "approved_by" not in rc_dict  # None omitted

    @pytest.mark.asyncio
    async def test_routes_to_correct_company(self):
        mock_client = AsyncMock()
        mock_client.emit_decision = AsyncMock(
            return_value={"status": "ok"}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        ctx = RelationContext()
        await track_decision(
            company="globex",
            src_entity="a",
            tgt_entity="b",
            relation_type="REL",
            context=ctx,
        )
        mgr.get_cg.assert_called_once_with("globex")

    @pytest.mark.asyncio
    async def test_full_context_all_fields(self):
        mock_client = AsyncMock()
        mock_client.emit_decision = AsyncMock(
            return_value={"status": "ok"}
        )

        mgr = get_manager(base_url="http://test:9621")
        mgr.get_cg = MagicMock(return_value=mock_client)

        ctx = RelationContext(
            supporting_sentences=["Approved in meeting"],
            provenance="luna:meeting_notes",
            confidence_score=0.99,
            temporal_info="Q1 2026",
            valid_from="2026-01-01",
            valid_until="2026-06-30",
            decision_trace="Board approved budget increase",
            approved_by="cfo@company.com",
            approved_via="board_vote",
            policy_ref="FIN-2026-001",
            quantitative_data="$200,000 increase",
        )
        await track_decision(
            company="acme",
            src_entity="board",
            tgt_entity="budget:2026",
            relation_type="APPROVED_BUDGET",
            context=ctx,
        )

        call_kwargs = mock_client.emit_decision.call_args[1]
        rc_dict = call_kwargs["relation_context"]
        assert len(rc_dict) == 11  # all fields present
        assert rc_dict["quantitative_data"] == "$200,000 increase"
