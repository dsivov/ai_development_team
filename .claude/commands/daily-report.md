---
description: Generate a daily status report (Manager only)
---

# Daily Report

## Context
- Session state from `hooks/session_state.json`

## Allowed Roles
- `manager`

## Steps

1. Read `hooks/session_state.json` to confirm role.
   If role is not `manager`, DENY and explain only Manager can generate daily reports.

2. Gather data from all sources:
   a. Read `TASKS.md` — count tasks by status and by assigned role
   b. Read `CHANGEREQUESTS.md` — count CRs by status
   c. Run `git log --since="24 hours ago" --oneline` for today's commits
   d. For Slack message activity: note "See Slack channel histories for detailed message activity"

3. Generate the report file at `reports/DAILY_REPORT_<YYYYMMDD>.md`:

   ```markdown
   # Daily Report - <YYYY-MM-DD>

   ## Summary
   - Active Change Requests: X (Y open, Z in progress)
   - Total Tasks: X
     - Pending: X
     - In Progress: X
     - In Review: X
     - Testing: X
     - Approved: X
     - Done: X
     - Blocked: X
   - Commits Today: X
   - Queue: Slack-based (see #ai-team and #role-* channels for activity)

   ## Task Status by Role
   | Role | Pending | In Progress | Review | Done | Blocked |
   |------|---------|-------------|--------|------|---------|
   | Architect | ... | ... | ... | ... | ... |
   | Developer | ... | ... | ... | ... | ... |
   | Integrator | ... | ... | ... | ... | ... |
   | DevOp | ... | ... | ... | ... | ... |
   | Prod Eng | ... | ... | ... | ... | ... |

   ## Active Change Requests
   - CR-NNN: <title> — <status> (<priority>)

   ## Today's Commits
   - <hash> <message>

   ## Blockers
   - <any blocked tasks and their reasons>

   ## Priorities for Next Session
   - <suggested priorities>
   ```

4. Write the report file.

5. **Broadcast to Slack**:
   - Run: `python hooks/slack_queue.py broadcast daily_report "Daily Report <YYYY-MM-DD>" "<summary: X tasks, Y CRs, Z commits>" --project=<project>`
   - If delivery fails, warn but continue.

6. Display a summary of the report to the user.
