---
description: Submit completed work for review
argument-hint: <task-id>
---

# Submit Work for Review

## Arguments
$ARGUMENTS

## Context
- Session state from `hooks/session_state.json`

## Steps

1. Read `hooks/session_state.json` to confirm role and project.
   If no session is initialized, tell the user to run `/init-session` first.

2. Parse task-id from $ARGUMENTS (format: `TASK-NNN`).

3. Read `TASKS.md` and find the task.

4. Verify:
   - The task is assigned to the current role (or current role is `manager`)
   - The task is currently in `in_progress` status

5. Run `git status --short` and `git diff --stat` to gather a summary of changes.

6. Update the task in `TASKS.md`:
   - Set `**Status**` to `review`
   - Update `**Updated**` timestamp
   - Move to the `## In Review` section

7. Write the updated `TASKS.md`.

8. Prepare a review summary listing:
   - Files modified (from git diff/status)
   - Brief description of the changes made

9. **Notify via Slack queue**:
   - To architect: `python hooks/slack_queue.py post architect <current_role> "Review request: <task-id> — <task subject>" "<review summary with files changed>" --type=review_request --priority=<priority> --project=<project> --task-id=<task-id>`
   - To manager: `python hooks/slack_queue.py post manager <current_role> "<task-id> submitted for review" "<brief notification>" --type=info --priority=low --project=<project> --task-id=<task-id>`
   - Broadcast: `python hooks/slack_queue.py broadcast task_event "Task <task-id>: submitted for review" "Actor: <current_role> | Task: <task subject>" --project=<project>`
   - If delivery fails, warn but continue.

10. Display confirmation:
    ```
    Task <task-id> submitted for review.
    Review request sent to Architect.
    Manager notified.
    ```
