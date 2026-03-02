"""Tests for hooks/slack_queue.py — Slack-based queue system.

All tests mock the slack_sdk so no live Slack workspace is needed.
"""

import json
import os
import sys
from pathlib import Path
from unittest import mock

import pytest

# Ensure hooks/ is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import slack_queue  # noqa: E402


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    """Set a fake bot token and clear the channel ID cache between tests."""
    monkeypatch.setenv("SLACK_BOT_TOKEN", "xoxb-test-token")
    slack_queue._channel_id_cache.clear()


@pytest.fixture
def mock_client():
    """Return a mock WebClient."""
    with mock.patch("slack_queue._get_client") as get_client:
        client = mock.MagicMock()
        get_client.return_value = client
        yield client


# ---------------------------------------------------------------------------
# Channel resolution
# ---------------------------------------------------------------------------


class TestChannelResolution:
    def test_get_ai_team_channel_default(self, monkeypatch):
        monkeypatch.delenv("SLACK_AI_TEAM_CHANNEL", raising=False)
        assert slack_queue._get_ai_team_channel() == "ai-team"

    def test_get_ai_team_channel_override(self, monkeypatch):
        monkeypatch.setenv("SLACK_AI_TEAM_CHANNEL", "custom-team")
        assert slack_queue._get_ai_team_channel() == "custom-team"

    def test_get_role_channel_default(self, monkeypatch):
        monkeypatch.delenv("SLACK_ROLE_DEVELOPER", raising=False)
        assert slack_queue._get_role_channel("developer") == "role-developer"

    def test_get_role_channel_production_engineer(self, monkeypatch):
        monkeypatch.delenv("SLACK_ROLE_PRODUCTION_ENGINEER", raising=False)
        assert slack_queue._get_role_channel("production_engineer") == "role-production-engineer"

    def test_get_role_channel_override(self, monkeypatch):
        monkeypatch.setenv("SLACK_ROLE_DEVOP", "custom-devop")
        assert slack_queue._get_role_channel("devop") == "custom-devop"


class TestResolveChannelId:
    def test_caches_ids(self, mock_client):
        mock_client.conversations_list.return_value = {
            "channels": [
                {"name": "role-developer", "id": "C001"},
                {"name": "ai-team", "id": "C002"},
            ],
            "response_metadata": {"next_cursor": ""},
        }
        result = slack_queue._resolve_channel_id(mock_client, "role-developer")
        assert result == "C001"
        # Second call should use cache
        result2 = slack_queue._resolve_channel_id(mock_client, "role-developer")
        assert result2 == "C001"
        assert mock_client.conversations_list.call_count == 1

    def test_returns_none_on_api_error(self, mock_client):
        mock_client.conversations_list.side_effect = Exception("api error")
        result = slack_queue._resolve_channel_id(mock_client, "role-developer")
        assert result is None

    def test_paginates(self, mock_client):
        mock_client.conversations_list.side_effect = [
            {
                "channels": [{"name": "ai-team", "id": "C001"}],
                "response_metadata": {"next_cursor": "cursor123"},
            },
            {
                "channels": [{"name": "role-developer", "id": "C002"}],
                "response_metadata": {"next_cursor": ""},
            },
        ]
        result = slack_queue._resolve_channel_id(mock_client, "role-developer")
        assert result == "C002"
        assert mock_client.conversations_list.call_count == 2


# ---------------------------------------------------------------------------
# Block Kit helpers
# ---------------------------------------------------------------------------


