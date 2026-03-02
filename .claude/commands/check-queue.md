---
description: Check your incoming message queue
---

# Check Queue

## Context
- Session state from `hooks/session_state.json`

## Steps

1. Read `hooks/session_state.json` to determine current role and project.
   If no session is initialized, tell the user to run `/init-session <role> <project>` first.

2. **Read unread queue items from Slack**:
   - Run: `python hooks/slack_queue.py read <role> --unread-only --limit=50`
   - This fetches messages from `#role-<role>` that have no emoji reactions
   - Parse the JSON output (list of queue items with ts, subject, message, from_role, type, priority, project, task_id, timestamp)

3. Parse the returned items. For each item, extract:
   - Message timestamp (ts) — this is the unique ID
   - From (sender role)
   - Timestamp (ISO-8601)
   - Type
   - Priority
   - Subject
   - Brief message preview

4. Display a summary sorted by priority (critical first, then high, medium, low):
   ```
   ═══ Queue for <role> ═══
   Unread: X items

   [CRITICAL] from <role>: <subject> (<time ago>)
   [HIGH]     from <role>: <subject> (<time ago>)
   [MEDIUM]   from <role>: <subject> (<time ago>)
   [LOW]      from <role>: <subject> (<time ago>)

   Use /get-tasks to see your task list.
   ════════════════════════
   ```

5. If there are unread items, show their full message content.

6. After displaying, acknowledge all unread items:
   For each unread item:
   - Run: `python hooks/slack_queue.py ack <role> <ts>`
   - This adds :eyes: reaction to the message in Slack

7. Display acknowledgment confirmation:
   - If there were unread items: "Acknowledged X items."
   - If no unread items: "No new messages."
