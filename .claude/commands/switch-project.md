---
description: Switch to a different project (Owner only)
argument-hint: <project-name> | --list | --status
---

# Switch Project

## Arguments
$ARGUMENTS

## Context
- Session state from `hooks/session_state.json`

## Allowed Roles
- `owner`

## Steps

1. **Verify Role**: Read `hooks/session_state.json` to confirm role.
   If role is not `owner`, DENY and explain only Owner can switch projects.

2. **Parse Arguments**:
   - If `--list`: skip to step 11 (list available projects)
   - If `--status`: skip to step 12 (show current project status)
   - Otherwise: the argument is the target project name

3. **Validate Target Project Name**:
   - Must be alphanumeric with hyphens or underscores only (no spaces, no special characters)
   - Must not be `_template` or `global`
   - If same as current project (from session state), inform user "Already on project '<name>'" and stop

4. **Save Current Project State**:
   a. Get the current project name from `hooks/session_state.json`
   b. Run `git status --porcelain` to check for uncommitted changes
   c. If there ARE uncommitted changes:
      - Run `git add -A` to stage everything
      - Run `git commit -m "Project snapshot: <current-project> (auto-save before switch)"`
   d. Create or update the project snapshot branch:
      - Run `git branch -f project/<current-project>` to point the branch at current HEAD
   e. Display: "Saved project '<current-project>' to branch project/<current-project>"

5. **Check if Target Project Exists**:
   - Run `git branch --list "project/<target-project>"`
   - If the branch exists → go to step 6 (Restore Existing Project)
   - If the branch does NOT exist → go to step 7 (Create New Project)

6. **Restore Existing Project** (target branch exists):
   a. Run `git checkout project/<target-project>` to switch to the saved project state
   b. Run `git checkout -B development` to update development branch to this state
   c. Update `hooks/session_state.json`: set `"project": "<target-project>"`, keep current role and session_start, keep `"initialized": true`
   d. Go to step 8

7. **Create New Project** (target branch does NOT exist):
   a. Stay on current branch (development)
   b. **Remove old project directory** (if different from current):
      - Run `rm -rf projects/<current-project>` — this data is safe on `project/<current-project>` branch
   c. **Scaffold new project from template**:
      - Run `cp -r projects/_template projects/<target-project>`
      - In all files under `projects/<target-project>/`, replace `<project_name>` with the actual project name
      - In all files under `projects/<target-project>/`, replace `<date>` with the current ISO-8601 UTC date
   d. **Reset root-level project files**:
      - Overwrite `TASKS.md` with a clean task board:
        ```
        # Task Board

        <!-- LAST_UPDATED: <current-timestamp> -->
        <!-- NEXT_ID: TASK-001 -->

        ## Pending
        <!-- No pending tasks -->

        ## In Progress
        <!-- No tasks in progress -->

        ## In Review
        <!-- No tasks in review -->

        ## Testing
        <!-- No tasks in testing -->

        ## Approved
        <!-- No approved tasks -->

        ## Done
        <!-- No completed tasks -->

        ## Blocked
        <!-- No blocked tasks -->
        ```
      - Overwrite `CHANGEREQUESTS.md` with a clean CR board:
        ```
        # Change Requests

        <!-- LAST_UPDATED: <current-timestamp> -->
        <!-- NEXT_ID: CR-001 -->

        ## Open
        <!-- No open change requests -->

        ## In Progress
        <!-- No change requests in progress -->

        ## Completed
        <!-- No completed change requests -->

        ## Closed
        <!-- No closed change requests -->
        ```
      - Overwrite `CHANGELOG.md` with a clean changelog:
        ```
        # Changelog

        All notable changes to this project will be documented in this file.

        ## [Unreleased]

        ### Added
        ### Changed
        ### Fixed
        ### Removed
        ```
   e. **Reset ALL queue files** to empty state. For each role queue (`queue/<role>.queue.md`), overwrite with:
      ```
      # <Role> Work Queue

      <!-- QUEUE_VERSION: 1.0 -->
      <!-- LAST_UPDATED: <current-timestamp> -->
      <!-- UNREAD_COUNT: 0 -->

      ## Pending Items
      <!-- No pending items -->

      ## Acknowledged Items
      <!-- No acknowledged items -->

      ## Completed Items
      <!-- No completed items -->
      ```
      Do this for all 7 roles: owner, manager, architect, developer, integrator, devop, production_engineer
   f. **Update session state**: Write `hooks/session_state.json` with `"project": "<target-project>"`, keep current role and session_start, keep `"initialized": true`
   g. **Commit the new project**:
      - `git add -A`
      - `git commit -m "Initialize project: <target-project>"`
   h. **Create the project branch**: `git branch -f project/<target-project>`
   i. Go to step 8

