# Architecture

<!-- Maintained by the Architect role -->
<!-- LAST_UPDATED: 2026-03-01T00:30:00Z -->

## Overview

This document describes the system architecture for projects managed by this AI Development Team.

## Team Framework Architecture

### Communication Layer
- Markdown-based work queue system (`queue/*.queue.md`)
- Each role has a dedicated queue file for incoming messages
- Queue items follow a structured format with IDs, priorities, and types
- **Slack Notification Layer** (CR-004): real-time mirror of queue events (see below)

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

## Slack Notification Layer (CR-004)

### Overview

A non-blocking real-time notification layer on top of the git-based queue system. Markdown queue files remain the **authoritative source of truth** (git-persisted, role-enforced). Slack provides instant message delivery and a unified team activity feed, addressing two gaps in the queue-only model: (1) messages are invisible until committed; (2) no cross-session real-time awareness.

### Architecture Principles

- **Hybrid model**: Queue files = source of truth. Slack = notification mirror only.
- **Non-blocking**: All Slack calls are fire-and-forget. Failures never propagate to the calling command.
- **Graceful degradation**: Missing `SLACK_BOT_TOKEN`, missing `slack_sdk`, or API errors all silently no-op. The primary queue operation always completes successfully.
- **CLI + module dual interface**: `hooks/slack_notifier.py` is invokable as a subprocess from slash command steps and importable as a Python module for tests.

### Workspace Layout

| Channel | Purpose |
|---------|---------|
| `#ai-team` | Broadcast: task status changes, CR summaries, daily reports, session announcements |
| `#role-owner` | Queue message delivery for Owner |
| `#role-manager` | Queue message delivery for Manager |
| `#role-architect` | Queue message delivery for Architect |
| `#role-developer` | Queue message delivery for Developer |
| `#role-integrator` | Queue message delivery for Integrator |
| `#role-devop` | Queue message delivery for DevOp |
| `#role-production-engineer` | Queue message delivery for Production Engineer |

### Component: `hooks/slack_notifier.py`

**Responsibilities**: Wraps `slack_sdk.WebClient`; resolves event types to channel + formatted message; provides CLI interface for injection from slash command markdown steps.

**Public Python interface**:
```python
def notify_role_message(from_role: str, to_role: str, subject: str, message: str) -> bool
    """Post a queue message notification to the recipient's #role-<name> channel."""

def notify_task_event(task_id: str, event: str, actor_role: str, project: str, details: str = "") -> bool
    """Post a task status event to #ai-team (update, approval, review submission)."""

def notify_broadcast(event_type: str, subject: str, body: str) -> bool
    """Post a general broadcast to #ai-team (CR creation, daily report, session start)."""
```

All functions return `True` on success, `False` on any failure (including silent no-ops). They never raise exceptions.

**CLI interface** (used by slash command injection steps):
```
python hooks/slack_notifier.py role_message <from_role> <to_role> <subject> <message>
python hooks/slack_notifier.py task_event   <task_id> <event> <actor_role> <project> [details]
python hooks/slack_notifier.py broadcast    <event_type> <subject> <body>
```
Exit code is always 0 (including failures), so slash commands never abort due to Slack errors.

**Environment variables**:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SLACK_BOT_TOKEN` | Yes (to enable) | — | Slack Bot OAuth token (`xoxb-...`). Absent = all calls silently no-op. |
| `SLACK_AI_TEAM_CHANNEL` | No | `ai-team` | Override for `#ai-team` channel name (without `#`) |
| `SLACK_ROLE_<ROLE_UPPER>` | No | `role-<role>` | Per-role channel override. E.g., `SLACK_ROLE_PRODUCTION_ENGINEER=role-pe` |

**Required Bot OAuth scopes**: `chat:write`, `chat:write.public`

**Error handling hierarchy**:
```
1. SLACK_BOT_TOKEN not set    → return False, exit 0  (completely silent)
2. `slack_sdk` not installed  → return False, exit 0  (completely silent)
3. Slack API error            → log warning to stderr, return False, exit 0
4. Unexpected exception       → log warning to stderr, return False, exit 0
```