class TestBuildBlocks:
    def test_returns_three_blocks(self):
        blocks = slack_queue._build_blocks(
            "Subject", "Body text", "global",
            item_type="info", priority="medium", task_id="TASK-001", from_role="manager",
        )
        assert len(blocks) == 3
        assert blocks[0]["type"] == "header"
        assert blocks[1]["type"] == "section"
        assert blocks[2]["type"] == "context"

    def test_context_contains_metadata(self):
        blocks = slack_queue._build_blocks(
            "Subject", "Body", "myproject",
            item_type="task_assignment", priority="high", task_id="TASK-042", from_role="architect",
        )
        ctx_text = blocks[2]["elements"][0]["text"]
        assert "[project: myproject]" in ctx_text
        assert "[type: task_assignment]" in ctx_text
        assert "[priority: high]" in ctx_text
        assert "[task: TASK-042]" in ctx_text
        assert "[from: architect]" in ctx_text

    def test_truncates_header(self):
        long_header = "x" * 200
        blocks = slack_queue._build_blocks(long_header, "body", "p")
        assert len(blocks[0]["text"]["text"]) == 150


class TestParseMessageBlocks:
    def test_round_trip(self):
        blocks = slack_queue._build_blocks(
            "Test Subject", "Test body", "global",
            item_type="info", priority="medium", task_id="TASK-001", from_role="owner",
        )
        msg = {"ts": "1709337600.123456", "blocks": blocks}
        parsed = slack_queue._parse_message_blocks(msg)
        assert parsed["subject"] == "Test Subject"
        assert "Test body" in parsed["message"]
        assert parsed["project"] == "global"
        assert parsed["type"] == "info"
        assert parsed["priority"] == "medium"
        assert parsed["task_id"] == "TASK-001"
        assert parsed["from_role"] == "owner"
        assert parsed["ts"] == "1709337600.123456"

    def test_empty_message(self):
        parsed = slack_queue._parse_message_blocks({"ts": "", "blocks": []})
        assert parsed["subject"] == ""
        assert parsed["message"] == ""
        assert parsed["ts"] == ""


class TestGetMessageStatus:
    def test_unread(self):
        assert slack_queue._get_message_status({}) == "unread"
        assert slack_queue._get_message_status({"reactions": []}) == "unread"

    def test_acknowledged(self):
        msg = {"reactions": [{"name": "eyes", "count": 1}]}
        assert slack_queue._get_message_status(msg) == "acknowledged"

    def test_completed(self):
        msg = {"reactions": [{"name": "white_check_mark", "count": 1}]}
        assert slack_queue._get_message_status(msg) == "completed"

    def test_completed_takes_precedence(self):
        msg = {"reactions": [
            {"name": "eyes", "count": 1},
            {"name": "white_check_mark", "count": 1},
        ]}
        assert slack_queue._get_message_status(msg) == "completed"


# ---------------------------------------------------------------------------
# Write operations
# ---------------------------------------------------------------------------


class TestPostQueueItem:
    def test_posts_to_role_channel(self, mock_client):
        mock_client.chat_postMessage.return_value = {"ts": "1709337600.001"}
        result = slack_queue.post_queue_item(
            "developer", "manager", "New task", "Please implement X",
            item_type="task_assignment", priority="high", project="global", task_id="TASK-001",
        )
        assert result == "1709337600.001"
        call_args = mock_client.chat_postMessage.call_args
        assert call_args.kwargs["channel"] == "role-developer"
        assert len(call_args.kwargs["blocks"]) == 3

    def test_returns_none_on_failure(self, mock_client):
        mock_client.chat_postMessage.side_effect = Exception("api error")
        result = slack_queue.post_queue_item("dev", "mgr", "S", "M")
        assert result is None

    def test_returns_none_without_client(self):
        with mock.patch("slack_queue._get_client", return_value=None):
            result = slack_queue.post_queue_item("dev", "mgr", "S", "M")
            assert result is None

    def test_high_priority_prefix(self, mock_client):
        mock_client.chat_postMessage.return_value = {"ts": "123"}
        slack_queue.post_queue_item(
            "developer", "manager", "Urgent", "Do it now", priority="critical",
        )
        call_args = mock_client.chat_postMessage.call_args
        # header block should contain [CRITICAL] prefix
        header_text = call_args.kwargs["blocks"][0]["text"]["text"]
        assert "[CRITICAL]" in header_text


