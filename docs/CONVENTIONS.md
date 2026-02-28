# Conventions

## Naming Conventions

### Files
- Markdown files: `UPPERCASE.md` for top-level, `lowercase.md` for docs
- Queue files: `<role>.queue.md`
- Reports: `DAILY_REPORT_YYYYMMDD.md`, `MERGE_REPORT_YYYYMMDD.md`

### IDs
- Tasks: `TASK-NNN` (zero-padded to 3 digits: TASK-001, TASK-042)
- Change Requests: `CR-NNN` (zero-padded: CR-001)
- Queue Items: `Q-YYYYMMDD-NNN` (date + sequence)

### Branches
- Feature: `feature/CR-NNN-short-description`
- Hotfix: `hotfix/NNN-short-description`
- Development: `development`
- Production: `main`

### Commits
- Format: `[TASK-NNN] Brief description of change`
- Example: `[TASK-042] Implement user authentication endpoint`

## Timestamps
- Always UTC
- ISO 8601 format: `YYYY-MM-DDTHH:MM:SSZ`

## Priority Levels
1. `critical` — Production issue or blocker
2. `high` — Important, handle soon
3. `medium` — Normal work
4. `low` — Nice to have, when time allows

## Task Status Meanings
- `pending` — Created, waiting to be picked up
- `in_progress` — Actively being worked on
- `review` — Code/design submitted for review
- `approved` — Manager has approved the work
- `testing` — Integrator is testing and committing
- `done` — Merged and complete
- `blocked` — Cannot proceed, needs resolution

## Code Style
- Follow the conventions defined in each project's documentation
- When no project convention exists, follow standard language conventions
- Keep functions small and focused
- Add comments only when the code's intent is not obvious
