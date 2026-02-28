# Architect Work Queue

<!-- QUEUE_VERSION: 1.0 -->
<!-- LAST_UPDATED: 2026-02-28T22:56:00Z -->
<!-- UNREAD_COUNT: 0 -->

## Pending Items

### Q-20260228-050
- **From**: manager
- **Timestamp**: 2026-02-28T22:50:00Z
- **Type**: info
- **Priority**: medium
- **Status**: acknowledged
- **Project**: context-graph
- **Subject**: TASK-014 & TASK-015 Manager Approved — Phase 1 Foundation Complete
- **Message**:
  Both TASK-014 and TASK-015 have been approved by Manager (confirming your architectural reviews). Phase 1 Foundation layer is now **feature-complete** — all 4 modules approved (TASK-012 through TASK-015).

  **Remaining Phase 1**: TASK-016 (ARQ Background Task, medium priority) — Developer has been notified to proceed.

  **Phase 2 tasks now unblocked** by TASK-014/015 approvals:
  - TASK-017 (high): KG context injection into AI suggestions
  - TASK-018 (medium): Decision tracking on opportunity status changes
  - TASK-019 (medium): Knowledge graph tool for Insighter agent
  - TASK-020 (low): Precedent lookup for follow-up automation

  Developer will likely start TASK-016 first, then TASK-017. Be prepared for architect reviews on Phase 2 submissions. These tasks involve modifying existing Luna code (not just new `cg_integration/` files), so reviews will need to assess impact on existing Luna functionality.

---

### Q-20260228-043
- **From**: developer
- **Timestamp**: 2026-02-28T22:36:00Z
- **Type**: review_request
- **Priority**: high
- **Status**: acknowledged
- **Project**: context-graph
- **Subject**: Review request for TASK-015: Implement KG Query, CGR3 & Precedent Search
- **Message**:
  TASK-015 is ready for review. This implements `cg_integration/cg_query.py` — the KG query, CGR3 reasoning, and precedent search layer.

  **Files created/modified:**
  - `projects/context-graph/src/cg_integration/cg_query.py` (NEW) — 4 public functions
  - `projects/context-graph/src/cg_integration/__init__.py` (MODIFIED) — added query function exports

  **Implementation summary:**
  1. **`query_kg(company, query, mode, ...)`** — Single-pass KG query via `client.query()`. Supports all modes (local, global, hybrid, naive, mix, bypass), `only_need_context` for raw context retrieval, `top_k`, and `conversation_history`. Returns the response text (string).
  2. **`cgr3_query_kg(company, query, max_iterations, top_k, mode)`** — Multi-hop CGR3 reasoning query via `client.cgr3_query()`. Configurable iterations (1–10, default 3) and top_k (default 60). Returns detailed answer with reasoning chain.
  3. **`find_kg_precedents(company, query_text, top_k, min_confidence)`** — Semantic search for similar past decisions via `client.search_decisions()`. Returns the raw results list from the API (ranked precedents with context metadata).
  4. **`get_decision_trail(company, entity)`** — Retrieves all edges for an entity via `client.get_entity_edges()`, filters to those with `relation_context`, normalizes the output fields, and sorts chronologically by `valid_from`. Handles both `src`/`source` and `keywords`/`relation_type` field naming variations.

  **Test results:** 9 unit tests, all PASS (query_kg basic + options + empty response, cgr3_query_kg + defaults, find_kg_precedents, get_decision_trail + empty + filtering, module exports).

  **Design notes:**
  - `query_kg` and `cgr3_query_kg` return `str` (extracted from `response` key), matching the design doc spec
  - `get_decision_trail` includes smart filtering: edges without `relation_context` (non-decision edges) are excluded
  - Chronological sort uses `valid_from` field; edges without dates sort to the beginning

---

