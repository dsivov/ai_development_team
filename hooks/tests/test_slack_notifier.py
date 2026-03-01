#!/usr/bin/env python3
"""Unit tests for hooks/slack_notifier.py.

All tests use mocked slack_sdk — no live Slack API calls are made.
Run with: python -m pytest hooks/tests/test_slack_notifier.py -v
"""

import json
import os
import sys
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

# Ensure hooks/ is on the path so we can import slack_notifier
sys.path.insert(0, str(Path(__file__).parent.parent))

# Provide a minimal slack_sdk mock for environments where it is not installed.
# Tests that check the ImportError path temporarily remove it via patch.dict.
if "slack_sdk" not in sys.modules:
    _sdk_mock = MagicMock()
    sys.modules["slack_sdk"] = _sdk_mock

import slack_notifier  # noqa: E402 — must come after sys.path / sys.modules setup
from slack_notifier import (  # noqa: E402
    _get_project,
    _get_role_channel,
    _post_message,
    main,
    notify_broadcast,
    notify_role_message,
    notify_task_event,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _webclient_mock():
    """Return a WebClient mock whose chat_postMessage returns {"ok": True}."""
    mc = MagicMock()
    mc.chat_postMessage.return_value = {"ok": True}
    return mc


# ---------------------------------------------------------------------------
# _get_project()
# ---------------------------------------------------------------------------

class TestGetProject(unittest.TestCase):

    def test_valid_session_state_returns_project(self):
        data = json.dumps({"role": "developer", "project": "context-graph", "initialized": True})
        with patch("builtins.open", mock_open(read_data=data)):
            self.assertEqual(_get_project(), "context-graph")

    def test_file_missing_returns_unknown(self):
        with patch("builtins.open", side_effect=FileNotFoundError):
            self.assertEqual(_get_project(), "unknown")

    def test_malformed_json_returns_unknown(self):
        with patch("builtins.open", mock_open(read_data="{ not: valid json !!!")):
            self.assertEqual(_get_project(), "unknown")


# ---------------------------------------------------------------------------
# _get_role_channel()
# ---------------------------------------------------------------------------

class TestGetRoleChannel(unittest.TestCase):

    def test_default_naming_developer(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(_get_role_channel("developer"), "role-developer")

    def test_env_var_override(self):
        with patch.dict(os.environ, {"SLACK_ROLE_DEVELOPER": "custom-channel"}):
            self.assertEqual(_get_role_channel("developer"), "custom-channel")

    def test_hyphen_handling_production_engineer(self):
        # Hyphens in role name → env key uses underscores
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(
                _get_role_channel("production-engineer"), "role-production-engineer"
            )

    def test_env_var_override_production_engineer(self):
        with patch.dict(os.environ, {"SLACK_ROLE_PRODUCTION_ENGINEER": "prod-eng"}):
            self.assertEqual(_get_role_channel("production-engineer"), "prod-eng")


# ---------------------------------------------------------------------------
# notify_role_message()
# ---------------------------------------------------------------------------

class TestNotifyRoleMessage(unittest.TestCase):

    def test_success_path_posts_to_role_channel(self):
        mc = _webclient_mock()
        with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "xoxb-test"}):
            with patch("slack_sdk.WebClient", return_value=mc):
                result = notify_role_message("manager", "developer", "Hello", "Body text")
        self.assertTrue(result)
        mc.chat_postMessage.assert_called_once()
        kwargs = mc.chat_postMessage.call_args[1]
        self.assertEqual(kwargs["channel"], "role-developer")

    def test_token_missing_silent_false(self):
        env = {k: v for k, v in os.environ.items() if k != "SLACK_BOT_TOKEN"}
        with patch.dict(os.environ, env, clear=True):
            result = notify_role_message("manager", "developer", "subj", "msg")
        self.assertFalse(result)

    def test_slack_sdk_import_error_silent_false(self):
        with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "xoxb-test"}):
            with patch.dict(sys.modules, {"slack_sdk": None}):
                result = notify_role_message("manager", "developer", "subj", "msg")
        self.assertFalse(result)

    def test_api_exception_returns_false_with_stderr_warning(self):
        mc = MagicMock()
        mc.chat_postMessage.side_effect = Exception("API boom")
        stderr = StringIO()
        with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "xoxb-test"}):
            with patch("slack_sdk.WebClient", return_value=mc):
                with patch("sys.stderr", stderr):
                    result = notify_role_message("manager", "developer", "subj", "msg")
        self.assertFalse(result)
        self.assertIn("WARNING", stderr.getvalue())


# ---------------------------------------------------------------------------
# notify_task_event()
# ---------------------------------------------------------------------------

class TestNotifyTaskEvent(unittest.TestCase):

    def test_success_with_details(self):
        mc = _webclient_mock()
        with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "xoxb-test"}):
            with patch("slack_sdk.WebClient", return_value=mc):
                result = notify_task_event(
                    "TASK-003", "approved", "manager", "global", "Great work"
                )
        self.assertTrue(result)
        mc.chat_postMessage.assert_called_once()
        kwargs = mc.chat_postMessage.call_args[1]
        # Details appear in the body block when Block Kit is used
        body_block = next(
            (b for b in kwargs.get("blocks", []) if b.get("type") == "section"), None
        )
        self.assertIsNotNone(body_block)
        self.assertIn("Great work", body_block["text"]["text"])

    def test_success_without_details(self):
        mc = _webclient_mock()
        with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "xoxb-test"}):
            with patch("slack_sdk.WebClient", return_value=mc):
                result = notify_task_event("TASK-004", "in_progress", "developer", "global")
        self.assertTrue(result)
        mc.chat_postMessage.assert_called_once()
        kwargs = mc.chat_postMessage.call_args[1]
        body_block = next(
            (b for b in kwargs.get("blocks", []) if b.get("type") == "section"), None
        )
        self.assertIsNotNone(body_block)
        # No trailing double-newline from empty details
        self.assertNotIn("\n\n", body_block["text"]["text"])

    def test_token_missing_returns_false(self):
        env = {k: v for k, v in os.environ.items() if k != "SLACK_BOT_TOKEN"}
        with patch.dict(os.environ, env, clear=True):
            result = notify_task_event("TASK-001", "approved", "manager", "global")
        self.assertFalse(result)


