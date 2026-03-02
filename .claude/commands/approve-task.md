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

7. **Notify via Slack queue**:
   - To assigned role: `python hooks/slack_queue.py post <assigned_role> manager "Task <task-id> approved" "Your task <task-id> (<task subject>) has been approved by Manager." --type=info --priority=medium --project=<project> --task-id=<task-id>`
   - To integrator: `python hooks/slack_queue.py post integrator manager "Task <task-id> approved — please test and commit" "Task <task-id> (<task subject>) has been approved. Please test and commit the changes." --type=commit_request --priority=<priority> --project=<project> --task-id=<task-id>`
   - Broadcast: `python hooks/slack_queue.py broadcast task_event "Task <task-id>: approved" "Approved by Manager | Task: <task subject>" --project=<project>`
   - If delivery fails, warn but continue.

8. Display confirmation:
   ```
   Task <task-id> approved.
   Notifications sent to <assigned_role> and integrator.
   ```
