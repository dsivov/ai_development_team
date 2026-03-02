---
description: Create a new Change Request (Manager only)
argument-hint: [interactive]
---

# Create Change Request

## Arguments
$ARGUMENTS

## Context
- Session state from `hooks/session_state.json`

## Allowed Roles
- `manager`

## Steps

1. Read `hooks/session_state.json` to confirm role.
   If role is not `manager`, DENY and explain only Manager can create Change Requests.

2. If $ARGUMENTS contains structured info, parse it. Otherwise, ask the user interactively for:
   - **Title**: Brief title for the change request
   - **Description**: What needs to change and why
   - **Requirements**: Specific requirements (as a list)
   - **Priority**: `critical`, `high`, `medium`, or `low`
   - **Target Project**: Which project this belongs to
   - **Scope**: `small`, `medium`, or `large` (estimated effort)

3. Read `CHANGEREQUESTS.md` and find the `<!-- NEXT_ID: CR-NNN -->` comment to get the next CR ID.

4. Increment the NEXT_ID comment.

5. Add the new CR entry under the `## Open` section:
   ```markdown
   ## CR-NNN: <title>
   - **Status**: open
   - **Priority**: <priority>
   - **Project**: <project>
   - **Scope**: <scope>
   - **Created**: <current ISO-8601 UTC timestamp>
   - **Created By**: manager
   - **Description**: <description>
   - **Requirements**:
     - <requirement 1>
     - <requirement 2>
     - ...
   ```

6. Write the updated `CHANGEREQUESTS.md`.

7. **Notify via Slack queue**:
   - To architect: `python hooks/slack_queue.py post architect manager "New CR: CR-NNN - <title>" "<description and requirements>" --type=task_assignment --priority=<priority> --project=<project>`
   - Broadcast: `python hooks/slack_queue.py broadcast cr_created "CR-NNN: <title>" "<description summary>" --project=<project>`
   - If delivery fails, warn but continue.

8. Display confirmation:
   ```
   Change Request CR-NNN created.
   Notification sent to Architect for design.
   ```
