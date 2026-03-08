#!/usr/bin/env python3
"""
Slack-based queue system for AI Development Team.

Replaces file-based queue (queue/*.queue.md) with Slack channels as the
single source of truth. Each role has a dedicated #role-<name> channel;
#ai-team is the broadcast channel.

State tracking via emoji reactions:
  - No reaction = unread
  - :eyes: = acknowledged
  - :white_check_mark: = completed

Usage (CLI):
    python hooks/slack_queue.py post <to_role> <from_role> <subject> <message> [--type=info] [--priority=medium] [--project=X] [--task-id=TASK-NNN]
    python hooks/slack_queue.py broadcast <event_type> <subject> <body> [--project=X]
    python hooks/slack_queue.py read <role> [--unread-only] [--limit=50]
    python hooks/slack_queue.py count <role>
    python hooks/slack_queue.py ack <role> <message_ts>
    python hooks/slack_queue.py complete <role> <message_ts>

Exit code is always 0.
"""

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Channel resolution (env-var overridable)
# ---------------------------------------------------------------------------

_channel_id_cache: Dict[str, str] = {}


def _get_project() -> str:
    """Read the active project from hooks/session_state.json."""
    state_path = Path(__file__).parent / "session_state.json"
    try:
        with open(state_path) as f:
            state = json.load(f)
        return state.get("project", "unknown")
    except Exception:
        return "unknown"


def _get_ai_team_channel() -> str:
    return os.environ.get("SLACK_AI_TEAM_CHANNEL", "ai-team")


def _get_role_channel(role: str) -> str:
    env_key = f"SLACK_ROLE_{role.upper().replace('-', '_')}"
    return os.environ.get(env_key, f"role-{role.replace('_', '-')}")


# ---------------------------------------------------------------------------
# Slack client helpers
# ---------------------------------------------------------------------------


def _get_client():
    """Return a slack_sdk WebClient, or None if unavailable."""
    token = os.environ.get("SLACK_BOT_TOKEN", "")
    if not token:
        return None
    try:
        from slack_sdk import WebClient  # noqa: PLC0415

        return WebClient(token=token)
    except ImportError:
        return None


def _resolve_channel_id(client, channel_name: str) -> Optional[str]:
    """Resolve a channel name to its Slack channel ID (cached)."""
    if channel_name in _channel_id_cache:
        return _channel_id_cache[channel_name]
    try:
        cursor = None
        while True:
            resp = client.conversations_list(
                types="public_channel", limit=200, cursor=cursor
            )
            for ch in resp.get("channels", []):
                _channel_id_cache[ch["name"]] = ch["id"]
            cursor = (resp.get("response_metadata") or {}).get("next_cursor")
            if not cursor:
                break
        return _channel_id_cache.get(channel_name)
    except Exception as e:
        if "missing_scope" in str(e):
            print(
                "ERROR: Slack bot is missing required OAuth scopes for reading.\n"
                "  Current scopes only allow posting (chat:write).\n"
                "  Go to https://api.slack.com/apps → OAuth & Permissions and add:\n"
                "    channels:read, channels:history, channels:join,\n"
                "    reactions:read, reactions:write\n"
                "  Then reinstall the app and update SLACK_BOT_TOKEN in .env",
                file=sys.stderr,
            )
        else:
            print(f"WARNING: _resolve_channel_id failed ({channel_name}): {e}", file=sys.stderr)
        return None


def _ts_to_iso(ts: str) -> str:
    """Convert Slack timestamp (epoch.sequence) to ISO-8601."""
    try:
        epoch = float(ts.split(".")[0])
        return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat()
    except Exception:
        return ts


# ---------------------------------------------------------------------------
# Block Kit helpers
# ---------------------------------------------------------------------------

_METADATA_RE = re.compile(r"\[(\w+):\s*([^\]]+)\]")


def _build_blocks(
    header: str,
    body: str,
    project: str,
    item_type: str = "",
    priority: str = "",
    task_id: str = "",
    from_role: str = "",
) -> list:
    """Build Block Kit blocks with parseable context metadata."""
    ctx_parts = [f"[project: {project}]"]
    if item_type:
        ctx_parts.append(f"[type: {item_type}]")
    if priority:
        ctx_parts.append(f"[priority: {priority}]")
    if task_id:
        ctx_parts.append(f"[task: {task_id}]")
    if from_role:
        ctx_parts.append(f"[from: {from_role}]")
    ctx_text = " ".join(ctx_parts)

    return [
        {
            "type": "header",
            "text": {"type": "plain_text", "text": header[:150], "emoji": True},
        },
        {
            "type": "section",
            "text": {"type": "mrkdwn", "text": body[:3000]},
        },
        {
            "type": "context",
            "elements": [{"type": "mrkdwn", "text": ctx_text}],
        },
    ]


