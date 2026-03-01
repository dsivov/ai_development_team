---
description: Approve a completed task (Manager only)
argument-hint: <task-id>
---

# Approve Task

## Arguments
$ARGUMENTS

## Context
- Session state from `hooks/session_state.json`

## Allowed Roles
- `manager`

## Steps

1. Read `hooks/session_state.json` to confirm role.
   If role is not `manager`, DENY and explain only Manager can approve tasks.

2. Parse task-id from $ARGUMENTS (format: `TASK-NNN`).

3. Read `TASKS.md` and find the task.

4. Verify the task is in `review` or `testing` status.
   If not, warn: "Task <task-id> is currently '<status>'. Only tasks in 'review' or 'testing' can be approved."

5. Update the task:
   - Set `**Status**` to `approved`
   - Add `**Approved**: <current timestamp>`
   - Add `**Approved By**: manager`
   - Update `**Updated**` timestamp
   - Move the task to the `## Approved` section

6. Write the updated `TASKS.md`.

7. Send queue notifications:
   - To the role listed in "Assigned To": type `info`, message "Your task TASK-NNN has been approved by Manager."
   - To `integrator`: type `commit_request`, message "Task TASK-NNN approved. Please test and commit the changes."

8. **Slack Notification** (non-blocking — failures must not affect this command):
   - Run: `python hooks/slack_notifier.py task_event <task-id> approved manager <project>`
   - If `SLACK_BOT_TOKEN` is not set or the call fails, continue silently
   - Do not alter the command's success/failure outcome based on Slack result

9. Display confirmation:
   ```
   Task <task-id> approved.
   Notifications sent to <assigned_role> and integrator.
   ```
