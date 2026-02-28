# Work Queue System

Each team role has a dedicated queue file for incoming messages and task notifications.

## Queue Files
- `manager.queue.md` - Manager's inbox
- `architect.queue.md` - Architect's inbox
- `developer.queue.md` - Developer's inbox
- `integrator.queue.md` - Integrator's inbox
- `devop.queue.md` - DevOp's inbox
- `production_engineer.queue.md` - Production Engineer's inbox

## Queue Item Format

```markdown
### [Q-YYYYMMDD-NNN] Subject
- **From**: <sender_role>
- **Timestamp**: <ISO-8601>
- **Type**: <item_type>
- **Priority**: critical | high | medium | low
- **Status**: unread | acknowledged | completed
- **Project**: <project_name>
- **Task ID**: <TASK-NNN> (if applicable)
- **Subject**: <brief subject>
- **Message**:
  <message body>
```

## Item Types
| Type | Description |
|------|-------------|
| `task_assignment` | New task to work on |
| `status_request` | Request for status update |
| `review_request` | Request to review something |
| `approval_request` | Request for approval |
| `merge_request` | Request to merge branch |
| `commit_request` | Request to commit changes |
| `info` | General information |
| `blocker` | Something is blocked |
| `priority_change` | Task priority has changed |

## Usage
- Use `/send-message <role> <message>` to add items to a role's queue
- Use `/check-queue` to read your own queue
- Items should be marked as `acknowledged` after reading
- Items should be marked as `completed` after action is taken
