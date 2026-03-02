# Team Workflow

## End-to-End Feature Workflow

```
┌─────────┐     ┌───────────┐     ┌───────────┐     ┌───────────┐
│ Manager │────▶│ Architect │────▶│ Developer │────▶│ Architect │
│ CR      │     │ Design    │     │ Implement │     │ Review    │
└─────────┘     └───────────┘     └───────────┘     └───────────┘
                                                           │
┌──────────────┐     ┌────────────┐     ┌─────────┐       │
│ Prod Engineer│◀────│ Integrator │◀────│ Manager │◀──────┘
│ Merge→main   │     │ Test+Commit│     │ Approve │
└──────────────┘     └────────────┘     └─────────┘
```

## Step-by-Step

### 1. Manager Creates Change Request
- `/create-cr` to define what needs to change
- CR is added to CHANGEREQUESTS.md
- Architect is notified via queue

### 2. Architect Designs Solution
- Reviews the CR requirements
- Updates ARCHITECTURE.md with design
- Creates technical tasks: `/create-task`
- Tasks assigned to Developer and Integrator

### 3. Developer Implements
- `/check-queue` to get task assignments
- `/update-task TASK-NNN in_progress`
- Writes code in `projects/<project>/src/`
- `/submit-for-review TASK-NNN` when done

### 4. Architect Reviews
- Reviews code changes against architecture
- Uses task-reviewer agent for detailed analysis
- Sends feedback via queue or approves

### 5. Manager Approves
- `/approve-task TASK-NNN`
- Integrator is notified to commit

### 6. Integrator Tests and Commits
- `/run-tests` to verify everything passes
- `/commit-work TASK-NNN` to commit and push
- Merges feature branch to development

### 7. Production Engineer Merges
- `/merge-to-master development`
- Runs risk analysis
- Merges to main if all checks pass

## Task States Flow

```
pending → in_progress → review → approved → testing → done
                  ↕                                ↕
               blocked                          blocked
```

## Branch Flow

```
feature/CR-XXX-* ──▶ development ──▶ main
   (Integrator)      (Integrator)    (Prod Engineer)
```

## Communication Flow

All communication goes through Slack channels:
```
Role A ──▶ #role-<role_b> (via slack_queue.py) ──▶ Role B reads with /check-queue
```

Messages are delivered in real-time via Slack — no git commit needed for visibility.
