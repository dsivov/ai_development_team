---
description: Update the status of a task
argument-hint: <task-id> <status>
---

# Update Task Status

## Arguments
$ARGUMENTS

## Context
- Session state from `hooks/session_state.json`

## Valid Statuses
- `pending`
- `in_progress`
- `review`
- `testing`
- `blocked`

## Restricted Statuses (role-specific)
- `approved` - Only `manager` can set this (use `/approve-task` instead)
- `done` - Only `manager` can set this

## Steps

1. Read `hooks/session_state.json` to confirm role and project.
   If no session is initialized, tell the user to run `/init-session` first.

2. Parse task-id and new status from $ARGUMENTS.
   - task-id format: `TASK-NNN`
   - status must be one of the valid statuses above

3. **Restriction checks**:
   - If new status is `approved` or `done` and current role is NOT `manager`, DENY the update and explain that only Manager can approve/complete tasks.
   - If current role is not `manager`, verify the task is assigned to the current role.

4. Read `TASKS.md` and find the task matching the task-id.
   Also check `projects/<project>/TASKS.md` if it exists.

5. Update the task:
   - Change the `**Status**` field to the new status
   - Add/update `**Updated**` field with current timestamp
   - Move the task to the appropriate section header in TASKS.md

6. Write the updated file.

7. **Automatic Slack queue notifications**:
   - If status changed to `review`:
     Run: `python hooks/slack_queue.py post architect <current_role> "Review request: <task-id> — <task subject>" "<task description and changes summary>" --type=review_request --priority=<priority> --project=<project> --task-id=<task-id>`
   - If status changed to `testing`:
     Run: `python hooks/slack_queue.py post integrator <current_role> "Testing request: <task-id> — <task subject>" "<task description>" --type=commit_request --priority=<priority> --project=<project> --task-id=<task-id>`
   - If status changed to `blocked`:
     Run: `python hooks/slack_queue.py post manager <current_role> "BLOCKER: <task-id> — <task subject>" "<blocker details>" --type=blocker --priority=high --project=<project> --task-id=<task-id>`
   - Additionally, broadcast the status change:
     Run: `python hooks/slack_queue.py broadcast task_event "Task <task-id>: <new_status>" "Actor: <current_role> | Task: <task subject>" --project=<project>`
   - If delivery fails, warn but continue.

8. Display confirmation:
   ```
   Task <task-id> updated: <old_status> → <new_status>
   ```
