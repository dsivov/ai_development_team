#!/usr/bin/env python3
"""
Role-based enforcement hook for AI Development Team.

Reads current session role from hooks/session_state.json and warns
on file access and git operation violations based on role permissions.

Input: JSON on stdin from Claude Code hook system
Output: JSON on stdout with permission decision (warn, not hard-block)
"""

import json
import os
import re
import sys
from pathlib import Path


ROLE_PERMISSIONS = {
    "manager": {
        "file_patterns_allow": [
            r"^CHANGELOG\.md$",
            r"^CHANGEREQUESTS\.md$",
            r"^TASKS\.md$",
            r"^README\.md$",
            r"^reports/.*\.md$",
            r"^docs/.*\.md$",
            r"^projects/[^/]+/TASKS\.md$",
            r"^projects/[^/]+/CHANGEREQUESTS\.md$",
            r"^projects/[^/]+/PROJECT\.md$",
            r"^queue/.*\.queue\.md$",
            r"^hooks/session_state\.json$",
        ],
        "blocked_commands": [
            r"git\s+commit",
            r"git\s+push",
            r"git\s+merge",
        ],
    },
    "architect": {
        "file_patterns_allow": [
            r"^ARCHITECTURE\.md$",
            r"^projects/[^/]+/ARCHITECTURE\.md$",
            r"^projects/[^/]+/docs/design_.*\.md$",
            r"^queue/.*\.queue\.md$",
            r"^hooks/session_state\.json$",
        ],
        "blocked_commands": [
            r"git\s+commit",
            r"git\s+push",
            r"git\s+merge",
        ],
    },
    "developer": {
        "file_patterns_allow": [
            r"^projects/[^/]+/src/",
            r"^queue/.*\.queue\.md$",
            r"^hooks/session_state\.json$",
        ],
        "blocked_commands": [
            r"git\s+commit",
            r"git\s+push",
            r"git\s+merge",
        ],
    },
    "integrator": {
        "file_patterns_allow": [
            r"^projects/[^/]+/tests/",
            r"^projects/[^/]+/package\.json$",
            r"^projects/[^/]+/requirements\.txt$",
            r"^projects/[^/]+/src/",
            r"^queue/.*\.queue\.md$",
            r"^hooks/session_state\.json$",
        ],
        "blocked_commands": [
            r"git\s+merge\s+.*\b(main|master)\b",
            r"git\s+push\s+.*\b(main|master)\b",
        ],
    },
    "devop": {
        "file_patterns_allow": [
            r"^Dockerfile",
            r"^docker-compose",
            r"^\.github/",
            r"^\.gitlab-ci",
            r"^infrastructure/",
            r"^deploy/",
            r"^scripts/",
            r"^queue/.*\.queue\.md$",
            r"^hooks/session_state\.json$",
        ],
        "blocked_commands": [
            r"git\s+commit",
            r"git\s+push",
            r"git\s+merge",
        ],
    },
    "production_engineer": {
        "file_patterns_allow": [
            r"^reports/",
            r"^queue/.*\.queue\.md$",
            r"^hooks/session_state\.json$",
        ],
        "blocked_commands": [
            r"git\s+commit\b(?!.*\b(main|master)\b)",
            r"git\s+push\b(?!.*\b(main|master)\b)",
        ],
    },
}


def load_session_state():
    """Load current session role and project from state file."""
    state_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "session_state.json")
    try:
        with open(state_path, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def check_bash_command(role, command):
    """Check if a bash command is allowed for the given role."""
    permissions = ROLE_PERMISSIONS.get(role, {})
    blocked = permissions.get("blocked_commands", [])

    for pattern in blocked:
        if re.search(pattern, command, re.IGNORECASE):
            return False, f"Role '{role}' should not run: {command}"

    return True, ""


def check_file_access(role, file_path):
    """Check if file modification is allowed for the given role."""
    permissions = ROLE_PERMISSIONS.get(role, {})
    allowed_patterns = permissions.get("file_patterns_allow", [])

    # Normalize path relative to repo root
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rel_path = file_path
    if os.path.isabs(file_path):
        try:
            rel_path = os.path.relpath(file_path, repo_root)
        except ValueError:
            rel_path = file_path

    # Skip if path is outside the repo
    if rel_path.startswith(".."):
        return True, ""

    for pattern in allowed_patterns:
        if re.search(pattern, rel_path):
            return True, ""

    return False, f"Role '{role}' typically does not modify: {rel_path}"


def main():
    """Main hook entry point."""
    try:
        hook_type = sys.argv[1] if len(sys.argv) > 1 else "pretooluse"
        event_type = sys.argv[2] if len(sys.argv) > 2 else "unknown"

        input_data = json.load(sys.stdin)
        tool_input = input_data.get("tool_input", {})

        session = load_session_state()
        if not session:
            result = {
                "decision": "warn",
                "message": (
                    "No session initialized. "
                    "Run /init-session <role> <project> first to enable role-based guidance."
                ),
            }
            print(json.dumps(result))
            sys.exit(0)

        role = session.get("role", "")
        if role not in ROLE_PERMISSIONS:
            print(json.dumps({}))
            sys.exit(0)

        if event_type == "bash":
            command = tool_input.get("command", "")
            allowed, reason = check_bash_command(role, command)
            if not allowed:
                result = {
                    "decision": "warn",
                    "message": (
                        f"WARNING: {reason}\n\n"
                        f"Your role is '{role}'. This operation is outside your role's scope.\n"
                        f"Consider using /send-message to request this from the appropriate role.\n"
                        f"You may proceed if you have a good reason."
                    ),
                }
                print(json.dumps(result))
                sys.exit(0)

        elif event_type == "file":
            file_path = tool_input.get("file_path", "")
            allowed, reason = check_file_access(role, file_path)
            if not allowed:
                result = {
                    "decision": "warn",
                    "message": (
                        f"WARNING: {reason}\n\n"
                        f"Your role is '{role}'. This file is outside your role's ownership.\n"
                        f"Use /send-message to request changes from the appropriate role.\n"
                        f"You may proceed if you have a good reason."
                    ),
                }
                print(json.dumps(result))
                sys.exit(0)

        # Operation allowed - no output needed
        print(json.dumps({}))

    except Exception as e:
        # On error, don't block - just warn
        error_output = {"decision": "warn", "message": f"Role enforcer error: {str(e)}"}
        print(json.dumps(error_output))

    finally:
        sys.exit(0)


if __name__ == "__main__":
    main()
