#!/usr/bin/env python3
"""
Slack notification layer for AI Development Team.

Provides both a Python API and CLI interface for posting notifications
to Slack. All functions are fire-and-forget: they return bool and never
raise exceptions. Missing token or slack_sdk silently no-op.

Usage (CLI):
    python hooks/slack_notifier.py role_message <from_role> <to_role> <subject> <message>
    python hooks/slack_notifier.py task_event <task_id> <event> <actor_role> <project> [details]
    python hooks/slack_notifier.py broadcast <event_type> <subject> <body>

Exit code is always 0.
"""

import json
import os
import sys
from pathlib import Path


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
    """Resolve the #ai-team channel name from env or default."""
    return os.environ.get("SLACK_AI_TEAM_CHANNEL", "ai-team")


def _get_role_channel(role: str) -> str:
    """Resolve the per-role channel name from env or default."""
    env_key = f"SLACK_ROLE_{role.upper().replace('-', '_')}"
    return os.environ.get(env_key, f"role-{role}")


def _post_message(channel: str, header: str, body: str) -> bool:
    """Post a Block Kit message to a Slack channel.

    Returns True on success. Returns False silently if token/sdk missing.
    Returns False with stderr warning on API error.
    """
    token = os.environ.get("SLACK_BOT_TOKEN", "")
    if not token:
        return False

    try:
        from slack_sdk import WebClient  # noqa: PLC0415
    except ImportError:
        return False

    project = _get_project()

    blocks = None
    try:
        blocks = [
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
                "elements": [{"type": "mrkdwn", "text": f"[project: {project}]"}],
            },
        ]
    except Exception:
        blocks = None

    client = WebClient(token=token)
    try:
        if blocks:
            client.chat_postMessage(channel=channel, blocks=blocks, text=header)
        else:
            client.chat_postMessage(
                channel=channel,
                text=f"*{header}*\n{body}\n[project: {project}]",
            )
        return True
    except Exception as e:
        print(f"WARNING: Slack notification failed ({channel}): {e}", file=sys.stderr)
        return False


def notify_role_message(from_role: str, to_role: str, subject: str, message: str) -> bool:
    """Post a queue message notification to the recipient's #role-<name> channel.

    Returns True on success, False on any failure (including silent no-ops).
    Never raises exceptions.
    """
    try:
        channel = _get_role_channel(to_role)
        header = f"Message from {from_role}: {subject}"
        body = f"*From*: {from_role}\n*To*: {to_role}\n*Subject*: {subject}\n\n{message}"
        return _post_message(channel, header, body)
    except Exception as e:
        print(f"WARNING: notify_role_message failed: {e}", file=sys.stderr)
        return False


def notify_task_event(
    task_id: str, event: str, actor_role: str, project: str, details: str = ""
) -> bool:
    """Post a task status event to #ai-team.

    Returns True on success, False on any failure (including silent no-ops).
    Never raises exceptions.
    """
    try:
        channel = _get_ai_team_channel()
        header = f"Task {task_id}: {event}"
        body = (
            f"*Task*: {task_id}\n"
            f"*Event*: {event}\n"
            f"*Actor*: {actor_role}\n"
            f"*Project*: {project}"
        )
        if details:
            body += f"\n\n{details}"
        return _post_message(channel, header, body)
    except Exception as e:
        print(f"WARNING: notify_task_event failed: {e}", file=sys.stderr)
        return False


def notify_broadcast(event_type: str, subject: str, body: str) -> bool:
    """Post a general broadcast to #ai-team.

    Returns True on success, False on any failure (including silent no-ops).
    Never raises exceptions.
    """
    try:
        channel = _get_ai_team_channel()
        header = f"[{event_type}] {subject}"
        return _post_message(channel, header, body)
    except Exception as e:
        print(f"WARNING: notify_broadcast failed: {e}", file=sys.stderr)
        return False


def main() -> None:
    """CLI entry point. Exit code is always 0."""
    try:
        if len(sys.argv) < 2:
            print(
                "Usage: slack_notifier.py <role_message|task_event|broadcast> <args>",
                file=sys.stderr,
            )
            sys.exit(0)

        command = sys.argv[1]

        if command == "role_message":
            if len(sys.argv) < 6:
                print(
                    "Usage: slack_notifier.py role_message <from> <to> <subject> <message>",
                    file=sys.stderr,
                )
            else:
                notify_role_message(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])

        elif command == "task_event":
            if len(sys.argv) < 6:
                print(
                    "Usage: slack_notifier.py task_event <task_id> <event> <actor> <project> [details]",
                    file=sys.stderr,
                )
            else:
                details = sys.argv[6] if len(sys.argv) > 6 else ""
                notify_task_event(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], details)

        elif command == "broadcast":
            if len(sys.argv) < 5:
                print(
                    "Usage: slack_notifier.py broadcast <event_type> <subject> <body>",
                    file=sys.stderr,
                )
            else:
                notify_broadcast(sys.argv[2], sys.argv[3], sys.argv[4])

        else:
            print(f"WARNING: Unknown command: {command}", file=sys.stderr)

    except Exception as e:
        print(f"WARNING: slack_notifier error: {e}", file=sys.stderr)

    sys.exit(0)


if __name__ == "__main__":
    main()