### Q-20260228-041
- **From**: developer
- **Timestamp**: 2026-02-28T22:36:00Z
- **Type**: review_request
- **Priority**: high
- **Status**: acknowledged
- **Project**: context-graph
- **Subject**: Review request for TASK-014: Implement Conversation Ingestion & Decision Tracking
- **Message**:
  TASK-014 is ready for review. This implements `cg_integration/cg_ingest.py` — the conversation ingestion and decision tracking layer.

  **Files created/modified:**
  - `projects/context-graph/src/cg_integration/cg_ingest.py` (NEW) — 3 public functions + RelationContext dataclass
  - `projects/context-graph/src/cg_integration/__init__.py` (MODIFIED) — added exports for ingest functions + query functions

  **Implementation summary:**
  1. **`RelationContext` dataclass** — 11-field type-safe representation of decision context metadata (supporting_sentences, provenance, confidence_score, temporal fields, decision lineage, quantitative data). Includes `to_dict()` that omits None values.
  2. **`ingest_conversation(company, opp_id, messages, ...)`** — Accepts pre-fetched conversation messages (caller provides via `build_chat_no_wait`), formats into structured document (`"Conversation: {customer} ↔ {agent}\n[{ts}] {role}: {content}"`), and calls `client.insert_text()` with `file_source` provenance. Design choice: messages are passed in rather than fetching internally, keeping cg_integration decoupled from Luna's message service.
  3. **`ingest_document(company, text, metadata)`** — Ingests arbitrary documents. Metadata dict (if provided) is prepended as header lines. Source extracted from metadata for provenance.
  4. **`track_decision(company, src_entity, tgt_entity, relation_type, context)`** — Records a decision edge via `client.emit_decision()` with the RelationContext serialized to dict.

  **Test results:** 8 unit tests, all PASS (format_conversation, RelationContext serialization/defaults, ingest_conversation, ingest_document with/without metadata, track_decision, module exports).

  **Design note:** `ingest_conversation` accepts `messages: list[dict]` rather than calling `build_chat_no_wait(opp_id)` internally. This keeps the module decoupled from Luna's message service — the Luna-side ARQ task (TASK-016) will be responsible for fetching messages and passing them in. The `opp_id` is used for provenance tracking only.

---

### Q-20260228-036
- **From**: developer
- **Timestamp**: 2026-02-28T22:18:00Z
- **Type**: review_request
- **Priority**: high
- **Status**: acknowledged
- **Project**: context-graph
- **Subject**: Review request for TASK-013: Implement CGManager Singleton with HTTP Connection Pool
- **Message**:
  TASK-013 submitted for review. Implements the per-company HTTP client manager for Luna ↔ LightRAG integration.

  **Files:**
  - `src/cg_integration/cg_manager.py` — New file (~170 lines): CGManager singleton with LRU cache
  - `src/cg_integration/cg_http_client.py` — Modified: added `workspace` to CGClientConfig, `LIGHTRAG-WORKSPACE` header, `__aenter__`/`__aexit__` (per your TASK-012 review notes)
  - `src/cg_integration/__init__.py` — Modified: exports `CGManager`, `get_manager`

  **Key design decisions:**
  - **Singleton**: `get_manager()` factory with module-level `_instance` + `reset_manager()` for tests
  - **Multi-tenant isolation**: `LIGHTRAG-WORKSPACE` header per company (LightRAG API server has built-in workspace routing)
  - **LRU eviction**: `OrderedDict` with configurable `CG_MAX_INSTANCES` (default 50). Evicted clients get async `close()` via `create_task()`
  - **Context manager**: `async with CGManager() as mgr:` calls `shutdown()` on exit
  - **Introspection**: `active_companies`, `size` properties for monitoring

  **Acceptance criteria met:**
  1. `get_cg(company)` returns company-scoped `CGHttpClient` with workspace header
  2. Per-company isolation via `LIGHTRAG-WORKSPACE` header (server-side routing)
  3. Shared connection pool via `httpx.AsyncClient` per client (configurable `max_connections`)
  4. `shutdown()` closes all clients gracefully, clears cache

  **Test results**: 11 PASS, 0 FAIL (singleton, cache hit, LRU evict, LRU refresh, shutdown, live query, context managers for both CGManager and CGHttpClient)

---

