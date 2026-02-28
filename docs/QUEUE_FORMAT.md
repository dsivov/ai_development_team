# Queue File Format Specification

## File Structure

Each queue file follows this structure:

```markdown
# <Role> Work Queue

<!-- QUEUE_VERSION: 1.0 -->
<!-- LAST_UPDATED: <ISO-8601 timestamp> -->
<!-- UNREAD_COUNT: <number> -->

## Pending Items

<queue items here>

## Acknowledged Items

<acknowledged items here>

## Completed Items

<completed items here>
```

## Queue Item Format

```markdown
### [Q-YYYYMMDD-NNN] <Subject>
- **From**: <sender_role>
- **Timestamp**: <ISO-8601 UTC>
- **Type**: <item_type>
- **Priority**: <priority_level>
- **Status**: <unread|acknowledged|completed>
- **Project**: <project_name>
- **Task ID**: <TASK-NNN> (optional, if related to a task)
- **Subject**: <brief subject line>
- **Message**:
  <message body, indented with 2 spaces>

---
```

## Field Descriptions

### Queue Item ID
- Format: `Q-YYYYMMDD-NNN`
- Date is UTC date when the item was created
- NNN is a sequential number starting at 001 for each day
- Example: `Q-20260228-003` (third item on Feb 28, 2026)

### Item Types
| Type | When to Use |
|------|-------------|
| `task_assignment` | Assigning a new task to a role |
| `status_request` | Requesting a status update |
| `review_request` | Requesting code/design review |
| `approval_request` | Requesting task approval |
| `merge_request` | Requesting a branch merge |
| `commit_request` | Requesting code commit |
| `info` | General information or notification |
| `blocker` | Reporting a blocker |
| `priority_change` | Notifying about priority change |

### Priority Levels
- `critical` — Immediate attention required
- `high` — Handle as soon as possible
- `medium` — Normal priority (default)
- `low` — Handle when convenient

### Status Flow
1. `unread` — Item just arrived, not yet seen
2. `acknowledged` — Item has been read by the recipient
3. `completed` — Action has been taken on the item

## Metadata Comments

The metadata comments at the top of the file are used for quick parsing:

- `QUEUE_VERSION` — Format version (currently 1.0)
- `LAST_UPDATED` — When the file was last modified
- `UNREAD_COUNT` — Number of items with `Status: unread`

These should be updated whenever the queue file is modified.

## Section Rules

- **Pending Items**: Contains `unread` and `acknowledged` items that still need action
- **Acknowledged Items**: Items that have been read but action is still pending
- **Completed Items**: Items where the requested action has been taken

When an item changes status:
- `unread → acknowledged`: Keep in Pending Items, update status field
- `acknowledged → completed`: Move to Completed Items section
