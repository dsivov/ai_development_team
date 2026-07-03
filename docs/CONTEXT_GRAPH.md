# Running the team on Context Graph (optional)

[Context Graph](https://github.com/dsivov/Context_Graph) (CG) is a decision-aware knowledge
graph. Turned on, it becomes the AI Development Team's **shared memory** and a **management
system** that enforces the methodology as data — RBAC for the Restriction Rules, lifecycle
state machines for the task/CR flow, governed actions for every workflow move, and a
queryable record of *why* each decision was made.

It is **optional**. The file-based `queue/` + `TASKS.md` + `CHANGEREQUESTS.md` system stays
the default and works with CG off (`cg/config.json` → `"enabled": false`). This guide takes
you from nothing to a team running on CG.

## What CG adds

| Gap in the file-based flow | What CG does |
|---|---|
| "Does this already exist?" is grep-and-hope | `query_auto(...)` answers from the real project graph |
| The *why* dies in a commit message | ADRs are recorded and queryable forever (read-your-writes) |
| Restriction Rules are honor-system warnings | RBAC denies by default; lifecycle refuses illegal jumps (409) |
| Per-role queues, no shared picture | One decision graph every role can query |

## From scratch

### 0. Prerequisites
- Python 3.12, and a Context Graph checkout (the setup script will clone it next to this repo if absent).
- LLM + embedding credentials for CG's `.env` (`USE_CONTEXT_GRAPH=true`, an OpenAI-compatible key, etc. — see the Context Graph README).

### 1. Start a Context Graph server
```bash
./scripts/cg_setup.sh
```
Locates (or clones) Context Graph per `cg/config.json`, checks its `.env`, and starts
`lightrag-server` on `:9621`. Idempotent — a healthy server is left alone.

### 2. Onboard this team's workspace
```bash
./scripts/cg_onboard.sh
```
Installs the tailored preset — object types, the methodology gate, the governed actions,
the RBAC policy (the Restriction Rules as data), the task/CR/ADR state machines, and the six
roles — then **backfills the repo**: modules, the git author, recent commits, docs, and (with
`--code`) the source itself. Now `query_auto` knows the project.

### 3. Wire the tools and flip the switch
```bash
cp cg/.mcp.json.example .mcp.json     # gives every session the CG MCP tools
$EDITOR cg/config.json                # set "enabled": true
```
Agents pick up the `context-graph` skill automatically once CG is enabled.

### 4. (Alternative) the conversational front door
Instead of the preset, you can onboard interactively: open the Context Graph WebUI
(`http://localhost:9621/webui/`), pick **＋ New workspace…**, and use the **Get Started** tab —
a short interview that tailors the ontology + rules and seeds a first change request. Either
path lands the same workspace.

## Daily use

Once on, the habits are: **query before you build, record the why, use the governed actions.**
The mapping from the team's commands to CG actions lives in the `context-graph` agent skill
(`.claude/skills/context-graph/SKILL.md`). Read the live, workspace-accurate playbook any time:

```bash
curl -s http://localhost:9621/workspace/playbook -H "LIGHTRAG-WORKSPACE: ai_dev_team"
```

## Turning it off

Set `cg/config.json` → `"enabled": false` and remove `.mcp.json`. The team reverts to the
file-based flow with no loss — the graph remains on the server if you turn it back on.

## Illustrated docs

A human-facing, illustrated walkthrough (with a blog post) lives under
[`docs/site/`](site/index.html) — a demonstration of Context Graph in practice on this team.
