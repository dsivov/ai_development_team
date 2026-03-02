---
description: Merge a branch into master (Production Engineer only)
argument-hint: <source-branch>
---

# Merge to Master

## Arguments
$ARGUMENTS

## Context
- Session state from `hooks/session_state.json`

## Allowed Roles
- `production_engineer`

## Steps

1. Read `hooks/session_state.json` to confirm role.
   If role is not `production_engineer`, DENY and explain only Production Engineer can merge to master.

2. Parse source branch from $ARGUMENTS (typically `development`).

3. **Pre-merge validation**:
   a. Run `git fetch origin` to ensure we have latest
   b. Run `git checkout <source-branch>` and `git pull`
   c. Run full test suite (same detection logic as /commit-work):
      - If ANY test fails → **ABORT the merge**. Report failures.
   d. Run `git diff main..<source-branch> --stat` to list all changed files
   e. Run `git log main..<source-branch> --oneline` to list all commits
   f. Check if `CHANGELOG.md` was updated (should appear in the diff)

4. **Risk Analysis**:
   - Count total files changed and lines added/removed
   - Identify high-risk changes:
     - Database/migration files → HIGH
     - Authentication/authorization code → HIGH
     - API endpoint changes → MEDIUM-HIGH
     - Infrastructure/deployment changes → MEDIUM
     - Configuration changes → MEDIUM
     - Documentation only → LOW
     - Test additions only → LOW
   - Assign overall risk level: `LOW`, `MEDIUM`, `HIGH`, or `CRITICAL`

5. **Display Pre-Merge Report**:
   ```
   ═══════════════════════════════════
    Pre-Merge Report
   ═══════════════════════════════════
    Source:     <source-branch>
    Target:     main
    Commits:    X
    Files:      Y changed (+Z/-W lines)
    Tests:      ALL PASSED / X FAILURES
    Changelog:  Updated / MISSING
    Risk Level: <level>
   ─────────────────────────────────
    Changes:
    - <file1>: <description>
    - <file2>: <description>
   ─────────────────────────────────
    Risk Factors:
    - <risk1>
    - <risk2>
   ═══════════════════════════════════
   ```

6. If risk is `CRITICAL`, warn prominently and ask for explicit confirmation before proceeding.

7. **ABORT conditions** (do not merge if any are true):
   - Any test failure
   - CHANGELOG.md not updated
   - CRITICAL risk without explicit user confirmation

8. If all checks pass:
   - `git checkout main`
   - `git merge <source-branch> --no-ff -m "Merge <source-branch> into main"`
   - `git push origin main`

9. After successful merge:
   - **Notify all roles via Slack queue**:
     For each role in [manager, architect, developer, integrator, devop, production_engineer]:
     Run: `python hooks/slack_queue.py post <role> production_engineer "Merged <source-branch> into main" "Risk: <level> | Commits: <count> | Summary: <changes>" --type=info --priority=high --project=<project>`
   - **Broadcast**:
     Run: `python hooks/slack_queue.py broadcast merge_to_main "Merged <source-branch> into main" "Risk: <level> | Commits: <count> | Files: <Y changed>" --project=<project>`
   - Generate a merge report at `reports/MERGE_REPORT_<YYYYMMDD>.md`
   - If any delivery fails, warn but continue with remaining notifications.

10. Display merge result:
    ```
    ═══ Merge Complete ═══
    <source-branch> → main
    Status: SUCCESS
    ══════════════════════
    ```
