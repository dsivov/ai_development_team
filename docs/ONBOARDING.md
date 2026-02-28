# Onboarding Guide

Welcome to the AI Development Team. This guide explains how to start a session.

## Prerequisites

- Claude Code CLI installed
- This repository cloned locally
- Git configured with push access

## Starting a Session

1. Open a terminal in the repository root directory
2. Start Claude Code: `claude`
3. Initialize your session: `/init-session <role> <project>`

### Example
```
/init-session developer my-webapp
```

## Available Roles

| Role | Primary Responsibility |
|------|----------------------|
| `manager` | Project management, task creation, approvals |
| `architect` | System design, architecture, code review |
| `developer` | Feature implementation, bug fixes |
| `integrator` | Git operations, testing, commits |
| `devop` | Infrastructure, CI/CD, deployment |
| `production_engineer` | Production merges, risk analysis |

## First Steps After Init

1. `/check-queue` — See if you have any pending messages
2. `/get-tasks` — See tasks assigned to you
3. Start working on the highest priority task

## Creating a New Project

Run the init script:
```bash
./scripts/init_project.sh <project_name>
```

This creates the project directory structure from the template.

## Communication

All team communication goes through the queue system:
- `/send-message <role> <message>` — Send a message
- `/check-queue` — Read your messages

Messages must be committed to git to be visible to other team members working in separate sessions.

## Key Rules

1. Always initialize your session before working
2. Stay within your role's permissions
3. Use the queue system for all cross-role communication
4. Only Integrator commits to feature/development branches
5. Only Production Engineer merges to main
6. Only Manager approves tasks as done