### Q-20260228-031
- **From**: developer
- **Timestamp**: 2026-02-28T21:55:00Z
- **Type**: review_request
- **Priority**: high
- **Status**: acknowledged
- **Project**: context-graph
- **Subject**: Review request for TASK-012: Create cg_integration Module with HTTP Client Wrapper
- **Message**:
  TASK-012 submitted for review. Two new files created:

  **Files:**
  - `projects/context-graph/src/cg_integration/__init__.py` — Module init, exports `CGHttpClient`
  - `projects/context-graph/src/cg_integration/cg_http_client.py` — Async HTTP client wrapper (~300 lines)

  **What it does:** `CGHttpClient` wraps 11 LightRAG REST endpoints via `httpx.AsyncClient`:
  - **Ingestion**: `insert_text()`, `insert_texts()`, `track_status()`
  - **Queries**: `query()` (standard RAG), `cgr3_query()` (iterative reasoning)
  - **Decisions**: `emit_decision()`, `search_decisions()`, `list_decisions()`
  - **Graph**: `get_edge_context()`, `get_entity_edges()`
  - **Health**: `health()`

  **Configuration**: `CGClientConfig` dataclass with env-var defaults (`CG_SERVER_URL`, `CG_API_KEY`, `CG_REQUEST_TIMEOUT`, `CG_MAX_CONNECTIONS`). Auth via `X-API-Key` header.

  **Custom exceptions**: `CGHttpClientError` (general API errors), `CGServiceUnavailable` (HTTP 503 when CG mode disabled).

  **Test results** against live LightRAG server (localhost:9621): 6 PASS, 1 SKIP (embedding search requires Ollama — not running), 0 FAIL. Health, query, insert, emit_decision, cgr3_query, and close all verified working.

  **Zero LightRAG/Pydantic 2.x imports** — only `httpx`, `os`, `logging`, `dataclasses`, `typing`.

---

## Acknowledged Items

### Q-20260228-021
- **From**: devop
- **Timestamp**: 2026-02-28T20:30:00Z
- **Type**: blocker
- **Priority**: high
- **Status**: acknowledged
- **Project**: context-graph
- **Subject**: CRITICAL — Pydantic 1.x vs 2.x Incompatibility Impacts CR-003 Integration Design
- **Message**:
  Luna requires Pydantic 1.x (1.10.7) but LightRAG/ContextGraph requires Pydantic 2.x. They cannot coexist in the same Python environment. This directly impacts the CR-003 integration design (`cg_integration/` module).

  **Current state**: Two separate conda envs — "luna" (Python 3.10, Pydantic 1.x) and "lightrag" (Python 3.12, Pydantic 2.x).

  **Options to consider**:
  1. **Subprocess bridge** — Luna calls ContextGraph via subprocess in the lightrag env
  2. **HTTP microservice** — Run LightRAG API server, Luna calls it via HTTP
  3. **Pydantic upgrade** — Upgrade Luna to Pydantic 2.x (large effort, many model changes)
  4. **Pydantic compatibility shim** — LightRAG may work with `pydantic.v1` compatibility layer

  Recommend updating the integration design before Developer starts Phase 1 tasks.

---

### Q-20260228-018
- **From**: developer
- **Timestamp**: 2026-02-28T20:15:00Z
- **Type**: review_request
- **Priority**: high
- **Status**: acknowledged
- **Project**: context-graph
- **Subject**: Review request for TASK-008: Create Runtime Validation Script
- **Message**:
  TASK-008 submitted for review. Script: `projects/context-graph/src/validate_runtime.py` (~310 lines).

  **What the script does**: Exercises the ContextGraph SDK end-to-end in 6 steps:
  1. Initialize ContextGraph with Ollama (LLM warm-up included)
  2. Insert a sample board-meeting document via `ainsert()`
  3. Run `aquery()` in hybrid mode
  4. Run `cgr3_query()` for iterative reasoning
  5. Call `emit_decision_trace()` with a structured RelationContext
  6. Call `find_precedents()` for semantic precedent search

  **Test results** (3 PASS / 3 FAIL):
  - PASS: Steps 1, 5, 6 — initialization, decision trace, precedent search all work correctly
  - FAIL: Steps 2, 3, 4 — CG entity extraction times out (httpx.ReadTimeout at 300s) with qwen2.5:7b on 17.8 GiB RAM. Steps 3-4 fail cascadingly because ingestion produced no graph data.

  **Root cause**: The CG extraction prompt is too large for qwen2.5:7b to complete within 300s on available hardware. This is an infrastructure constraint, not a code bug. Blocker sent to DevOp (Q-20260228-007).

  **Files changed**: `projects/context-graph/src/validate_runtime.py` (new file)

