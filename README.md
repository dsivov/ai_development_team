# AI Development Team

A framework for distributed AI team collaboration using Claude Code. Multiple Claude Code sessions operate as distinct team roles, communicating through shared markdown files committed to git.

## Roles

| Role | Responsibility | Key Permissions |
|------|---------------|-----------------|
| **Manager** | Project management, tasks, approvals | Create CRs/tasks, approve work |
| **Architect** | System design, code review | Modify architecture docs, create tasks |
| **Developer** | Feature implementation, bug fixes | Modify source code |
| **Integrator** | Testing, git commits | Commit/push to feature/dev branches |
| **DevOp** | Infrastructure, CI/CD | Modify infra configs |
| **Production Engineer** | Release management | Merge to main branch |

## Quick Start

1. Clone this repository
2. Start Claude Code in the repo directory
3. Initialize your session:
   ```
   /init-session <role> <project>
   ```
4. Check your queue and tasks:
   ```
   /check-queue
   /get-tasks
   ```

## Creating a New Project

```bash
./scripts/init_project.sh <project_name>
```

## Available Commands

| Command | Description | Available To |
|---------|-------------|-------------|
| `/init-session <role> <project>` | Start a session | All roles |
| `/check-queue` | Check incoming messages | All roles |
| `/send-message <role> <msg>` | Send a message | All roles |
| `/get-tasks` | View assigned tasks | All roles |
| `/update-task <id> <status>` | Update task status | All roles |
| `/create-task` | Create a new task | Manager, Architect |
| `/create-cr` | Create change request | Manager |
| `/assign-task <id> <role>` | Assign a task | Manager |
| `/approve-task <id>` | Approve a task | Manager |
| `/submit-for-review <id>` | Submit for review | Developer, Architect |
| `/commit-work [id]` | Test and commit | Integrator |
| `/run-tests` | Run project tests | All roles |
| `/merge-to-master <branch>` | Merge to main | Production Engineer |
| `/daily-report` | Generate daily report | Manager |

## Skills (auto-activated expertise)

Each role has 3 skills that activate automatically based on conversation context:

| Role | Skills |
|------|--------|
| **Manager** | `project-management`, `change-request-analysis`, `stakeholder-communication` |
| **Architect** | `system-design`, `code-review-standards`, `task-decomposition` |
| **Developer** | `clean-code-practices`, `debugging-methodology`, `implementation-patterns` |
| **Integrator** | `test-engineering`, `git-workflow`, `dependency-management` |
| **DevOp** | `infrastructure-ops`, `cicd-pipelines`, `environment-troubleshooting` |
| **Production Engineer** | `release-validation`, `rollback-procedures`, `production-monitoring` |

Skills provide domain expertise that Claude applies while working. Unlike commands (user-invoked actions), skills activate automatically when the conversation context matches their domain.

## Slack Notifications (CR-004)

Team activity is broadcast to Slack in real time alongside the git-based queue. This provides instant visibility across sessions without replacing markdown queues as the source of truth.

### Channels

| Channel | Purpose |
|---------|---------|
| `#ai-team` | Broadcast: task status changes, CRs, daily reports, project switches |
| `#role-owner` | Queue messages delivered to the Owner role |
| `#role-manager` | Queue messages delivered to the Manager role |
| `#role-architect` | Queue messages delivered to the Architect role |
| `#role-developer` | Queue messages delivered to the Developer role |
| `#role-integrator` | Queue messages delivered to the Integrator role |
| `#role-devop` | Queue messages delivered to the DevOp role |
| `#role-production-engineer` | Queue messages delivered to the Production Engineer role |

### What fires automatically

| Command | Slack event |
|---------|-------------|
| `/send-message <role> <msg>` | Message posted to `#role-<recipient>` |
| `/update-task <id> <status>` | Task event posted to `#ai-team` |
| `/approve-task <id>` | Task approval posted to `#ai-team` |
| `/submit-for-review <id>` | Review request posted to `#ai-team` |
| `/create-cr` | CR summary posted to `#ai-team` |
| `/daily-report` | Report summary posted to `#ai-team` |
| `/switch-project <name>` | Project switch broadcast to `#ai-team` |

### Setup

See [Slack Setup Guide](docs/slack_setup.md) for full instructions (app creation, OAuth scopes, channel setup, token configuration).

**Required env var** (add to `.env`, never commit):
```
SLACK_BOT_TOKEN=xoxb-your-token-here
```

**Python environment** — all sessions use the `ai_team` conda environment:
```bash
source ~/miniconda3/etc/profile.d/conda.sh  # if conda not on PATH
conda activate ai_team
export $(grep -v '^#' .env | xargs)
```
This is done automatically by `/init-session` (step 5).

**Direct CLI usage**:
```bash
python hooks/slack_queue.py post <to_role> <from_role> <subject> <message> [--type=X] [--priority=X] [--project=X]
python hooks/slack_queue.py broadcast <event_type> <subject> <body> [--project=X]
python hooks/slack_queue.py read <role> [--unread-only] [--limit=N]
python hooks/slack_queue.py count <role>
```

The queue system degrades gracefully — a missing token or unreachable Slack API never breaks any command.

## Architecture

- **Communication**: Slack channels as single source of truth for inter-role messaging
- **Enforcement**: Python hook (`hooks/role_enforcer.py`) validates operations via PreToolUse hooks
- **Configuration**: `.claude/settings.json` wires hooks, `.claude/commands/` defines slash commands
- **Roles**: Per-role instructions in `roles/<role>/CLAUDE.md`
- **Projects**: Multi-project support under `projects/<name>/`
- **Python environment**: `ai_team` conda env (Python 3.12), managed via `requirements.txt`

## Documentation

- [Onboarding Guide](docs/ONBOARDING.md)
- [Team Workflow](docs/WORKFLOW.md)
- [Conventions](docs/CONVENTIONS.md)
- [Queue Format](docs/QUEUE_FORMAT.md)
- [Slack Setup Guide](docs/slack_setup.md)

## Restriction Rules

- Only **Production Engineer** can merge into main
- Only **Integrator** can commit/push to feature/development branches
- Only **Manager** can approve tasks as done
- Only **Architect** reviews significant code changes

Restrictions are enforced as warnings (not hard blocks) to maintain flexibility while promoting proper workflow.
