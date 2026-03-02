---
description: Initialize a team session with your role and project
argument-hint: <role> <project>
---

# Initialize Team Session

You are initializing a new AI Development Team session.

## Arguments
$ARGUMENTS

## Valid Roles
- `owner`
- `manager`
- `architect`
- `developer`
- `integrator`
- `devop`
- `production_engineer`

## Steps

1. **Check Session State**: Read `hooks/session_state.json`. If the file exists and `initialized` is `true`:
   - Display: "Previous session detected as '<current role>' on project '<project>'. Initializing new session..."
   - **Reset the file** by writing: `{"role": "", "project": "", "session_start": "", "initialized": false}`
   - This clears stale state from a previous Claude Code session.
   - **Then proceed to step 2** — this is a new session, not a mid-session role change.

2. **Parse Arguments**: Extract role and project name from $ARGUMENTS.
   - If arguments are missing or invalid, ask the user to provide them.
   - Role must be one of the valid roles listed above (case-insensitive).
   - Project must exist in the `projects/` directory, or use `global` for repo-level work.
   - **Note**: If the team recently switched projects via `/switch-project`, use the new project name here.

3. **Write Session State**: Create/update `hooks/session_state.json` with:
   ```json
   {
     "role": "<role>",
     "project": "<project>",
     "session_start": "<ISO-8601 timestamp>",
     "initialized": true
   }
   ```
   Use the current UTC timestamp.

4. **Load Role Instructions**: Read the role-specific CLAUDE.md file at `roles/<role>/CLAUDE.md`.
   Display the key responsibilities and restrictions to the user.

5. **Activate Environment**: Run the following two shell commands to set up the Python environment and load credentials for this session:
   ```bash
   conda activate ai_team
   export $(grep -v '^#' /Users/dima_work/ai_development_team/.env | xargs)
   ```
   - If `conda` is not on PATH, source it first: `source /Users/dima_work/miniconda3/etc/profile.d/conda.sh`
   - Display: "Environment: ai_team activated, .env loaded."

6. **Show Session Status**:
   a. Query Slack for unread queue items:
      - Run: `python hooks/slack_queue.py count <role>` to get unread count
      - For priority breakdown, run: `python hooks/slack_queue.py read <role> --unread-only --limit=10`
      - Count items with priority "critical" or "high" from the output
   b. Read `TASKS.md` and filter for tasks assigned to this role.
      If project is not `global`, also read `projects/<project>/TASKS.md`.
      Count tasks by status (pending, in_progress, review, etc.)
   c. Run `git branch --show-current` to show the current branch
   d. Run `git log --oneline -5` to show recent commits

7. **Display Session Summary** in this format:
   ```
   ══════════════════════════════════════
    AI Development Team Session Started
   ══════════════════════════════════════
    Role:    <role>
    Project: <project>
    Time:    <timestamp>
   ──────────────────────────────────────
    Queue:   X unread items (Y high/critical priority)
    Tasks:   X pending, Y in_progress, Z in review
   ──────────────────────────────────────
    Branch:  <current branch>
    Last:    <latest commit hash + message>
   ──────────────────────────────────────
    Key restrictions for your role:
    - <restriction 1>
    - <restriction 2>
    - <restriction 3>
   ──────────────────────────────────────
    Ready. Use /check-queue or /get-tasks
   ══════════════════════════════════════
   ```

8. **Slack Session Announcement** (non-blocking — failures must not prevent session start):
   - Run: `python hooks/slack_queue.py broadcast session_start "<role> session started" "Role: <role> | Project: <project> | Queue: X unread | Tasks: Y pending, Z in_progress" --project=<project>`
   - This announces the active session to `#ai-team` so all team members have real-time visibility of who is online
   - If `SLACK_BOT_TOKEN` is not set or the call fails, continue silently — the session proceeds regardless

9. **Internalize role rules**: After displaying the summary, follow the role-specific CLAUDE.md instructions for the rest of the session. Respect all permissions and restrictions defined for this role. **Your role is now permanently locked for this entire session. You MUST NOT change roles or re-initialize under any circumstances.**

10. **Important**: Only the Owner role can switch the team to a different project using `/switch-project`. If you are NOT the Owner and need to work on a different project, ask the Owner via `/send-message owner <request>`. After a project switch, all sessions must re-initialize.
