---
description: Send a message to another team member via Slack
argument-hint: <role> <message>
---

# Send Message

## Arguments
$ARGUMENTS

## Context
- Session state from `hooks/session_state.json`

## Valid Target Roles
- `owner`
- `manager`
- `architect`
- `developer`
- `integrator`
- `devop`
- `production_engineer`

## Steps

1. Read `hooks/session_state.json` for sender role and project.
   If no session is initialized, tell the user to run `/init-session` first.

2. Parse target role and message from $ARGUMENTS.
   - First word is the target role
   - Everything after is the message
   - If either is missing, ask the user to provide them

3. Validate the target role is one of the valid roles listed above.

4. **Post to Slack queue** (this IS the queue delivery — Slack is the source of truth):
   - Run: `python hooks/slack_queue.py post <target_role> <sender_role> "Message from <sender_role>" "<message>" --type=info --priority=medium --project=<project>`
   - If `SLACK_BOT_TOKEN` is not set or the call fails, warn the user: "Queue message could not be delivered (Slack unavailable)."

5. Display confirmation: `Message sent to <target_role>.`
