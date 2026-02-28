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
   - Send a queue notification to `manager`:
     - Type: `info`
     - Subject: `Committed: [TASK-NNN] <commit message>`
     - Message: Include commit hash, branch, files changed

7. Display commit summary:
   ```
   ═══ Commit Summary ═══
   Branch:  <branch>
   Commit:  <hash>
   Message: <message>
   Files:   <count> changed
   Tests:   ALL PASSED (X passed, Y skipped)
   Push:    ✓ pushed to origin/<branch>
   ══════════════════════
   ```
