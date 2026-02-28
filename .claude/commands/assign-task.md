---
description: Assign a task to a team member (Manager only)
argument-hint: <task-id> <role>
---

# Assign Task

## Arguments
$ARGUMENTS

## Context
- Session state from `hooks/session_state.json`

## Allowed Roles
- `manager`

## Valid Target Roles
- `owner`
- `architect`
- `developer`
- `integrator`
- `devop`
- `production_engineer`

## Steps

1. Read `hooks/session_state.json` to confirm role.
   If role is not `manager`, DENY and explain only Manager can assign tasks.

2. Parse task-id and target role from $ARGUMENTS.
   - task-id format: `TASK-NNN`
   - target role must be one of the valid target roles

3. Read `TASKS.md` and find the task matching the task-id.

4. Update the task's `**Assigned To**` field to the new role.
   Add/update the `**Updated**` field with the current timestamp.

5. Write the updated `TASKS.md`.

6. If the task also exists in `projects/<project>/TASKS.md`, update it there too.

7. Send a queue notification to the assigned role:
   - Type: `task_assignment`
   - Priority: matches task priority
   - Subject: `Task TASK-NNN assigned to you`
   - Message: Include the full task details (subject, description, priority, project, related CR)

8. Display confirmation:
   ```
   Task <task-id> assigned to <role>.
   Queue notification sent.
   ```