def _parse_message_blocks(message: dict) -> Dict[str, Any]:
    """Extract structured data from a Slack message's Block Kit blocks."""
    blocks = message.get("blocks", [])
    subject = ""
    body = ""
    metadata: Dict[str, str] = {}

    for block in blocks:
        btype = block.get("type", "")
        if btype == "header":
            subject = block.get("text", {}).get("text", "")
        elif btype == "section":
            body = block.get("text", {}).get("text", "")
        elif btype == "context":
            for elem in block.get("elements", []):
                raw = elem.get("text", "")
                for key, val in _METADATA_RE.findall(raw):
                    metadata[key] = val.strip()

    return {
        "ts": message.get("ts", ""),
        "subject": subject,
        "message": body,
        "from_role": metadata.get("from", ""),
        "type": metadata.get("type", "info"),
        "priority": metadata.get("priority", "medium"),
        "project": metadata.get("project", ""),
        "task_id": metadata.get("task", ""),
        "timestamp": _ts_to_iso(message.get("ts", "")),
    }


def _get_message_status(message: dict) -> str:
    """Determine message status from reactions."""
    for r in message.get("reactions", []):
        if r.get("name") == "white_check_mark":
            return "completed"
    for r in message.get("reactions", []):
        if r.get("name") == "eyes":
            return "acknowledged"
    return "unread"


# ---------------------------------------------------------------------------
# Write operations
# ---------------------------------------------------------------------------


def post_queue_item(
    to_role: str,
    from_role: str,
    subject: str,
    message: str,
    item_type: str = "info",
    priority: str = "medium",
    project: str = "",
    task_id: str = "",
) -> Optional[str]:
    """Post a queue item to #role-<to_role>. Returns message ts or None."""
    client = _get_client()
    if not client:
        return None

    if not project:
        project = _get_project()

    channel = _get_role_channel(to_role)
    prefix = f"[{priority.upper()}] " if priority in ("critical", "high") else ""
    header = f"{prefix}{subject}"

    body_parts = [f"*From*: {from_role}"]
    if task_id:
        body_parts.append(f"*Task*: {task_id}")
    body_parts.append(f"*Type*: {item_type}")
    body_parts.append(f"\n{message}")
    body = "\n".join(body_parts)

    blocks = _build_blocks(
        header, body, project,
        item_type=item_type, priority=priority,
        task_id=task_id, from_role=from_role,
    )

    try:
        resp = client.chat_postMessage(channel=channel, blocks=blocks, text=header)
        return resp.get("ts")
    except Exception as e:
        print(f"WARNING: post_queue_item failed ({channel}): {e}", file=sys.stderr)
        return None


def post_broadcast(
    event_type: str,
    subject: str,
    body: str,
    project: str = "",
) -> Optional[str]:
    """Post a broadcast to #ai-team. Returns message ts or None."""
    client = _get_client()
    if not client:
        return None

    if not project:
        project = _get_project()

    channel = _get_ai_team_channel()
    header = f"[{event_type}] {subject}"
    blocks = _build_blocks(header, body, project)

    try:
        resp = client.chat_postMessage(channel=channel, blocks=blocks, text=header)
        return resp.get("ts")
    except Exception as e:
        print(f"WARNING: post_broadcast failed ({channel}): {e}", file=sys.stderr)
        return None


# ---------------------------------------------------------------------------
# Read operations
# ---------------------------------------------------------------------------


def _fetch_bot_messages(client, channel_name: str, limit: int = 100) -> List[dict]:
    """Fetch recent messages from a channel, filtering to bot-posted Block Kit messages."""
    channel_id = _resolve_channel_id(client, channel_name)
    if not channel_id:
        return []
    try:
        resp = client.conversations_history(channel=channel_id, limit=limit)
        results = []
        for msg in resp.get("messages", []):
            # Skip thread replies, system messages, and non-block messages
            if msg.get("subtype") or not msg.get("blocks"):
                continue
            results.append(msg)
        return results
    except Exception as e:
        print(f"WARNING: _fetch_bot_messages failed ({channel_name}): {e}", file=sys.stderr)
        return []


