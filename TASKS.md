# Task Board

<!-- LAST_UPDATED: 2026-03-01T02:22:00Z -->
<!-- NEXT_ID: TASK-007 -->

## Pending

### TASK-006: Unit tests for hooks/slack_notifier.py
- **Status**: pending
- **Priority**: high
- **Assigned To**: integrator
- **Project**: global
- **CR**: CR-004
- **Created**: 2026-03-01T02:17:00Z
- **Created By**: architect
- **Depends On**: TASK-003
- **Description**: Write unit tests for hooks/slack_notifier.py with fully mocked slack_sdk. No live Slack API calls allowed in the test suite. Test file: hooks/tests/test_slack_notifier.py (or tests/test_slack_notifier.py). Required test cases: (1) notify_role_message: success path (mock returns ok), token missing (silent False), slack_sdk import error (silent False), API exception (stderr warning + False); (2) notify_task_event: success path with and without details arg, token missing; (3) notify_broadcast: success path, API exception; (4) _get_project(): session_state.json present with valid project, file missing (returns 'unknown'), malformed JSON (returns 'unknown'); (5) _get_role_channel(): default naming (role-developer), env var override (SLACK_ROLE_DEVELOPER=custom-channel), hyphen handling (production-engineer -> SLACK_ROLE_PRODUCTION_ENGINEER); (6) CLI main(): role_message command, task_event command with and without details, broadcast command, unknown command (warns to stderr exits 0), missing args (warns to stderr exits 0); (7) Block Kit fallback: simulate block construction failure, verify plain text fallback is used. All tests must use unittest.mock.patch or pytest-mock. Depends on TASK-003.

## In Progress

<!-- No tasks in progress -->

## In Review

<!-- No tasks in review -->

## Testing

<!-- No tasks in testing -->

## Approved

### TASK-005: Inject Phase 2 and IP-5 Slack hooks into slash commands
- **Status**: approved
- **Priority**: medium
- **Assigned To**: developer
- **Project**: global
- **CR**: CR-004
- **Created**: 2026-03-01T01:42:00Z
- **Created By**: architect
- **Updated**: 2026-03-01T02:22:00Z
- **Approved**: 2026-03-01T02:22:00Z
- **Approved By**: manager
- **Depends On**: TASK-003
- **Description**: Inject Slack notification hooks into 3 slash commands: /create-cr (IP-3 Phase 2), /daily-report (IP-3 Phase 2), /switch-project (IP-5 Phase 1 mandatory). All hooks non-blocking, after primary work, before confirmation display.

### TASK-002: Document Slack setup and configure env vars
- **Status**: approved
- **Priority**: medium
- **Assigned To**: devop
- **Project**: global
- **CR**: CR-004
- **Created**: 2026-03-01T00:36:00Z
- **Created By**: architect
- **Updated**: 2026-03-01T02:22:00Z
- **Approved**: 2026-03-01T02:22:00Z
- **Approved By**: manager
- **Description**: Create docs/slack_setup.md — comprehensive 10-section onboarding guide covering Slack App creation, OAuth scopes, channel setup, env var configuration, token verification, and troubleshooting. Depends on TASK-001.

### TASK-004: Inject Phase 1 Slack hooks into slash commands
- **Status**: approved
- **Priority**: high
- **Assigned To**: developer
- **Project**: global
- **CR**: CR-004
- **Created**: 2026-03-01T01:30:00Z
- **Created By**: architect
- **Updated**: 2026-03-01T02:10:00Z
- **Approved**: 2026-03-01T02:10:00Z
- **Approved By**: manager
- **Depends On**: TASK-003
- **Description**: Inject Phase 1 Slack notification hooks into 4 slash commands: /send-message (IP-1: role_message → #role-<recipient>), /update-task (IP-2: task_event → #ai-team), /approve-task (IP-2: task_event → #ai-team), /submit-for-review (IP-2: task_event → #ai-team). Each hook is inserted as a non-blocking step after all primary work completes but before the final confirmation display. Failures must never affect the command's outcome.

### TASK-003: Implement hooks/slack_notifier.py
- **Status**: approved
- **Priority**: high
- **Assigned To**: developer
- **Project**: global
- **CR**: CR-004
- **Created**: 2026-03-01T00:45:00Z
- **Created By**: architect
- **Updated**: 2026-03-01T02:10:00Z
- **Approved**: 2026-03-01T02:10:00Z
- **Approved By**: manager
- **Description**: Implement hooks/slack_notifier.py as both a CLI tool and importable Python module. Three public functions: notify_role_message, notify_task_event, notify_broadcast. All return bool, never raise. Graceful degradation hierarchy. Block Kit formatting with project context. Channel env var resolution. CLI exit always 0.

### TASK-001: Create Slack App and configure workspace channels
- **Status**: approved
- **Priority**: high
- **Assigned To**: devop
- **Project**: global
- **CR**: CR-004
- **Created**: 2026-03-01T00:30:00Z
- **Created By**: architect
- **Updated**: 2026-03-01T00:42:00Z
- **Approved**: 2026-03-01T00:42:00Z
- **Approved By**: manager
- **Description**: Create the Slack App at api.slack.com with the AI Development Team bot. Configure Bot OAuth scopes: chat:write and chat:write.public. Install the bot to the workspace and capture the SLACK_BOT_TOKEN. Create 8 channels: #ai-team (broadcast) and #role-owner, #role-manager, #role-architect, #role-developer, #role-integrator, #role-devop, #role-production-engineer. Invite the bot to all 8 channels. Add SLACK_BOT_TOKEN to the local .env file or shell profile. Acceptance criteria: bot can post to all 8 channels, token is available as env var.

## Done

<!-- No completed tasks -->

## Blocked

<!-- No blocked tasks -->
