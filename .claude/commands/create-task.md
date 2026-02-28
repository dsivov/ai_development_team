---
description: Create a new task (Manager and Architect only)
argument-hint: [interactive]
---

# Create New Task

## Arguments
$ARGUMENTS

## Context
- Session state from `hooks/session_state.json`

## Allowed Roles
- `manager`
- `architect`

## Steps

1. Read `hooks/session_state.json` to confirm role.
   If role is not `manager` or `architect`, DENY and explain only Manager and Architect can create tasks.

2. If $ARGUMENTS contains structured info, parse it. Otherwise, ask the user interactively for:
   - **Subject/Title**: Brief description of the task
   - **Description**: Detailed description of what needs to be done
   - **Priority**: `critical`, `high`, `medium`, or `low`
   - **Assigned To**: Which role should work on this (`owner`, `developer`, `integrator`, `devop`, `architect`, `production_engineer`)
   - **Project**: Which project this belongs to (or `global`)
   - **Related CR**: Change request ID (e.g., `CR-001`) or `N/A`

3. Read `TASKS.md` and find the `<!-- NEXT_ID: TASK-NNN -->` comment to get the next task ID.

4. Increment the NEXT_ID comment.

5. Add the new task entry under the `## Pending` section:
   ```markdown
   ### TASK-NNN: <subject>
   - **Status**: pending
   - **Priority**: <priority>
   - **Assigned To**: <role>
   - **Project**: <project>
   - **CR**: <cr-id or N/A>
   - **Created**: <current ISO-8601 UTC timestamp>
   - **Created By**: <current role>
   - **Description**: <description>
   ```

6. Write the updated `TASKS.md`.

7. If the project is not `global` and `projects/<project>/TASKS.md` exists, add the task there too.

8. Send a queue notification to the assigned role:
   - Type: `task_assignment`
   - Priority: matches task priority
   - Subject: `New task: TASK-NNN - <subject>`
   - Message: Include the full task description

9. Display confirmation:
   ```
   Task TASK-NNN created and assigned to <role>.
   Queue notification sent.
   ```
