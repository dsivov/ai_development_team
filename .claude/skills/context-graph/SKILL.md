---
name: context-graph
description: Use when Context Graph is enabled for the team (cg/config.json → enabled:true) and you are creating change requests or tasks, recording an architecture decision, proposing a module, moving a task/CR through its states, or asking "does this already exist / why is it like this". Activates for any governed workflow move once CG is on.
version: 1.0.0
---

# Context Graph — the team's decision-aware memory

## When this applies

Apply this **only when Context Graph is enabled** — check `cg/config.json` has
`"enabled": true` and the `context-graph` MCP server is connected. If CG is off, ignore
this skill and use the file-based `queue/` + `TASKS.md` + `CHANGEREQUESTS.md` flow as usual.

When CG is on, it is the team's shared, queryable memory. It already knows the project's
modules, commits, and architecture (backfilled), and it records *why* things were decided
so a later session — in any role — inherits the reasoning instead of rebuilding it.

## The three habits (in order of importance)

### 1. Query before you build
Never assume something doesn't exist — ask CG first. It grounds you in the real project.
- `query_auto("Is there already a module that does X? Why is it like this?")`
- A recorded decision is queryable immediately: `query_auto("explain <adr-slug>")` returns
  it with full rationale (CG blends the decision store into every answer).

### 2. Record the why, not the keystroke
When you make a choice worth remembering — a design decision, a tech pick, a **rejected**
option — capture the *why*. Filter: *if you can't say who decided it and why, it's
telemetry, not memory.* Use `record_decision(...)` or the `RecordDecision` action.

### 3. Use the governed actions for standard moves
Discover what you can do with `get_manifest`, then `invoke_action(...)`. Each call is
validated, authorized by RBAC, run through the methodology gate, checked against the
lifecycle state machine, and written to the graph as an audit record.

## Your workflow, as governed actions

The team's markdown moves have a CG equivalent. When CG is on, do both (or let CG be the
source of truth), so the graph carries an audited, queryable trail:

| Team move (command) | Context Graph action |
|---|---|
| `/create-cr` | `invoke_action("CreateChangeRequest", object_ref="CR-NNN", args={title, description, priority})` |
| `/create-task` | `invoke_action("CreateTask", object_ref="TASK-NNN", args={title, description, assignee})` |
| `/update-task <id> <state>` | `invoke_action("AdvanceTask", object_ref="TASK-NNN", args={to})` |
| Architect records an ADR | `invoke_action("RecordDecision", object_ref="adr-<slug>", args={decision, rationale})` |
| Proposing a new module | `invoke_action("ProposeModule", object_ref="<module>", args={name, path})` |
| `/merge-to-master` | `invoke_action("MergeToMain", object_ref="TASK-NNN", args={branch, version})` |

## Read the signals

- **`PASS`** — recorded, nothing to review.
- **`FLAG`** — *advice*, not a block (e.g. "confirm no existing module already covers this").
  Run a `query_auto` to check, then proceed.
- **`409` illegal transition** — the lifecycle refused an illegal jump (e.g. `review → testing`
  skipping `approved`, or a role that may not make that transition). That's the Restriction
  Rules working: only the Manager moves a task to `approved`, only the Production Engineer
  ships. Route it to the right role.
- **`403`** — RBAC: your role may not invoke that action.

## Role boundaries still hold

CG's RBAC mirrors the team's Restriction Rules: the Manager approves, the Production
Engineer merges to main, the Architect records decisions. If an action returns `403`/`409`,
don't work around it — send it to the role that owns the move, exactly as with the queues.