8. **Post-Switch Summary**:
   Display:
   ```
   ══════════════════════════════════════
    Project Switch Complete
   ══════════════════════════════════════
    From:    <old-project>
    To:      <target-project>
    Branch:  development
    Status:  RESTORED | CREATED
   ──────────────────────────────────────
    Project dir: projects/<target-project>/
   ──────────────────────────────────────
    IMPORTANT: All team sessions must
    re-initialize with:
    /init-session <role> <target-project>
   ══════════════════════════════════════
   ```

9. **Notify All Roles**:
   Send a queue notification to EACH of the following roles: `manager`, `architect`, `developer`, `integrator`, `devop`, `production_engineer`.
   For each, add an entry to their `queue/<role>.queue.md` file:
   - Generate queue item ID: `Q-YYYYMMDD-NNN` (find highest existing ID for today, increment)
   - Entry format:
     ```markdown
     ### [Q-YYYYMMDD-NNN] Project switched to <target-project>
     - **From**: owner
     - **Timestamp**: <current ISO-8601 UTC timestamp>
     - **Type**: info
     - **Priority**: critical
     - **Status**: unread
     - **Project**: <target-project>
     - **Subject**: Project switched to <target-project>
     - **Message**:
       The Owner has switched the team to project '<target-project>'.
       All sessions must re-initialize: /init-session <your-role> <target-project>
       Previous project '<old-project>' is saved and can be restored.

     ---
     ```
   - Insert at TOP of "## Pending Items" section
   - Increment `UNREAD_COUNT` by 1
   - Update `LAST_UPDATED` timestamp

10. **Slack Notification** (non-blocking — failures must not affect this command):
    - Run: `python hooks/slack_notifier.py broadcast project_switch "Project switched to <target-project>" "All sessions must re-initialize: /init-session <role> <target-project>"`
    - If `SLACK_BOT_TOKEN` is not set or the call fails, continue silently
    - Do not alter the command's success/failure outcome based on Slack result

11. **List Available Projects** (--list mode):
    a. Run `git branch --list "project/*"` to find all project snapshot branches
    b. Read current project from `hooks/session_state.json`
    c. Display:
       ```
       ═══ Available Projects ═══

       * <current-project> (active)
         <project-2>
         <project-3>

       Switch with: /switch-project <name>
       ══════════════════════════
       ```
    d. If no project branches exist, display: "No saved projects. Current project: <current>. Use /switch-project <name> to switch."

12. **Show Current Project Status** (--status mode):
    a. Read `hooks/session_state.json` for current project
    b. Run `git branch --show-current` for current branch
    c. Run `git status --porcelain | wc -l` for uncommitted change count
    d. Read `projects/<project>/TASKS.md` if it exists — count tasks by status
    e. Read `projects/<project>/CHANGEREQUESTS.md` if it exists — count CRs
    f. Display:
       ```
       ═══ Project Status ═══
        Project:   <name>
        Branch:    <branch>
        Changes:   X uncommitted files
        Tasks:     X pending, Y in_progress, Z in review
        CRs:       X open, Y in progress
       ══════════════════════
       ```