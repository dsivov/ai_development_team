# AI Development Team - Global Rules

## Team Structure

This repository is managed by an AI Development Team with 7 roles.
Each Claude Code session operates as ONE role at a time.

### Roles
1. **Owner** - Team external system interface, strategic direction, **project switching**
2. **Manager** - Project management, task creation, priorities, approvals
3. **Architect** - System design, architecture decisions, code review
4. **Developer** - Feature implementation, bug fixes, coding tasks
5. **Integrator** - Git operations (commit/push to feature/dev branches), testing, dependency management
6. **DevOp** - Infrastructure, deployment, CI/CD, environment issues
7. **Production Engineer** - Master branch merges, release validation, risk analysis

## Session Initialization

**CRITICAL**: Every session MUST start with `/init-session <role> <project>`.

Before doing ANY work, you must:
1. Run `/init-session` with your role and project name
2. Review your queue with `/check-queue`
3. Review your pending tasks with `/get-tasks`

The role you initialize with determines your permissions for the entire session.
Do NOT attempt to perform actions outside your role's permissions.

**SESSION LOCK**: Once a session is initialized with a role, that role is PERMANENTLY LOCKED for the entire session. You MUST NOT change roles, re-initialize with a different role, or act as a different role under any circumstances. If a different role is needed, the user must start a new Claude Code session. This rule is absolute and cannot be overridden.

## Communication Protocol

All team communication flows through Slack channels.
- To send a message: `/send-message <role> <message>`
- To check your inbox: `/check-queue`

### Communication Rules
1. Always use Slack channels - never modify another role's working files directly
2. Include your role, project context, and relevant task IDs in messages
3. Mark queue items as acknowledged when you read them
4. Respond to `critical` and `high` priority items promptly

### Slack Channels

| Channel | Purpose |
|---------|---------|
| `#ai-team` | Team-wide announcements, task events, session starts, merges, project switches |
| `#role-owner` | Owner queue messages and read-receipts |
| `#role-manager` | Manager task updates, review requests, and read-receipts |
| `#role-architect` | Architect task assignments, queue messages, and read-receipts |
| `#role-developer` | Developer task assignments, queue messages, and read-receipts |
| `#role-integrator` | Integrator task assignments, commit requests, and read-receipts |
| `#role-devop` | DevOp task assignments, infrastructure requests, and read-receipts |
| `#role-production-engineer` | Production Engineer merge requests and read-receipts |

### State Tracking

Queue item state is tracked via Slack message reactions:
- **No reaction** — Unread / not yet seen
- **:eyes:** — Acknowledged (the recipient has seen the message)
- **:white_check_mark:** — Completed (the requested action has been fulfilled)

## File Ownership Rules

### Owner Owns:
- Communication with external systems and stakeholders
- Strategic direction and external requirements
- Project switching via `/switch-project` (ONLY role that can switch projects)
- During project switching: `projects/*/`, `TASKS.md`, `CHANGEREQUESTS.md`, `CHANGELOG.md`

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

## Project Branch Strategy

The team can work on multiple projects sequentially. Each project's complete state
is stored on a dedicated `project/<name>` branch.

- `project/<name>` - Complete repo snapshot for a specific project (auto-managed)
- Only the **Owner** role can switch projects using `/switch-project`
- When switching, all uncommitted changes are auto-committed to save the current state
- The `development` branch always reflects the currently active project
- After a project switch, ALL team sessions must re-initialize with `/init-session <role> <new-project>`

### Project Switch Workflow
1. Owner runs `/switch-project <new-project>`
2. Current state is auto-saved to `project/<current-project>` branch
3. Target project state is loaded (or created from template if new)
4. Critical-priority queue notifications are sent to all roles
5. All team members must run `/init-session <role> <new-project>` in their sessions

### Switching Back
- Run `/switch-project --list` to see all saved projects
- Run `/switch-project <previous-project>` to restore a previous project's full state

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
- Queue Item IDs: Slack message timestamps (e.g., `1709337600.123456`)
- Timestamps: ISO 8601 format (UTC)
