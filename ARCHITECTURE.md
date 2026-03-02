# Architecture

<!-- Maintained by the Architect role -->
<!-- LAST_UPDATED: 2026-03-01T00:30:00Z -->

## Overview

This document describes the system architecture for projects managed by this AI Development Team.

## Team Framework Architecture

### Communication Layer
- **Slack Queue System**: All inter-role communication flows through Slack channels
- Each role has a dedicated `#role-<name>` channel for incoming queue items
- `#ai-team` channel for broadcasts (task events, CRs, daily reports, sessions)
- Queue items use Block Kit formatting with machine-parseable metadata
- State tracking via emoji reactions: no reaction = unread, :eyes: = acknowledged, :white_check_mark: = completed

### Enforcement Layer
- `hooks/role_enforcer.py` - PreToolUse hook that validates operations against role permissions
- `hooks/session_state.json` - Local session state tracking current role and project
- `.claude/settings.json` - Hook wiring configuration

### Role Layer
- 7 roles with distinct permissions and responsibilities
- Per-role CLAUDE.md files in `roles/<role>/CLAUDE.md`
- Session initialization via `/init-session` command

### Project Layer
- Multi-project support under `projects/<project_name>/`
- Each project has its own tasks, architecture, and source code
- Project template at `projects/_template/`

---

## Slack Queue System

### Overview

Slack is the **single source of truth** for all inter-role communication. There are no local queue files. Messages are posted to Slack channels via `hooks/slack_queue.py`, read back via `conversations.history`, and state is tracked via emoji reactions.

### Architecture Principles

- **Slack-first**: All queue operations go directly to Slack. No local file intermediary.
- **Non-blocking**: Slash commands warn on Slack failures but never abort. Primary operations (TASKS.md, git) always complete.
- **Graceful degradation**: Missing `SLACK_BOT_TOKEN`, missing `slack_sdk`, or API errors all silently no-op.
- **CLI + module dual interface**: `hooks/slack_queue.py` is invokable as a subprocess from slash commands and importable as a Python module.
- **Configurable workspace**: Channel names and bot token configurable via environment variables.

### Workspace Layout

| Channel | Purpose |
|---------|---------|
| `#ai-team` | Broadcasts: task events, CR summaries, daily reports, session announcements |
| `#role-owner` | Queue items for Owner |
| `#role-manager` | Queue items for Manager |
| `#role-architect` | Queue items for Architect |
| `#role-developer` | Queue items for Developer |
| `#role-integrator` | Queue items for Integrator |
| `#role-devop` | Queue items for DevOp |
| `#role-production-engineer` | Queue items for Production Engineer |

### Component: `hooks/slack_queue.py`

**Responsibilities**: Full queue engine — write, read, and state management for all inter-role communication via Slack.

**Write API**:
```python
def post_queue_item(to_role, from_role, subject, message,
                    item_type="info", priority="medium",
                    project="", task_id="") -> Optional[str]
    """Post a queue item to #role-<to_role>. Returns message timestamp or None."""

def post_broadcast(event_type, subject, body, project="") -> Optional[str]
    """Post a broadcast to #ai-team. Returns message timestamp or None."""
```

**Read API**:
```python
def get_unread_items(role, limit=50) -> List[dict]
    """Fetch messages with no reaction from #role-<role>."""

def get_all_items(role, limit=100) -> List[dict]
    """Fetch all messages with parsed metadata and status."""

def count_unread(role) -> int
    """Count messages with no reaction in #role-<role>."""
```

**State API**:
```python
def acknowledge_item(role, message_ts) -> bool
    """Add :eyes: reaction to mark as acknowledged."""

def complete_item(role, message_ts) -> bool
    """Add :white_check_mark: reaction to mark as completed."""
```

**CLI interface**:
```
python hooks/slack_queue.py post <to> <from> <subject> <msg> [--type=X] [--priority=X] [--project=X] [--task-id=X]
python hooks/slack_queue.py broadcast <event_type> <subject> <body> [--project=X]
python hooks/slack_queue.py read <role> [--unread-only] [--limit=N]
python hooks/slack_queue.py count <role>
python hooks/slack_queue.py ack <role> <message_ts>
python hooks/slack_queue.py complete <role> <message_ts>
```
Exit code is always 0 (including failures).

**Environment variables**:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SLACK_BOT_TOKEN` | Yes (to enable) | — | Slack Bot OAuth token (`xoxb-...`). Absent = all calls silently no-op. |
| `SLACK_AI_TEAM_CHANNEL` | No | `ai-team` | Override for `#ai-team` channel name |
| `SLACK_ROLE_<ROLE_UPPER>` | No | `role-<role>` | Per-role channel override |

**Required Bot OAuth scopes**: `channels:history`, `channels:manage`, `channels:read`, `channels:join`, `chat:write`, `chat:write.public`, `reactions:read`, `reactions:write`, `pins:read`, `pins:write`

**State machine** (emoji reactions):

| State | Reaction | Transition |
|-------|----------|------------|
| Unread | _(none)_ | Initial state after `post_queue_item` |
| Acknowledged | :eyes: | `/check-queue` calls `acknowledge_item()` |
| Completed | :white_check_mark: | Task completion calls `complete_item()` |

**Message format**: Block Kit with header (subject), section (body), and context block containing machine-parseable metadata: `[project: X] [type: Y] [priority: Z] [task: W] [from: V]`.

### Data Flow

```
Slash Command Execution
        │
        ▼
  Primary Work Done (TASKS.md update, git ops, etc.)
        │
        ▼
  Slack Queue Call
  python hooks/slack_queue.py post/broadcast <args>
        │
        ├─[SLACK_BOT_TOKEN absent]──→ silent no-op, warn user
        ├─[slack_sdk missing]───────→ silent no-op, warn user
        ├─[API call success]────────→ message posted to Slack
        └─[API call failure]────────→ stderr warning, command continues
        │
        ▼
  Command Confirmation Displayed
```

### Workspace Portability

- **Bootstrap**: `scripts/bootstrap_slack.py` — creates all 8 channels, sets topics, joins bot, pins welcome messages. Supports `--prefix` and `--dry-run` flags.
- **Export**: `scripts/export_slack_config.py` — exports channel list as JSON for replication
- **App Manifest**: `docs/slack_app_manifest.yml` — template for creating the Slack App with all required scopes

---

## Project-Specific Architecture

_Project-specific architecture documentation will be added here as projects are created._