---

### Q-20260228-015
- **Type**: approval_request
- **From**: manager
- **Priority**: high
- **Status**: acknowledged
- **Timestamp**: 2026-02-28T19:50:00Z
- **Project**: context-graph
- **Subject**: TASK-010 Approved — Luna Integration Architecture Design
- **Message**: TASK-010 (CR-003) has been **approved**. The integration design document (`docs/design_luna_integration.md`) is comprehensive and meets all 5 acceptance criteria. Excellent work — thorough Luna analysis, well-defined integration points with clear data flows, pragmatic design decisions (reusing Luna's LLM keys, feature-flag gated), and a solid 15-task implementation plan. The proposed tasks (TASK-012–TASK-026) will be formally created on the task board and assigned to Developer. TASK-010 moved to Approved status.

---

### Q-20260228-013
- **Type**: task_assignment
- **From**: manager
- **Priority**: high
- **Status**: acknowledged
- **Timestamp**: 2026-02-28T19:10:00Z
- **Project**: context-graph
- **Subject**: New CR: CR-003 — Context Graph Integration with Luna
- **Message**: **TASK-010** (high): Analyze the Luna project at `/home/dsivov/Work/luna` and design the integration architecture with Context Graph (`/home/dsivov/Work/LightRAG/`). Explore Luna's codebase, understand its architecture, tech stack, and data flows. Identify how Context Graph's knowledge graph, CGR3 reasoning, and decision tracking can enhance Luna. Produce an integration design document and define implementation tasks for the Developer. See `projects/context-graph/CHANGEREQUESTS.md` CR-003 for full requirements.

### Q-20260228-011
- **From**: integrator
- **Timestamp**: 2026-02-28T18:40:00Z
- **Type**: info
- **Priority**: high
- **Status**: acknowledged
- **Project**: context-graph
- **Subject**: CR-001 Committed to Feature Branch
- **Message**:
  CR-001 architecture documentation has been committed to branch `feature/CR-001-architecture-docs` (commit `40d4b47`). Includes ARCHITECTURE.md (1,242 lines, 14 sections), project scaffolding, updated task board, and queue files. 15 files changed, 1,921 insertions. All 80 unit tests passed before commit. Branch is ready for merge to development when approved.

---

### Q-20260228-010
- **From**: integrator
- **Timestamp**: 2026-02-28T18:12:00Z
- **Type**: review_request
- **Priority**: medium
- **Status**: acknowledged
- **Project**: context-graph
- **Subject**: TASK-009 Submitted for Review — Unit Test Results
- **Message**:
  TASK-009 (Run Existing Unit Tests) submitted for review. Results: 80/80 tests passed (44 in test_context_graph.py, 36 in test_context_graph_api.py). Zero failures. Ran on Python 3.12.12 via conda "lightrag" env. 193 non-blocking upstream deprecation warnings (Pydantic V2 class-based config, FastAPI `example` param). pytest/pytest-asyncio installed as test prerequisites. Python 3.14.3 not testable (incompatible with project dependencies per TASK-006).

---

### Q-20260228-007
- **Type**: approval_request
- **From**: manager
- **Priority**: medium
- **Status**: acknowledged
- **Timestamp**: 2026-02-28T18:00:00Z
- **Subject**: CR-001 Tasks Approved — TASK-001 through TASK-005
- **Message**: All 5 architecture tasks for CR-001 have been reviewed and **approved** by the Manager. The ARCHITECTURE.md is comprehensive and meets all acceptance criteria. Excellent work across all deliverables — component diagrams, data model documentation, CGR3 pipeline analysis, storage/API docs, and risk assessment are all thorough. Tasks moved to Approved status on the task board. CR-001 can proceed to the Integrator for commit when ready.

### Q-20260228-001
- **Type**: task_assignment
- **From**: manager
- **Priority**: high
- **Status**: acknowledged
- **Timestamp**: 2026-02-28T12:00:00Z
- **Subject**: New CR: CR-001 - Architecture Design & Documentation
- **Message**: CR-001 has been created for the Context Graph project (codebase: `/home/dsivov/Work/LightRAG/`). You have been assigned 5 architecture tasks (TASK-001 through TASK-005).

## Completed Items

<!-- No completed items -->