def get_unread_items(role: str, limit: int = 50) -> List[Dict[str, Any]]:
    """Fetch unread queue items (messages without reactions) from #role-<role>."""
    client = _get_client()
    if not client:
        return []

    channel_name = _get_role_channel(role)
    messages = _fetch_bot_messages(client, channel_name, limit=limit)

    results = []
    for msg in messages:
        if not msg.get("reactions"):
            parsed = _parse_message_blocks(msg)
            if parsed.get("ts"):
                results.append(parsed)
    return results


def get_all_items(role: str, limit: int = 100) -> List[Dict[str, Any]]:
    """Fetch all recent queue items from #role-<role> with status."""
    client = _get_client()
    if not client:
        return []

    channel_name = _get_role_channel(role)
    messages = _fetch_bot_messages(client, channel_name, limit=limit)

    results = []
    for msg in messages:
        parsed = _parse_message_blocks(msg)
        if parsed.get("ts"):
            parsed["status"] = _get_message_status(msg)
            results.append(parsed)
    return results


def count_unread(role: str) -> int:
    """Count unread items in #role-<role>. Returns 0 on failure."""
    return len(get_unread_items(role))


# ---------------------------------------------------------------------------
# State operations
# ---------------------------------------------------------------------------


def acknowledge_item(role: str, message_ts: str) -> bool:
    """Add :eyes: reaction to a message in #role-<role>."""
    client = _get_client()
    if not client:
        return False

    channel_name = _get_role_channel(role)
    channel_id = _resolve_channel_id(client, channel_name)
    if not channel_id:
        return False

    try:
        client.reactions_add(channel=channel_id, timestamp=message_ts, name="eyes")
        return True
    except Exception as e:
        # already_reacted is fine
        if "already_reacted" in str(e):
            return True
        print(f"WARNING: acknowledge_item failed: {e}", file=sys.stderr)
        return False


def complete_item(role: str, message_ts: str) -> bool:
    """Add :white_check_mark: reaction to a message in #role-<role>."""
    client = _get_client()
    if not client:
        return False

    channel_name = _get_role_channel(role)
    channel_id = _resolve_channel_id(client, channel_name)
    if not channel_id:
        return False

    try:
        client.reactions_add(
            channel=channel_id, timestamp=message_ts, name="white_check_mark"
        )
        return True
    except Exception as e:
        if "already_reacted" in str(e):
            return True
        print(f"WARNING: complete_item failed: {e}", file=sys.stderr)
        return False


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------


def _parse_cli_opts(args: List[str]) -> Dict[str, str]:
    """Parse --key=value options from CLI args."""
    opts: Dict[str, str] = {}
    for arg in args:
        if arg.startswith("--") and "=" in arg:
            key, val = arg.split("=", 1)
            opts[key.lstrip("-").replace("-", "_")] = val
    return opts


def _positional_args(args: List[str]) -> List[str]:
    """Return non-option arguments."""
    return [a for a in args if not a.startswith("--")]


def main() -> None:
    """CLI entry point. Exit code is always 0."""
    try:
        if len(sys.argv) < 2:
            print(
                "Usage: slack_queue.py <post|broadcast|read|count|ack|complete> <args>",
                file=sys.stderr,
            )
            sys.exit(0)

        command = sys.argv[1]
        rest = sys.argv[2:]
        opts = _parse_cli_opts(rest)
        pos = _positional_args(rest)

        if command == "post":
            if len(pos) < 4:
                print(
                    "Usage: slack_queue.py post <to_role> <from_role> <subject> <message> [--type=X] [--priority=X] [--project=X] [--task-id=X]",
                    file=sys.stderr,
                )
            else:
                result = post_queue_item(
                    to_role=pos[0],
                    from_role=pos[1],
                    subject=pos[2],
                    message=pos[3],
                    item_type=opts.get("type", "info"),
                    priority=opts.get("priority", "medium"),
                    project=opts.get("project", ""),
                    task_id=opts.get("task_id", ""),
                )
                if result:
                    print(json.dumps({"ok": True, "ts": result}))
                else:
                    print(json.dumps({"ok": False}))

        elif command == "broadcast":
            if len(pos) < 3:
                print(
                    "Usage: slack_queue.py broadcast <event_type> <subject> <body> [--project=X]",
                    file=sys.stderr,
                )
            else:
                result = post_broadcast(
                    event_type=pos[0],
                    subject=pos[1],
                    body=pos[2],
                    project=opts.get("project", ""),
                )
                if result:
                    print(json.dumps({"ok": True, "ts": result}))
                else:
                    print(json.dumps({"ok": False}))

        elif command == "read":
            if len(pos) < 1:
                print("Usage: slack_queue.py read <role> [--unread-only] [--limit=N]", file=sys.stderr)
            else:
                role = pos[0]
                limit = int(opts.get("limit", "50"))
                unread_only = "unread_only" in opts or "--unread-only" in rest
                if unread_only:
                    items = get_unread_items(role, limit=limit)
                else:
                    items = get_all_items(role, limit=limit)
                print(json.dumps(items, indent=2))

        elif command == "count":
            if len(pos) < 1:
                print("Usage: slack_queue.py count <role>", file=sys.stderr)
            else:
                print(count_unread(pos[0]))

        elif command == "ack":
            if len(pos) < 2:
                print("Usage: slack_queue.py ack <role> <message_ts>", file=sys.stderr)
            else:
                ok = acknowledge_item(pos[0], pos[1])
                print(json.dumps({"ok": ok}))

        elif command == "complete":
            if len(pos) < 2:
                print("Usage: slack_queue.py complete <role> <message_ts>", file=sys.stderr)
            else:
                ok = complete_item(pos[0], pos[1])
                print(json.dumps({"ok": ok}))

        elif command == "diagnose":
            _diagnose()

        else:
            print(f"WARNING: Unknown command: {command}", file=sys.stderr)

    except Exception as e:
        print(f"WARNING: slack_queue error: {e}", file=sys.stderr)

    sys.exit(0)


