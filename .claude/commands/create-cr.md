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

7. Send a queue notification to `architect`:
   - Type: `task_assignment`
   - Priority: matches CR priority
   - Subject: `New CR: CR-NNN - <title>`
   - Message: Include the full CR description and requirements, and ask the Architect to design the architecture and create implementation tasks.

8. **Slack Notification** (non-blocking — failures must not affect this command):
   - Run: `python hooks/slack_notifier.py broadcast cr_created "CR-NNN: <title>" "<description summary>"`
   - If `SLACK_BOT_TOKEN` is not set or the call fails, continue silently
   - Do not alter the command's success/failure outcome based on Slack result

9. Display confirmation:
   ```
   Change Request CR-NNN created.
   Notification sent to Architect for design.
   ```
