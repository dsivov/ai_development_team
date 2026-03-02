---
description: View tasks assigned to your role
argument-hint: [--all] [--status=<status>]
---

# Get Tasks

## Arguments
$ARGUMENTS

## Context
- Session state from `hooks/session_state.json`

## Steps

1. Read `hooks/session_state.json` to determine current role and project.
   If no session is initialized, tell the user to run `/init-session` first.

2. Read `TASKS.md` (global task board).

3. If the current project is not `global`, also read `projects/<project>/TASKS.md` if it exists.

4. Parse all task entries. Each task has this format:
   ```
   ### TASK-NNN: <Subject>
   - **Status**: <status>
   - **Priority**: <priority>
   - **Assigned To**: <role>
   - **Project**: <project>
   ...
   ```

5. Filter tasks:
   - By default, show only tasks where "Assigned To" matches the current role
   - If `--all` is in $ARGUMENTS, show all tasks regardless of assignment
   - If `--status=<status>` is in $ARGUMENTS, filter by that status

6. Sort by priority: critical > high > medium > low

7. Display as a formatted table:
   ```
   ═══ Tasks for <role> ═══

   ID        │ Priority │ Status      │ Project    │ Subject
   ──────────┼──────────┼─────────────┼────────────┼─────────────────
   TASK-042  │ high     │ in_progress │ my-webapp  │ Auth endpoint
   TASK-041  │ medium   │ pending     │ my-webapp  │ CSS layout fix

   Total: X tasks (Y pending, Z in_progress)
   ════════════════════════
   ```

8. If no tasks are found, display: "No tasks assigned to <role>. Use /check-queue for new assignments."

9. **Broadcast to Slack** (non-blocking):
   - Summarize task counts from the filtered results: X pending, Y in_progress, Z in review
   - Compose a brief status line listing any `in_progress` task IDs and subjects (or "no active tasks" if none)
   - Run: `python hooks/slack_queue.py broadcast task_status "<role> task board: X pending, Y in_progress, Z in review" "<in_progress: TASK-NNN subject | TASK-MMM subject>" --project=<project>`
   - If delivery fails, continue silently.