**Message formatting**: Uses Slack Block Kit with a header block and markdown body section for readability. Falls back to plain text if block construction fails.

**Multi-project requirement**: Every Slack notification — regardless of function — **must display the active project name** prominently (e.g., as a Block Kit context element: `[project: global]`). This is critical because the team switches projects sequentially; Slack recipients must know which project triggered each event without having to check `session_state.json`.

**Project switch notification (IP-5)**: `/switch-project` must call `notify_broadcast("project_switch", ...)` to post to `#ai-team`. This is non-optional because all sessions must re-initialize after a switch — Slack is the real-time signal that triggers this across all open terminals.

### Hook Injection Pattern

Each relevant slash command receives a new numbered step inserted **after all primary work completes but before the final confirmation display**. The step template:

```markdown
N. **Slack Notification** (non-blocking — failures must not affect this command):
   - Determine the event args from context gathered in previous steps
   - Run: `python hooks/slack_notifier.py <event_type> <args>`
   - If `SLACK_BOT_TOKEN` is not set or the call fails, continue silently
   - Do not alter the command's success/failure outcome based on Slack result
```

This pattern keeps the injection minimal and self-documenting within each command's markdown.

### Integration Points by Phase

| Phase | IP | Command | Event Type | Target Channel |
|-------|----|---------|------------|----------------|
| 1 | IP-1 | `/send-message` | `role_message` | `#role-<recipient>` |
| 1 | IP-2 | `/update-task` | `task_event` | `#ai-team` |
| 1 | IP-2 | `/approve-task` | `task_event` | `#ai-team` |
| 1 | IP-2 | `/submit-for-review` | `task_event` | `#ai-team` |
| 2 | IP-3 | `/create-cr` | `broadcast` | `#ai-team` |
| 2 | IP-3 | `/daily-report` | `broadcast` | `#ai-team` |
| 3 (opt) | IP-4 | `/init-session` | `broadcast` | `#ai-team` |
| 1 | IP-5 | `/switch-project` | `broadcast` | `#ai-team` |

**IP-5 rationale**: Project switches require all active sessions to re-initialize. Slack is the fastest cross-session alert mechanism. This is Phase 1 (not optional) because project switches without real-time notification create split-brain states where different sessions operate on different projects.

### Data Flow

```
Slash Command Execution
        │
        ▼
  Primary Work Done
  (queue write, TASKS.md update, etc.)
        │
        ▼
  Slack Step Invoked
  python hooks/slack_notifier.py <event> <args>
        │
        ├─[SLACK_BOT_TOKEN absent]──→ silent no-op ──→ exit 0
        │
        ├─[slack_sdk missing]───────→ silent no-op ──→ exit 0
        │
        ├─[API call success]────────→ message posted → exit 0
        │
        └─[API call failure]────────→ stderr warning → exit 0
                                         (command continues normally)
        │
        ▼
  Command Confirmation Displayed
```

### Implementation Tasks

| Task | Role | Priority | Description |
|------|------|----------|-------------|
| TASK-001 | DevOp | high | Create Slack App, configure Bot OAuth scopes, create 8 channels |
| TASK-002 | DevOp | medium | Document Slack setup in `docs/slack_setup.md`, configure env vars |
| TASK-003 | Developer | high | Implement `hooks/slack_notifier.py` (CLI + module, graceful degradation) |
| TASK-004 | Developer | high | Inject Phase 1 Slack hooks into 4 slash commands (IP-1, IP-2) |
| TASK-005 | Developer | medium | Inject Phase 2 Slack hooks into 2 slash commands (IP-3) |
| TASK-006 | Integrator | high | Unit tests for `slack_notifier.py` with mocked `slack_sdk` |

**Dependencies**: TASK-003 → {TASK-004, TASK-005, TASK-006}. TASK-001 → TASK-002. TASK-003 can proceed in parallel with TASK-001/002 using mocked token.

---

## Project-Specific Architecture

_Project-specific architecture documentation will be added here as projects are created._
