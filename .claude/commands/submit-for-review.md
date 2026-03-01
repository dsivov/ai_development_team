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

9. Send a queue notification to `architect`:
   - Type: `review_request`
   - Priority: matches task priority
   - Subject: `Review request for TASK-NNN: <task subject>`
   - Message: Include the review summary with files changed and description

10. Send a queue notification to `manager`:
    - Type: `info`
    - Priority: `low`
    - Subject: `TASK-NNN submitted for review`
    - Message: Brief notification that the task was submitted

11. **Slack Notification** (non-blocking — failures must not affect this command):
    - Run: `python hooks/slack_notifier.py task_event <task-id> "submitted for review" <current_role> <project>`
    - If `SLACK_BOT_TOKEN` is not set or the call fails, continue silently
    - Do not alter the command's success/failure outcome based on Slack result

12. Display confirmation:
    ```
    Task <task-id> submitted for review.
    Review request sent to Architect.
    Manager notified.
    ```
