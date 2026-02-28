---
description: Run all tests for the current project
argument-hint: [project]
---

# Run Tests

## Arguments
$ARGUMENTS

## Context
- Session state from `hooks/session_state.json`

## Steps

1. Read `hooks/session_state.json` for current role and project.
   If a project is specified in $ARGUMENTS, use that instead.

2. Determine the project directory:
   - If project is `global`, use repo root
   - Otherwise, use `projects/<project>/`

3. Detect the test runner by checking for:
   - `package.json` with `"test"` script → `npm test`
   - `pytest.ini`, `setup.cfg`, or `pyproject.toml` with pytest → `pytest`
   - `Cargo.toml` → `cargo test`
   - `go.mod` → `go test ./...`
   - `Makefile` with `test` target → `make test`

4. If no test runner is detected:
   - Check for test files in `tests/` directory
   - If test files exist but no runner config, suggest how to set one up
   - If no test files exist, report "No tests found for this project"

5. Run the detected test suite and capture all output.

6. Parse test results for pass/fail/skip counts.

7. Display results:
   ```
   ═══ Test Results ═══
   Runner:  <test runner>
   Project: <project>
   ────────────────────
   Passed:  X
   Failed:  Y
   Skipped: Z
   ────────────────────
   Status:  ALL PASSED ✓
            (or: X FAILURES ✗)
   ════════════════════
   ```

8. If there are failures, display the failure details so they can be investigated.
