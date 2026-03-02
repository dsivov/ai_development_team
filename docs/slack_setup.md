# Slack Setup Guide

This document covers how to set up the Slack App and workspace for the AI Development Team
queue system. Slack is the **single source of truth** for all inter-role communication.
Follow these steps when onboarding a new workspace, or use the bootstrap script for automation.

---

## 1. Create the Slack App

1. Go to [https://api.slack.com/apps](https://api.slack.com/apps)
2. Click **"Create New App"** → **"From scratch"**
3. App Name: `AIDevTeam` (or any descriptive name)
4. Select your target Slack workspace
5. Click **"Create App"**

---

## 2. Configure Bot OAuth Scopes

1. In the left sidebar, go to **"OAuth & Permissions"**
2. Scroll to **"Bot Token Scopes"** and add all of the following:
   - `channels:history` — read message history from channels
   - `channels:manage` — create and manage channels
   - `channels:read` — list channels and get channel info
   - `channels:join` — join public channels
   - `chat:write` — post messages to channels the bot is a member of
   - `chat:write.public` — post to public channels without joining
   - `reactions:read` — read emoji reactions on messages
   - `reactions:write` — add emoji reactions to messages
   - `pins:read` — read pinned messages
   - `pins:write` — pin and unpin messages
3. Scroll up and click **"Install to Workspace"**
4. Review and click **"Allow"**
5. Copy the **Bot User OAuth Token** (starts with `xoxb-`) — this is your `SLACK_BOT_TOKEN`

---

## 3. Create the Workspace Channels

Create the following 8 channels in your Slack workspace. All should be **public**.

| Channel Name              | Purpose                                         |
|---------------------------|-------------------------------------------------|
| `#ai-team`                | Broadcast: task events, CRs, daily reports      |
| `#role-owner`             | Direct messages to the Owner role               |
| `#role-manager`           | Direct messages to the Manager role             |
| `#role-architect`         | Direct messages to the Architect role           |
| `#role-developer`         | Direct messages to the Developer role           |
| `#role-integrator`        | Direct messages to the Integrator role          |
| `#role-devop`             | Direct messages to the DevOp role               |
| `#role-production-engineer` | Direct messages to the Production Engineer role |

To create a channel: click **"Add channels"** (or **"+"** next to Channels in the sidebar) →
**"Create a new channel"** → enter the name → set to Public → **"Create"**.

---

## 4. Invite the Bot to All Channels

For each of the 8 channels above:
1. Open the channel
2. Type `/invite @AIDevTeam` (use your bot's actual display name)
3. Press Enter and confirm

The bot must be a member of all 8 channels to post messages.

> **Tip**: With `chat:write.public` scope the bot can post to public channels without
> being invited, but explicit membership is recommended for reliability.

---

## 5. Configure Environment Variables

### Required

```bash
SLACK_BOT_TOKEN=xoxb-your-token-here
```

### Optional overrides (defaults shown)

```bash
# Override the broadcast channel (default: ai-team)
SLACK_AI_TEAM_CHANNEL=ai-team

# Override per-role channels (defaults: role-<role>)
SLACK_ROLE_OWNER=role-owner
SLACK_ROLE_MANAGER=role-manager
SLACK_ROLE_ARCHITECT=role-architect
SLACK_ROLE_DEVELOPER=role-developer
SLACK_ROLE_INTEGRATOR=role-integrator
SLACK_ROLE_DEVOP=role-devop
SLACK_ROLE_PRODUCTION_ENGINEER=role-production-engineer
```

### Saving to `.env`

Add the token to the `.env` file at the repo root:

```bash
# .env  (this file is gitignored — never commit it)
SLACK_BOT_TOKEN=xoxb-your-token-here
```

Load it in your shell before starting a session:

```bash
export $(grep -v '^#' .env | xargs)
```

Or add the export line directly to your `~/.zshrc` / `~/.bashrc`:

```bash
export SLACK_BOT_TOKEN=xoxb-your-token-here
```

---

## 6. Verify the Token Works

Run a quick test post to `#ai-team`:

```bash
curl -s -X POST "https://slack.com/api/chat.postMessage" \
  -H "Authorization: Bearer $SLACK_BOT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"channel": "#ai-team", "text": "AI Development Team bot is online."}'
```

Expected response: `{"ok": true, ...}`

Or use the queue script directly (requires `slack_sdk` installed and token set):

```bash
python hooks/slack_queue.py broadcast test "Bot online" "Slack queue system verified."
```

---

## 7. Install the `slack_sdk` Dependency

The `hooks/slack_queue.py` script requires the Slack Python SDK:

```bash
pip install slack_sdk
```

If you use a conda environment:

```bash
conda activate <your-env>
pip install slack_sdk
```

---

## 8. Adding Team Members to Channels

Each human team member should join the channels relevant to their work:
- All members → `#ai-team`
- Role-specific sessions → their respective `#role-*` channel

To add members: open the channel → click the member count at the top → **"Add people"**.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---------|-------------|-----|
| `channel_not_found` error | Bot not in channel | `/invite @AIDevTeam` in the channel |
| `not_authed` error | Token missing or invalid | Check `SLACK_BOT_TOKEN` env var |
| Silent no-op, no error | `slack_sdk` not installed or token not set | `pip install slack_sdk`, check `.env` |
| `missing_scope` error | OAuth scopes not configured | Add all 10 required scopes in app settings (see Section 2) |

---

## Automated Bootstrap

Instead of manually creating channels (steps 3-4), use the bootstrap script:

```bash
python scripts/bootstrap_slack.py
```

This creates all 8 channels, sets topics, joins the bot, and pins welcome messages. Supports `--prefix` and `--dry-run` flags. See `scripts/bootstrap_slack.py --help` for details.

To export current config for replication:

```bash
python scripts/export_slack_config.py --output slack_config.json
```

A Slack App Manifest template is available at `docs/slack_app_manifest.yml`.

---

## Reference

- Slack App dashboard: [https://api.slack.com/apps](https://api.slack.com/apps)
- Queue engine: `hooks/slack_queue.py`
- Bootstrap script: `scripts/bootstrap_slack.py`
- Export script: `scripts/export_slack_config.py`
- App manifest template: `docs/slack_app_manifest.yml`
- Architecture spec: `ARCHITECTURE.md` → Slack Queue System section