class TestPostBroadcast:
    def test_posts_to_ai_team(self, mock_client):
        mock_client.chat_postMessage.return_value = {"ts": "1709337600.002"}
        result = slack_queue.post_broadcast("task_event", "Task done", "TASK-001 completed")
        assert result == "1709337600.002"
        call_args = mock_client.chat_postMessage.call_args
        assert call_args.kwargs["channel"] == "ai-team"

    def test_returns_none_on_failure(self, mock_client):
        mock_client.chat_postMessage.side_effect = Exception("error")
        result = slack_queue.post_broadcast("evt", "S", "B")
        assert result is None


# ---------------------------------------------------------------------------
# Read operations
# ---------------------------------------------------------------------------


def _make_message(ts, reactions=None, blocks=None):
    """Helper to create a mock Slack message."""
    if blocks is None:
        blocks = slack_queue._build_blocks("Subject", "Body", "global", from_role="manager")
    msg = {"ts": ts, "blocks": blocks}
    if reactions:
        msg["reactions"] = reactions
    return msg


class TestGetUnreadItems:
    def test_returns_only_unread(self, mock_client):
        mock_client.conversations_list.return_value = {
            "channels": [{"name": "role-developer", "id": "C001"}],
            "response_metadata": {"next_cursor": ""},
        }
        mock_client.conversations_history.return_value = {
            "messages": [
                _make_message("1.001"),  # unread
                _make_message("1.002", reactions=[{"name": "eyes", "count": 1}]),  # ack
                _make_message("1.003"),  # unread
            ]
        }
        items = slack_queue.get_unread_items("developer")
        assert len(items) == 2
        assert items[0]["ts"] == "1.001"
        assert items[1]["ts"] == "1.003"

    def test_returns_empty_without_client(self):
        with mock.patch("slack_queue._get_client", return_value=None):
            assert slack_queue.get_unread_items("developer") == []


class TestGetAllItems:
    def test_includes_status(self, mock_client):
        mock_client.conversations_list.return_value = {
            "channels": [{"name": "role-manager", "id": "C001"}],
            "response_metadata": {"next_cursor": ""},
        }
        mock_client.conversations_history.return_value = {
            "messages": [
                _make_message("1.001"),
                _make_message("1.002", reactions=[{"name": "eyes", "count": 1}]),
                _make_message("1.003", reactions=[{"name": "white_check_mark", "count": 1}]),
            ]
        }
        items = slack_queue.get_all_items("manager")
        assert len(items) == 3
        assert items[0]["status"] == "unread"
        assert items[1]["status"] == "acknowledged"
        assert items[2]["status"] == "completed"


class TestCountUnread:
    def test_counts_unread(self, mock_client):
        mock_client.conversations_list.return_value = {
            "channels": [{"name": "role-architect", "id": "C001"}],
            "response_metadata": {"next_cursor": ""},
        }
        mock_client.conversations_history.return_value = {
            "messages": [
                _make_message("1.001"),
                _make_message("1.002", reactions=[{"name": "eyes", "count": 1}]),
                _make_message("1.003"),
            ]
        }
        assert slack_queue.count_unread("architect") == 2


# ---------------------------------------------------------------------------
# State operations
# ---------------------------------------------------------------------------


class TestAcknowledgeItem:
    def test_adds_eyes_reaction(self, mock_client):
        mock_client.conversations_list.return_value = {
            "channels": [{"name": "role-developer", "id": "C001"}],
            "response_metadata": {"next_cursor": ""},
        }
        mock_client.reactions_add.return_value = {"ok": True}
        result = slack_queue.acknowledge_item("developer", "1.001")
        assert result is True
        mock_client.reactions_add.assert_called_once_with(
            channel="C001", timestamp="1.001", name="eyes"
        )

    def test_already_reacted_is_ok(self, mock_client):
        mock_client.conversations_list.return_value = {
            "channels": [{"name": "role-developer", "id": "C001"}],
            "response_metadata": {"next_cursor": ""},
        }
        mock_client.reactions_add.side_effect = Exception("already_reacted")
        result = slack_queue.acknowledge_item("developer", "1.001")
        assert result is True

    def test_returns_false_without_client(self):
        with mock.patch("slack_queue._get_client", return_value=None):
            assert slack_queue.acknowledge_item("developer", "1.001") is False


