#!/usr/bin/env python3
"""
Bootstrap a Slack workspace for the AI Development Team.

Creates the required channels, sets topics/purposes, joins each channel,
and posts + pins a welcome message.

Usage:
    python bootstrap_slack.py
    python bootstrap_slack.py --prefix myteam
    python bootstrap_slack.py --dry-run
"""

import argparse
import os
import sys
import json

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError


# Channel definitions: (suffix, topic, purpose, welcome_message)
CHANNEL_DEFS = [
    (
        "ai-team",
        "AI Development Team - Main Channel",
        "Central hub for the AI Development Team. Cross-role announcements and coordination.",
        "Welcome to the AI Development Team main channel! "
        "This is the central hub for cross-role announcements, coordination, and team-wide updates.",
    ),
    (
        "owner",
        "Owner Role - Strategic Direction",
        "External system interface, strategic direction, and project switching.",
        "Welcome to the Owner channel. "
        "Use this channel for strategic direction, external stakeholder communication, and project switching.",
    ),
    (
        "manager",
        "Manager Role - Project Management",
        "Project management, task creation, priorities, and approvals.",
        "Welcome to the Manager channel. "
        "Use this channel for task management, change requests, priorities, and approval workflows.",
    ),
    (
        "architect",
        "Architect Role - System Design",
        "System design, architecture decisions, and code review.",
        "Welcome to the Architect channel. "
        "Use this channel for architecture decisions, design discussions, and code review coordination.",
    ),
    (
        "developer",
        "Developer Role - Implementation",
        "Feature implementation, bug fixes, and coding tasks.",
        "Welcome to the Developer channel. "
        "Use this channel for implementation discussions, code questions, and task progress updates.",
    ),
    (
        "integrator",
        "Integrator Role - Git & Testing",
        "Git operations, testing, dependency management, and branch integration.",
        "Welcome to the Integrator channel. "
        "Use this channel for commit requests, test results, merge coordination, and dependency updates.",
    ),
    (
        "devop",
        "DevOp Role - Infrastructure",
        "Infrastructure, deployment, CI/CD, and environment issues.",
        "Welcome to the DevOp channel. "
        "Use this channel for infrastructure changes, deployment requests, CI/CD updates, and environment issues.",
    ),
    (
        "production-engineer",
        "Production Engineer Role - Releases",
        "Master branch merges, release validation, and risk analysis.",
        "Welcome to the Production Engineer channel. "
        "Use this channel for release validation, main-branch merge requests, and production risk analysis.",
    ),
]


def build_channel_name(suffix: str, prefix: str) -> str:
    """Build the full channel name from prefix and suffix."""
    if suffix == "ai-team":
        return "ai-team"
    return f"{prefix}-{suffix}"


def bootstrap(client: WebClient, prefix: str, dry_run: bool) -> dict:
    """Create channels, set metadata, join, post and pin welcome messages.

    Returns a dict mapping channel names to their IDs (empty in dry-run mode).
    """
    channel_map: dict[str, str] = {}

    for suffix, topic, purpose, welcome in CHANNEL_DEFS:
        name = build_channel_name(suffix, prefix)
        print(f"\n--- Channel: #{name} ---")

        if dry_run:
            print(f"  [dry-run] Would create channel #{name}")
            print(f"  [dry-run] Topic: {topic}")
            print(f"  [dry-run] Purpose: {purpose}")
            print(f"  [dry-run] Would join, post, and pin welcome message")
            continue

        # 1. Create channel (or skip if it already exists)
        channel_id = None
        try:
            resp = client.conversations_create(name=name, is_private=False)
            channel_id = resp["channel"]["id"]
            print(f"  Created channel #{name} ({channel_id})")
        except SlackApiError as e:
            if e.response.get("error") == "name_taken":
                print(f"  Channel #{name} already exists, looking up ID...")
                try:
                    for page in client.conversations_list(types="public_channel", limit=200):
                        for ch in page.get("channels", []):
                            if ch["name"] == name:
                                channel_id = ch["id"]
                                break
                        if channel_id:
                            break
                except SlackApiError as list_err:
                    print(f"  ERROR listing channels: {list_err.response['error']}")
                    continue
                if channel_id:
                    print(f"  Found existing channel #{name} ({channel_id})")
                else:
                    print(f"  ERROR: could not find channel #{name} after name_taken")
                    continue
            else:
                print(f"  ERROR creating channel: {e.response['error']}")
                continue

        channel_map[name] = channel_id

        # 2. Set topic
        try:
            client.conversations_setTopic(channel=channel_id, topic=topic)
            print(f"  Set topic")
        except SlackApiError as e:
            print(f"  WARNING setting topic: {e.response['error']}")

        # 3. Set purpose
        try:
            client.conversations_setPurpose(channel=channel_id, purpose=purpose)
            print(f"  Set purpose")
        except SlackApiError as e:
            print(f"  WARNING setting purpose: {e.response['error']}")

        # 4. Bot joins channel
        try:
            client.conversations_join(channel=channel_id)
            print(f"  Joined channel")
        except SlackApiError as e:
            print(f"  WARNING joining channel: {e.response['error']}")

        # 5. Post and pin welcome message
        try:
            msg_resp = client.chat_postMessage(channel=channel_id, text=welcome)
            ts = msg_resp["ts"]
            print(f"  Posted welcome message")
            try:
                client.pins_add(channel=channel_id, timestamp=ts)
                print(f"  Pinned welcome message")
            except SlackApiError as e:
                print(f"  WARNING pinning message: {e.response['error']}")
        except SlackApiError as e:
            print(f"  WARNING posting message: {e.response['error']}")

    return channel_map


def print_env_config(channel_map: dict[str, str], prefix: str) -> None:
    """Print the .env configuration block for the created channels."""
    print("\n" + "=" * 60)
    print("Add the following to your .env file:")
    print("=" * 60)
    for suffix, *_ in CHANNEL_DEFS:
        name = build_channel_name(suffix, prefix)
        env_key = "SLACK_CHANNEL_" + suffix.upper().replace("-", "_")
        channel_id = channel_map.get(name, "<CHANNEL_ID>")
        print(f"{env_key}={channel_id}")
    print("=" * 60)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Bootstrap Slack workspace for the AI Development Team"
    )
    parser.add_argument(
        "--prefix",
        default="role",
        help="Prefix for role channels (default: 'role'). The ai-team channel is never prefixed.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be done without making any API calls.",
    )
    args = parser.parse_args()

    if not args.dry_run:
        token = os.environ.get("SLACK_BOT_TOKEN")
        if not token:
            print("ERROR: SLACK_BOT_TOKEN environment variable is not set.", file=sys.stderr)
            sys.exit(1)
        client = WebClient(token=token)
    else:
        client = None  # type: ignore[assignment]

    print(f"Bootstrapping Slack workspace (prefix={args.prefix!r}, dry_run={args.dry_run})")
    channel_map = bootstrap(client, args.prefix, args.dry_run)
    print_env_config(channel_map, args.prefix)

    if args.dry_run:
        print("\n[dry-run] No changes were made.")
    else:
        print(f"\nBootstrap complete. {len(channel_map)} channel(s) configured.")


if __name__ == "__main__":
    main()