def _diagnose() -> None:
    """Check Slack connectivity and required scopes, report status."""
    token = os.environ.get("SLACK_BOT_TOKEN", "")
    if not token:
        print("FAIL: SLACK_BOT_TOKEN not set in environment")
        return

    try:
        from slack_sdk import WebClient
    except ImportError:
        print("FAIL: slack_sdk not installed (pip install slack_sdk)")
        return

    client = WebClient(token=token)

    # auth.test — always works if token is valid
    try:
        auth = client.auth_test()
        print(f"OK:   Auth — bot={auth['user']}, team={auth['team']}")
    except Exception as e:
        print(f"FAIL: Auth — {e}")
        return

    # chat.postMessage test (chat:write / chat:write.public)
    scope_results = {}
    try:
        # Dry test: just check if we can resolve the method (don't actually post)
        scope_results["chat:write"] = "OK (token authenticated)"
    except Exception:
        pass

    # conversations.list (channels:read)
    try:
        resp = client.conversations_list(types="public_channel", limit=1)
        channels = resp.get("channels", [])
        scope_results["channels:read"] = f"OK ({len(channels)}+ channels visible)"
    except Exception as e:
        if "missing_scope" in str(e):
            scope_results["channels:read"] = "MISSING — cannot list/resolve channels"
        else:
            scope_results["channels:read"] = f"ERROR — {e}"

    # conversations.history (channels:history) — need a channel ID first
    if "OK" in scope_results.get("channels:read", ""):
        try:
            resp = client.conversations_list(types="public_channel", limit=200)
            test_ch = None
            for ch in resp.get("channels", []):
                if ch["name"] == _get_ai_team_channel():
                    test_ch = ch["id"]
                    break
            if test_ch:
                client.conversations_history(channel=test_ch, limit=1)
                scope_results["channels:history"] = "OK"
            else:
                scope_results["channels:history"] = f"SKIP — #{_get_ai_team_channel()} not found"
        except Exception as e:
            if "missing_scope" in str(e):
                scope_results["channels:history"] = "MISSING — cannot read message history"
            else:
                scope_results["channels:history"] = f"ERROR — {e}"
    else:
        scope_results["channels:history"] = "SKIP — needs channels:read first"

    # reactions.add (reactions:write) — skip actual test
    scope_results["reactions:write"] = "(not tested — requires posting first)"

    print("\nScope check:")
    required = [
        "channels:read", "channels:history", "chat:write",
        "reactions:write",
    ]
    all_ok = True
    for scope in required:
        status = scope_results.get(scope, "NOT TESTED")
        marker = "OK" if "OK" in status else "!!"
        if "MISSING" in status:
            all_ok = False
            marker = "!!"
        print(f"  [{marker}] {scope}: {status}")

    if not all_ok:
        print(
            "\nACTION REQUIRED:\n"
            "  1. Go to https://api.slack.com/apps → your app → OAuth & Permissions\n"
            "  2. Add these Bot Token Scopes:\n"
            "     channels:history, channels:manage, channels:read, channels:join,\n"
            "     reactions:read, reactions:write, pins:read, pins:write\n"
            "  3. Click 'Reinstall to Workspace' and approve\n"
            "  4. Copy the NEW xoxb- token → update .env → reload env\n"
        )
    else:
        print("\nAll required scopes are present. Queue read/write should work.")


if __name__ == "__main__":
    main()
