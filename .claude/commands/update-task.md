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

7. **Automatic notifications**:
   - If status changed to `review`: send a queue message to `architect` with type `review_request`
   - If status changed to `testing`: send a queue message to `integrator` with type `commit_request`
   - If status changed to `blocked`: send a queue message to `manager` with type `blocker`

8. **Slack Notification** (non-blocking — failures must not affect this command):
   - Run: `python hooks/slack_notifier.py task_event <task-id> <new_status> <current_role> <project>`
   - If `SLACK_BOT_TOKEN` is not set or the call fails, continue silently
   - Do not alter the command's success/failure outcome based on Slack result

9. Display confirmation:
   ```
   Task <task-id> updated: <old_status> → <new_status>
   ```
