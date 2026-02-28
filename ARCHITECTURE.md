# Architecture

<!-- Maintained by the Architect role -->
<!-- LAST_UPDATED: 2026-02-28T00:00:00Z -->

## Overview

This document describes the system architecture for projects managed by this AI Development Team.

## Team Framework Architecture

### Communication Layer
- Markdown-based work queue system (`queue/*.queue.md`)
- Each role has a dedicated queue file for incoming messages
- Queue items follow a structured format with IDs, priorities, and types

### Enforcement Layer
- `hooks/role_enforcer.py` - PreToolUse hook that validates operations against role permissions
- `hooks/session_state.json` - Local session state tracking current role and project
- `.claude/settings.json` - Hook wiring configuration

### Role Layer
- 6 roles with distinct permissions and responsibilities
- Per-role CLAUDE.md files in `roles/<role>/CLAUDE.md`
- Session initialization via `/init-session` command

### Project Layer
- Multi-project support under `projects/<project_name>/`
- Each project has its own tasks, architecture, and source code
- Project template at `projects/_template/`

## Project-Specific Architecture

_Project-specific architecture documentation will be added here as projects are created._