# ---------------------------------------------------------------------------
# notify_broadcast()
# ---------------------------------------------------------------------------

class TestNotifyBroadcast(unittest.TestCase):

    def test_success_path(self):
        mc = _webclient_mock()
        with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "xoxb-test"}):
            with patch("slack_sdk.WebClient", return_value=mc):
                result = notify_broadcast("project_switch", "Switched to myproject", "Re-init all sessions")
        self.assertTrue(result)
        mc.chat_postMessage.assert_called_once()

    def test_api_exception_returns_false_with_warning(self):
        mc = MagicMock()
        mc.chat_postMessage.side_effect = Exception("Network timeout")
        stderr = StringIO()
        with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "xoxb-test"}):
            with patch("slack_sdk.WebClient", return_value=mc):
                with patch("sys.stderr", stderr):
                    result = notify_broadcast("event", "subj", "body")
        self.assertFalse(result)
        self.assertIn("WARNING", stderr.getvalue())


# ---------------------------------------------------------------------------
# Block Kit fallback
# ---------------------------------------------------------------------------

class TestBlockKitFallback(unittest.TestCase):

    def test_plain_text_fallback_when_block_construction_fails(self):
        """If block list construction raises, _post_message falls back to plain text."""
        mc = _webclient_mock()

        # A header object that raises TypeError on slicing forces blocks = None
        class _BadStr:
            def __getitem__(self, key):
                raise RuntimeError("forced slice failure")
            def __str__(self):
                return "bad-header"

        bad_header = _BadStr()

        with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "xoxb-test"}):
            with patch("slack_sdk.WebClient", return_value=mc):
                with patch("slack_notifier._get_project", return_value="global"):
                    result = _post_message("ai-team", bad_header, "body text")

        self.assertTrue(result)
        mc.chat_postMessage.assert_called_once()
        kwargs = mc.chat_postMessage.call_args[1]
        # Plain-text fallback: no 'blocks' key in call kwargs
        self.assertNotIn("blocks", kwargs)
        self.assertIn("text", kwargs)


# ---------------------------------------------------------------------------
# CLI main()
# ---------------------------------------------------------------------------

class TestMain(unittest.TestCase):

    def _run_main(self, argv):
        """Invoke main() with the given argv list.

        Returns (exit_code: int, stderr_output: str).
        main() always calls sys.exit(0), so SystemExit is always raised.
        """
        stderr = StringIO()
        with patch.object(sys, "argv", ["slack_notifier.py"] + argv), \
                patch("sys.stderr", stderr):
            try:
                main()
                return 0, stderr.getvalue()
            except SystemExit as exc:
                return exc.code, stderr.getvalue()

    def test_role_message_command(self):
        mc = _webclient_mock()
        with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "xoxb-test"}):
            with patch("slack_sdk.WebClient", return_value=mc):
                code, _ = self._run_main(
                    ["role_message", "manager", "developer", "Hello", "Body"]
                )
        self.assertEqual(code, 0)
        mc.chat_postMessage.assert_called_once()

    def test_task_event_command_with_details(self):
        mc = _webclient_mock()
        with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "xoxb-test"}):
            with patch("slack_sdk.WebClient", return_value=mc):
                code, _ = self._run_main(
                    ["task_event", "TASK-003", "approved", "manager", "global", "Details here"]
                )
        self.assertEqual(code, 0)
        mc.chat_postMessage.assert_called_once()

    def test_task_event_command_without_details(self):
        mc = _webclient_mock()
        with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "xoxb-test"}):
            with patch("slack_sdk.WebClient", return_value=mc):
                code, _ = self._run_main(
                    ["task_event", "TASK-004", "in_progress", "developer", "global"]
                )
        self.assertEqual(code, 0)
        mc.chat_postMessage.assert_called_once()

    def test_broadcast_command(self):
        mc = _webclient_mock()
        with patch.dict(os.environ, {"SLACK_BOT_TOKEN": "xoxb-test"}):
            with patch("slack_sdk.WebClient", return_value=mc):
                code, _ = self._run_main(
                    ["broadcast", "cr_created", "CR-004: Slack", "New CR approved"]
                )
        self.assertEqual(code, 0)
        mc.chat_postMessage.assert_called_once()

    def test_unknown_command_warns_stderr_exits_0(self):
        code, stderr = self._run_main(["unknown_cmd"])
        self.assertEqual(code, 0)
        self.assertIn("WARNING", stderr)
        self.assertIn("unknown_cmd", stderr)

    def test_missing_args_role_message_warns_stderr_exits_0(self):
        # role_message requires 4 args after the command; provide only 1
        code, stderr = self._run_main(["role_message", "manager"])
        self.assertEqual(code, 0)
        self.assertIn("Usage", stderr)

    def test_no_command_warns_stderr_exits_0(self):
        code, stderr = self._run_main([])
        self.assertEqual(code, 0)
        self.assertIn("Usage", stderr)


if __name__ == "__main__":
    unittest.main()
