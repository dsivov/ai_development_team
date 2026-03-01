# Change Requests

<!-- LAST_UPDATED: 2026-03-01T00:10:00Z -->
<!-- NEXT_ID: CR-005 -->

## Open

### CR-004: Slack API Integration for Distributed Team Messaging
- **Status**: open
- **Priority**: high
- **Project**: global
- **Scope**: medium
- **Created**: 2026-03-01T00:10:00Z
- **Created By**: manager
- **Requested By**: owner
- **Description**: Add Slack as a real-time notification layer on top of the existing git-based queue system. The markdown queue files remain the source of truth (git-persisted, role-enforced); Slack provides instant delivery and a unified team activity feed. Addresses two gaps in the current system: (1) messages are only visible after a git commit, creating latency; (2) no real-time cross-session awareness.
- **Requirements**:
  - Maintain hybrid model: markdown queue files as source of truth, Slack as notification layer only
  - Create Slack workspace layout: `#ai-team` broadcast channel + one `#role-<name>` channel per role (7 total)
  - IP-1: `/send-message` also posts to recipient role's Slack channel
  - IP-2: `/update-task`, `/approve-task`, `/submit-for-review` post status changes to `#ai-team`
  - IP-3 (Phase 2): `/create-cr` and `/daily-report` post summary to `#ai-team`
  - IP-4 (Phase 3, optional): `/init-session` announces role online to `#ai-team`
  - Slack Bot Token and channel map stored as env vars (`SLACK_BOT_TOKEN`, channel map config)
  - Slack notifications must be non-blocking — failures must not break existing queue operations
  - `slack_notifier.py` utility wrapping Python `slack_sdk` with graceful degradation
  - Unit tests with mocked Slack API (no live Slack calls in test suite)
- **Phasing**:
  - Phase 1: IP-1 + IP-2 (queue message delivery + task status notifications) — core value
  - Phase 2: IP-3 (CR and daily report broadcasts)
  - Phase 3 (optional): Inbound Slack → queue injection
- **Implementation Scope**:
  - DevOp: Slack App creation, Bot OAuth scopes, channel setup, env var management
  - Architect: Design notifier interface and hook injection pattern
  - Developer: `slack_notifier.py` utility; inject hooks into 6 slash commands
  - Integrator: Unit tests with mocked Slack API

---

## In Progress

### CR-003: Luna + Context Graph Integration
- **Created**: 2026-02-28T19:00:00Z
- **Priority**: high
- **Requested By**: manager
- **Assigned To**: architect (design), developer (implementation), integrator (testing), devop (infrastructure)
- **Project**: context-graph
- **Branch**: `feature/CR-003-luna-cg-integration` (pending)
- **Status**: in_progress
- **Description**: Integrate Context Graph (LightRAG-based knowledge graph) into the Luna customer engagement platform. Adds structured memory, multi-hop reasoning (CGR3), decision tracking, and precedent search to Luna's AI capabilities. Uses HTTP microservice architecture — Luna calls LightRAG API server via REST (resolves Pydantic 1.x/2.x incompatibility).
- **Scope**: 5 integration points (conversation ingestion, KG-augmented AI suggestions, decision tracking, CGR3 for Insighter agent, precedent search for follow-ups). 15 developer tasks across 4 phases (~13 dev-days). New `cg_integration/` module in Luna codebase.
- **Tasks**: TASK-010 through TASK-027 (15 developer + 1 architect + 2 devop + 3 integrator tasks)
- **Progress**:
  - Phase 0 (Infrastructure): TASK-011 done, TASK-027 done
  - Phase 1 (Foundation): TASK-012 approved, TASK-013 approved, TASK-014 approved, TASK-015 approved, TASK-016 pending
  - Phase 2 (Luna Integration): TASK-017 through TASK-020 pending
  - Phase 3 (Configuration): TASK-021 through TASK-023 pending
  - Phase 4 (Testing): TASK-024 in progress, TASK-025 and TASK-026 pending
- **Design Document**: `projects/context-graph/docs/design_luna_integration.md`
- **Key Decision**: HTTP Microservice approach — Luna (Pydantic 1.x, conda `luna`) calls LightRAG API server (Pydantic 2.x, conda `lightrag`) on port 9621 via `httpx.AsyncClient`

---

## Completed

### CR-002: Runtime Environment Setup
- **Created**: 2026-02-28T15:00:00Z
- **Completed**: 2026-02-28T19:30:00Z
- **Priority**: high
- **Requested By**: manager
- **Assigned To**: devop (setup), developer (validation), integrator (testing)
- **Project**: context-graph
- **Status**: completed
- **Description**: Set up the local development environment for Context Graph development. Install dependencies, configure LLM/embedding models, create .env, and validate the ContextGraph SDK works end-to-end.
- **Tasks**: TASK-006 (done), TASK-007 (done), TASK-008 (approved), TASK-009 (approved)
- **Outcomes**:
  - Conda env `lightrag` created (Python 3.12.12) with LightRAG 1.4.10
  - Ollama models: qwen2.5:7b (LLM), nomic-embed-text (embeddings, 768 dims)
  - Runtime validation script created (3/6 steps pass — LLM timeout on heavy extraction is hardware constraint, not code bug)
  - 80/80 existing unit tests pass
- **Known Issue**: qwen2.5:7b times out on CG extraction (17.8 GiB RAM constraint). Non-blocking for CR-003 (HTTP approach).

---

### CR-001: Architecture Documentation
- **Created**: 2026-02-28T12:00:00Z
- **Completed**: 2026-02-28T19:55:00Z
- **Priority**: high
- **Requested By**: manager
- **Assigned To**: architect (docs), integrator (commit/merge)
- **Project**: context-graph
- **Branch**: `feature/CR-001-architecture-docs` (merged to `development`)
- **Status**: completed
- **Description**: Document the Context Graph (LightRAG fork) architecture comprehensively. Cover system overview, data model (contextual quadruples), CGR3 reasoning pipeline, storage backends, API architecture, and risk assessment.
- **Tasks**: TASK-001 (approved), TASK-002 (approved), TASK-003 (approved), TASK-004 (approved), TASK-005 (approved)
- **Outcomes**:
  - ARCHITECTURE.md: 1,242 lines, 14 sections covering full system architecture
  - Component diagram, ingestion/query data flows, key abstractions
  - CGR3 iterative reasoning pipeline documented with worked example
  - Storage backend matrix (11 backends), API route groups (30+ endpoints)
  - Risk assessment: code complexity, module coupling, error handling, tech debt
  - Committed to `feature/CR-001-architecture-docs` (40 files, 3,874 insertions)
  - Merged to `development` (merge commit `a2b7eb4`), 80/80 tests pass post-merge

---

## Closed

<!-- No closed change requests -->
