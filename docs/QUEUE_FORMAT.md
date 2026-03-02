# Slack Queue Format Specification

## Overview

All inter-role communication uses Slack channels as the single source of truth.
There are no local queue files. Messages are posted via `hooks/slack_queue.py` using
Slack Block Kit formatting, and state is tracked via emoji reactions.

---

## Channels

| Channel | Purpose |
|---------|---------|
| `#ai-team` | Broadcasts: task events, CR summaries, daily reports, session starts |
| `#role-owner` | Queue items addressed to the Owner role |
| `#role-manager` | Queue items addressed to the Manager role |
| `#role-architect` | Queue items addressed to the Architect role |
| `#role-developer` | Queue items addressed to the Developer role |
| `#role-integrator` | Queue items addressed to the Integrator role |
| `#role-devop` | Queue items addressed to the DevOp role |
| `#role-production-engineer` | Queue items addressed to the Production Engineer role |

Channel names are configurable via environment variables (see `docs/slack_setup.md`).

---

## Message Format (Block Kit)

Each queue item is posted as a Slack message with three blocks:

### 1. Header Block
```json
{"type": "header", "text": {"type": "plain_text", "text": "<subject>"}}
```

### 2. Section Block (Body)
```json
{"type": "section", "text": {"type": "mrkdwn", "text": "<message body>"}}
```

### 3. Context Block (Metadata)
```json
{
  "type": "context",
  "elements": [
    {"type": "mrkdwn", "text": "[project: <name>] [type: <type>] [priority: <level>] [task: <id>] [from: <role>]"}
  ]
}
```

The context block is both human-readable in Slack and machine-parseable via regex:
```python
re.compile(r"\[(\w+):\s*([^\]]+)\]")
```

---

## State Tracking (Emoji Reactions)

Message state is tracked via emoji reactions on each Slack message:

| State | Reaction | Meaning |
|-------|----------|---------|
| **Unread** | _(no reaction)_ | New item, not yet seen by recipient |
| **Acknowledged** | :eyes: | Recipient has seen and acknowledged the item |
| **Completed** | :white_check_mark: | Action has been taken on the item |

### State Transitions
- `unread → acknowledged`: `/check-queue` adds `:eyes:` reaction
- `acknowledged → completed`: `/complete-item` adds `:white_check_mark:` reaction

---

## Queue Item ID

Queue items are identified by their **Slack message timestamp** (`ts`), e.g., `1709337600.123456`.
This replaces the old `Q-YYYYMMDD-NNN` format.

---

## Item Types

| Type | When Used |
|------|-----------|
| `task_assignment` | Assigning a new task to a role |
| `status_request` | Requesting a status update |
| `review_request` | Requesting code/design review |
| `approval_request` | Requesting task approval |
| `merge_request` | Requesting a branch merge |
| `commit_request` | Requesting code commit |
| `info` | General information or notification |
| `blocker` | Reporting a blocker |
| `priority_change` | Notifying about priority change |

---

## Priority Levels

- `critical` — Immediate attention required
- `high` — Handle as soon as possible
- `medium` — Normal priority (default)
- `low` — Handle when convenient

---

## CLI Reference

```bash
# Post a queue item to a role's channel
python hooks/slack_queue.py post <to_role> <from_role> <subject> <message> \
    [--type=info] [--priority=medium] [--project=global] [--task-id=TASK-NNN]

# Post a broadcast to #ai-team
python hooks/slack_queue.py broadcast <event_type> <subject> <body> [--project=global]

# Read queue items for a role
python hooks/slack_queue.py read <role> [--unread-only] [--limit=50]

# Count unread items
python hooks/slack_queue.py count <role>

# Acknowledge an item (add :eyes: reaction)
python hooks/slack_queue.py ack <role> <message_ts>

# Complete an item (add :white_check_mark: reaction)
python hooks/slack_queue.py complete <role> <message_ts>
```

---

## Graceful Degradation

All Slack operations follow these rules:
1. `SLACK_BOT_TOKEN` not set → silent no-op (return `None`/`False`/`[]`)
2. `slack_sdk` not installed → silent no-op
3. Slack API error → log warning to stderr, return failure value
4. CLI exit code is always 0 (commands never abort due to Slack errors)