class TestCompleteItem:
    def test_adds_check_reaction(self, mock_client):
        mock_client.conversations_list.return_value = {
            "channels": [{"name": "role-integrator", "id": "C002"}],
            "response_metadata": {"next_cursor": ""},
        }
        mock_client.reactions_add.return_value = {"ok": True}
        result = slack_queue.complete_item("integrator", "1.002")
        assert result is True
        mock_client.reactions_add.assert_called_once_with(
            channel="C002", timestamp="1.002", name="white_check_mark"
        )

    def test_returns_false_on_api_error(self, mock_client):
        mock_client.conversations_list.return_value = {
            "channels": [{"name": "role-integrator", "id": "C002"}],
            "response_metadata": {"next_cursor": ""},
        }
        mock_client.reactions_add.side_effect = Exception("channel_not_found")
        result = slack_queue.complete_item("integrator", "1.002")
        assert result is False


# ---------------------------------------------------------------------------
# Graceful degradation
# ---------------------------------------------------------------------------


class TestGracefulDegradation:
    def test_no_token(self, monkeypatch):
        monkeypatch.delenv("SLACK_BOT_TOKEN", raising=False)
        # All operations should silently return None/False/[]/0
        assert slack_queue.post_queue_item("dev", "mgr", "s", "m") is None
        assert slack_queue.post_broadcast("evt", "s", "b") is None
        assert slack_queue.get_unread_items("dev") == []
        assert slack_queue.get_all_items("dev") == []
        assert slack_queue.count_unread("dev") == 0
        assert slack_queue.acknowledge_item("dev", "1.0") is False
        assert slack_queue.complete_item("dev", "1.0") is False


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


class TestCLI:
    def test_post_command(self, mock_client, capsys):
        mock_client.chat_postMessage.return_value = {"ts": "1.001"}
        sys.argv = [
            "slack_queue.py", "post", "developer", "manager", "Hello", "Test message",
            "--type=info", "--priority=medium", "--project=global",
        ]
        with pytest.raises(SystemExit) as exc:
            slack_queue.main()
        assert exc.value.code == 0
        output = json.loads(capsys.readouterr().out.strip())
        assert output["ok"] is True
        assert output["ts"] == "1.001"

    def test_broadcast_command(self, mock_client, capsys):
        mock_client.chat_postMessage.return_value = {"ts": "1.002"}
        sys.argv = ["slack_queue.py", "broadcast", "task_event", "Task done", "Details"]
        with pytest.raises(SystemExit) as exc:
            slack_queue.main()
        assert exc.value.code == 0
        output = json.loads(capsys.readouterr().out.strip())
        assert output["ok"] is True

    def test_count_command(self, mock_client, capsys):
        mock_client.conversations_list.return_value = {
            "channels": [{"name": "role-owner", "id": "C001"}],
            "response_metadata": {"next_cursor": ""},
        }
        mock_client.conversations_history.return_value = {
            "messages": [_make_message("1.001"), _make_message("1.002")]
        }
        sys.argv = ["slack_queue.py", "count", "owner"]
        with pytest.raises(SystemExit) as exc:
            slack_queue.main()
        assert exc.value.code == 0
        assert capsys.readouterr().out.strip() == "2"

    def test_unknown_command_exits_0(self, capsys):
        sys.argv = ["slack_queue.py", "unknown"]
        with pytest.raises(SystemExit) as exc:
            slack_queue.main()
        assert exc.value.code == 0
