---
description: Send a message to another team member via the queue
argument-hint: <role> <message>
---

# Send Message

## Arguments
$ARGUMENTS

## Context
- Session state from `hooks/session_state.json`

## Valid Target Roles
- `owner`
- `manager`
- `architect`
- `developer`
- `integrator`
- `devop`
- `production_engineer`

## Steps

1. Read `hooks/session_state.json` for sender role and project.
   If no session is initialized, tell the user to run `/init-session` first.

2. Parse target role and message from $ARGUMENTS.
   - First word is the target role
   - Everything after is the message
   - If either is missing, ask the user to provide them

3. Validate the target role is one of the valid roles listed above.

4. Generate a queue item ID in format `Q-YYYYMMDD-NNN`:
   - Read the target role's queue file at `queue/<target_role>.queue.md`
   - Find the highest existing ID for today's date
   - Increment NNN by 1 (start at 001 if none exist for today)

5. Create the new queue item entry:
   ```markdown
   ### [Q-YYYYMMDD-NNN] Message from <sender_role>
   - **From**: <sender_role>
   - **Timestamp**: <current ISO-8601 UTC timestamp>
   - **Type**: info
   - **Priority**: medium
   - **Status**: unread
   - **Project**: <current project from session state>
   - **Subject**: Message from <sender_role>
   - **Message**:
     <message text>

   ---
   ```

6. Insert the new item at the TOP of the "## Pending Items" section in `queue/<target_role>.queue.md`.

7. Update the `<!-- UNREAD_COUNT: N -->` comment by incrementing by 1.
   Update the `<!-- LAST_UPDATED: ... -->` comment with the current timestamp.

8. **Slack Notification** (non-blocking — failures must not affect this command):
   - Run: `python hooks/slack_notifier.py role_message <sender_role> <target_role> "Message from <sender_role>" "<message>"`
   - If `SLACK_BOT_TOKEN` is not set or the call fails, continue silently
   - Do not alter the command's success/failure outcome based on Slack result

9. Display confirmation: `Message sent to <target_role>.`
