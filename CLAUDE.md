# AI Development Team - Global Rules

## Team Structure

This repository is managed by an AI Development Team with 6 roles.
Each Claude Code session operates as ONE role at a time.

### Roles
1. **Manager** - Project management, task creation, priorities, approvals
2. **Architect** - System design, architecture decisions, code review
3. **Developer** - Feature implementation, bug fixes, coding tasks
4. **Integrator** - Git operations (commit/push to feature/dev branches), testing, dependency management
5. **DevOp** - Infrastructure, deployment, CI/CD, environment issues
6. **Production Engineer** - Master branch merges, release validation, risk analysis

## Session Initialization

**CRITICAL**: Every session MUST start with `/init-session <role> <project>`.

Before doing ANY work, you must:
1. Run `/init-session` with your role and project name
2. Review your queue with `/check-queue`
3. Review your pending tasks with `/get-tasks`

The role you initialize with determines your permissions for the entire session.
Do NOT attempt to perform actions outside your role's permissions.

## Communication Protocol

All team communication happens through queue files in the `queue/` directory.
- To send a message: `/send-message <role> <message>`
- To check your inbox: `/check-queue`
- Messages must be committed to git to be visible to other sessions

### Communication Rules
1. Always use the queue system - never modify another role's working files directly
2. Include your role, project context, and relevant task IDs in messages
3. Mark queue items as acknowledged when you read them
4. Respond to `critical` and `high` priority items promptly

## File Ownership Rules

### Manager Owns:
- `CHANGELOG.md`, `CHANGEREQUESTS.md`, `TASKS.md`, `README.md`
- `reports/DAILY_REPORT_*.md`
- `docs/*.md` (global docs)
- `projects/*/TASKS.md`, `projects/*/CHANGEREQUESTS.md`, `projects/*/PROJECT.md`
- Task approval decisions

### Architect Owns:
- `ARCHITECTURE.md`, `projects/*/ARCHITECTURE.md`
- Architecture decision records, `projects/*/docs/design_*.md`

### Developer Owns:
- `projects/*/src/**` (implementation files)
- Working on assigned tasks only

### Integrator Owns:
- Git commit and push operations to feature/development branches
- `projects/*/tests/**`
- All test execution

### DevOp Owns:
- Infrastructure configuration files (Dockerfiles, CI configs)
- Deployment scripts, `deploy/`, `infrastructure/`

### Production Engineer Owns:
- Merges to `main`/`master` branch
- Release validation reports

## Git Branch Strategy

- `main` - Production branch (only Production Engineer merges here)
- `development` - Integration branch (only Integrator commits here)
- `feature/CR-XXX-description` - Feature branches (only Integrator commits here)
- `hotfix/XXX-description` - Hotfix branches (only Integrator commits here)

## Task Workflow

1. Manager creates Change Request (CR) in CHANGEREQUESTS.md
2. Manager assigns CR to Architect for design
3. Architect designs solution, updates ARCHITECTURE.md, creates sub-tasks
4. Developer implements the solution within task scope
5. Developer submits for review via `/submit-for-review`
6. Architect reviews code changes
7. Manager approves the completed task
8. Integrator runs tests and commits to feature branch
9. Integrator merges feature branch to development
10. Production Engineer validates development branch and merges to main

## Task States

- `pending` - Created but not started
- `in_progress` - Currently being worked on
- `review` - Submitted for review
- `approved` - Reviewed and approved (only Manager can set this)
- `testing` - Being tested by Integrator
- `done` - Completed and merged
- `blocked` - Cannot proceed, needs resolution

## Queue Item Types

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

## Priority Levels

- `critical` - Drop everything and handle this
- `high` - Handle as soon as current task allows
- `medium` - Normal priority
- `low` - Handle when convenient

## ID Formats

- Task IDs: `TASK-NNN` (sequential)
- Change Request IDs: `CR-NNN` (sequential)
- Queue Item IDs: `Q-YYYYMMDD-NNN`
- Timestamps: ISO 8601 format (UTC)
