---
description: Stage, test, and commit changes (Integrator only)
argument-hint: [task-id] [commit message]
---

# Commit Work

## Arguments
$ARGUMENTS

## Context
- Session state from `hooks/session_state.json`

## Allowed Roles
- `integrator`

## Steps

1. Read `hooks/session_state.json` to confirm role.
   If role is not `integrator`, DENY and explain only Integrator can commit work.

2. Parse optional task-id and commit message from $ARGUMENTS.

3. Review current state:
   - Run `git status` to see all changes
   - Run `git diff --stat` to see change summary
   - Run `git branch --show-current` to confirm current branch

4. **CRITICAL: Run ALL tests before committing**:
   - Check for test runners in the project:
     - `package.json` with test script → run `npm test`
     - `pytest.ini`, `setup.py`, `setup.cfg`, or `pyproject.toml` with pytest config → run `pytest`
     - `Cargo.toml` → run `cargo test`
     - `go.mod` → run `go test ./...`
     - `Makefile` with test target → run `make test`
   - If tests exist, run them and capture the output
   - **If ANY test fails, STOP immediately. Do NOT commit. Report the failures.**
   - If no tests are found, warn but proceed

5. If all tests pass (or no tests exist):
   - Stage appropriate files with `git add` (review what is being staged)
   - Create commit with a descriptive message:
     - If task-id is provided: `[TASK-NNN] <message>`
     - If no message provided, generate one from the diff summary
   - Push to the remote branch

6. After successful commit:
   - If a task-id was provided, update task status in `TASKS.md` to `testing`
   - **Notify manager via Slack queue**:
     Run: `python hooks/slack_queue.py post manager integrator "Committed: [<task-id>] <commit message>" "Commit: <hash> | Branch: <branch> | Files: <count> changed" --type=info --project=<project> --task-id=<task-id>`
   - **Broadcast**:
     Run: `python hooks/slack_queue.py broadcast task_event "Task <task-id>: committed" "Commit <hash> on <branch> — <files changed> files" --project=<project>`
   - If no task-id was provided, use `N/A` as the task-id
   - If delivery fails, warn but continue.

7. Display commit summary:
   ```
   ═══ Commit Summary ═══
   Branch:  <branch>
   Commit:  <hash>
   Message: <message>
   Files:   <count> changed
   Tests:   ALL PASSED (X passed, Y skipped)
   Push:    pushed to origin/<branch>
   ══════════════════════
   ```
