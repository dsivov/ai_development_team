---
description: Check your incoming message queue
---

# Check Queue

## Context
- Session state from `hooks/session_state.json`

## Steps

1. Read `hooks/session_state.json` to determine current role and project.
   If no session is initialized, tell the user to run `/init-session <role> <project>` first.

2. Read the role's queue file at `queue/<role>.queue.md`.

3. Parse all items in the "## Pending Items" section. For each item, extract:
   - Queue ID (e.g., `Q-20260228-001`)
   - From (sender role)
   - Timestamp
   - Type
   - Priority
   - Status (unread / acknowledged)
   - Subject
   - Brief message preview

4. Display a summary sorted by priority (critical first, then high, medium, low):
   ```
   ═══ Queue for <role> ═══
   Unread: X items

   [CRITICAL] Q-YYYYMMDD-NNN from <role>: <subject> (<time ago>)
   [HIGH]     Q-YYYYMMDD-NNN from <role>: <subject> (<time ago>)
   [MEDIUM]   Q-YYYYMMDD-NNN from <role>: <subject> (<time ago>)
   [LOW]      Q-YYYYMMDD-NNN from <role>: <subject> (<time ago>)

   Use /get-tasks to see your task list.
   ════════════════════════
   ```

5. If there are unread items, show their full message content.

6. After displaying, mark all previously `unread` items as `acknowledged` by updating their status in the queue file. Update the `LAST_UPDATED` and `UNREAD_COUNT` comments.
