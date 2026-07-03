# Context Graph integration (optional)

This directory makes it possible to run the AI Development Team on **[Context Graph](https://github.com/dsivov/Context_Graph)** — a decision-aware knowledge graph that acts as the team's shared memory and enforces the methodology as data, instead of (or alongside) the file-based `queue/` + `TASKS.md` + `CHANGEREQUESTS.md` coordination.

> **It's optional.** With `cg/config.json` → `"enabled": false` (the default) nothing changes: the team runs exactly as before on markdown files. Turn it on to add a queryable, audited, decision-aware layer.

## Why

The file-based system is simple and git-native, but it has the gaps CG was built to close:

| File-based today | With Context Graph |
|---|---|
| "Does this module already exist?" → grep + hope | `query_auto(...)` — grounded in the real graph |
| The *why* lives in a commit message, then is lost | Recorded ADRs, queryable forever (read-your-writes) |
| Restriction Rules are honor-system warnings | RBAC (deny-by-default) + lifecycle (409 on illegal jumps) |
| Queues are per-role inboxes | One decision graph every role queries |

## What's here

| File | Purpose |
|---|---|
| `config.json` | The on/off switch + server URL + workspace name |
| `preset/ontology.json` | Object types: Role, ChangeRequest, Task, ADR, Module, Commit |
| `preset/rules.json` | The methodology gate (confirm reuse, require rationale) |
| `preset/actions.json` | Governed moves: CreateChangeRequest, AdvanceTask, RecordDecision, … |
| `preset/rbac.json` | The Restriction Rules as data (only Manager approves, etc.) |
| `preset/lifecycle.json` | Task/CR/ADR state machines from `WORKFLOW.md` |
| `preset/seed.json` | The six roles as Role nodes |
| `.mcp.json.example` | MCP wiring to copy to the repo root |

## Enable it (from scratch)

```bash
# 1. Stand up a Context Graph server (clones/locates it, configures, starts on :9621)
./scripts/cg_setup.sh

# 2. Onboard this team's workspace: install the preset + backfill the repo's history
./scripts/cg_onboard.sh

# 3. Wire the MCP tools and flip the switch
cp cg/.mcp.json.example .mcp.json
#   edit cg/config.json → "enabled": true
```

Full walkthrough (and the human-facing docs) live in [`docs/CONTEXT_GRAPH.md`](../docs/CONTEXT_GRAPH.md) and the illustrated site under [`docs/site/`](../docs/site/index.html). Agents pick up the `context-graph` skill automatically once CG is enabled.
