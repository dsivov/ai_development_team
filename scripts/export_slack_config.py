#!/usr/bin/env python3
"""
Export the current Slack workspace configuration for AI Development Team channels.

Lists all channels, filters to ai-team and role-* channels, and writes a JSON
file with channel names, IDs, topics, and purposes.

Usage:
    python export_slack_config.py
    python export_slack_config.py --output my_config.json
"""

import argparse
import json
import os
import sys

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

DEFAULT_OUTPUT = "slack_config.json"
CHANNEL_PREFIXES = ("ai-team", "role-")


def fetch_channels(client: WebClient) -> list[dict]:
    """Fetch all public channels and filter to AI Dev Team channels."""
    matched = []
    try:
        cursor = None
        while True:
            resp = client.conversations_list(
                types="public_channel",
                limit=200,
                cursor=cursor,
            )
            for ch in resp.get("channels", []):
                name = ch.get("name", "")
                if name.startswith(CHANNEL_PREFIXES):
                    matched.append(
                        {
                            "name": name,
                            "id": ch["id"],
                            "topic": ch.get("topic", {}).get("value", ""),
                            "purpose": ch.get("purpose", {}).get("value", ""),
                            "is_archived": ch.get("is_archived", False),
                            "num_members": ch.get("num_members", 0),
                        }
                    )
                cursor = resp.get("response_metadata", {}).get("next_cursor")
                if not cursor:
                    break
    except SlackApiError as e:
        print(f"ERROR fetching channels: {e.response['error']}", file=sys.stderr)
        sys.exit(1)

    matched.sort(key=lambda c: c["name"])
    return matched


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Export Slack workspace config for AI Development Team channels"
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT,
        help=f"Output JSON file path (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args()

    token = os.environ.get("SLACK_BOT_TOKEN")
    if not token:
        print("ERROR: SLACK_BOT_TOKEN environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    client = WebClient(token=token)
    print("Fetching channel list from Slack...")
    channels = fetch_channels(client)

    if not channels:
        print("WARNING: No ai-team or role-* channels found.", file=sys.stderr)

    config = {
        "exported_by": "export_slack_config.py",
        "channel_count": len(channels),
        "channels": channels,
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"Exported {len(channels)} channel(s) to {args.output}")
    for ch in channels:
        status = " (archived)" if ch["is_archived"] else ""
        print(f"  #{ch['name']} [{ch['id']}]{status}")


if __name__ == "__main__":
    main()
