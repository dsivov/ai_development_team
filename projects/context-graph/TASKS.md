# Task Board — Context Graph

<!-- LAST_UPDATED: 2026-02-28T22:36:00Z -->
<!-- NEXT_ID: TASK-028 -->

## Pending

### TASK-016: Create ARQ Background Task for Batch Ingestion
- **CR**: CR-003
- **Assigned To**: developer
- **Priority**: medium
- **Phase**: 1 — Foundation
- **Depends On**: TASK-014
- **Created**: 2026-02-28T20:00:00Z
- **Description**: Create `cg_integration/cg_ingest_task.py` — an ARQ task registered in Luna's `arq_impl/app.py` that runs conversation ingestion in the background. Supports three trigger modes: on_close (when opportunity closes), periodic (every N hours), and manual (API-triggered). Task should be registered on a dedicated `cg_ingest` queue to avoid competing with existing ARQ tasks. See `docs/design_luna_integration.md` Section 4.4.
- **Acceptance Criteria**:
  - ARQ task registered and callable
  - Supports batch ingestion of multiple conversations
  - Runs on dedicated queue without impacting existing tasks
  - Configurable trigger modes per company

### TASK-017: Add KG Context Injection to AI Suggestion Generation
- **CR**: CR-003
- **Assigned To**: developer
- **Priority**: high
- **Phase**: 2 — Luna Integration
- **Depends On**: TASK-015
- **Created**: 2026-02-28T20:00:00Z
- **Description**: Modify Luna's `new_core/anthropic_chat.py` (and GPT/Gemini equivalents) to inject knowledge graph context into AI suggestion prompts. When `cg_ai_augmentation` is enabled for a company: query the KG for customer context via `query_kg()`, fetch precedents via `find_kg_precedents()`, and inject both into the system prompt as "KNOWLEDGE CONTEXT" and "SIMILAR PAST INTERACTIONS" sections. See `docs/design_luna_integration.md` Section 4.5.
- **Acceptance Criteria**:
  - KG context injected into AI prompts when feature enabled
  - Graceful fallback when KG is empty or query fails
  - Feature-flag gated per company (`cg_ai_augmentation`)
  - No impact on suggestion generation when disabled

### TASK-018: Add Decision Tracking to Opportunity Status Changes
- **CR**: CR-003
- **Assigned To**: developer
- **Priority**: medium
- **Phase**: 2 — Luna Integration
- **Depends On**: TASK-014
- **Created**: 2026-02-28T20:00:00Z
- **Description**: Modify `opportunity.py` status update methods to call `track_decision()` when opportunity status changes (Open → ClosedWon, ClosedLost, etc.) and on key business events (budget approvals, template sends). Record who made the decision, when, why, and the evidence. Gated by `cg_decision_tracking` feature flag. See `docs/design_luna_integration.md` Section 4.6.
- **Acceptance Criteria**:
  - Status changes emit decision traces to the KG
  - RelationContext includes agent/user, timestamp, reason
  - Feature-flag gated per company
  - No impact on opportunity workflow when disabled

### TASK-019: Add Knowledge Graph Tool to Insighter Agent
- **CR**: CR-003
- **Assigned To**: developer
- **Priority**: medium
- **Phase**: 2 — Luna Integration
- **Depends On**: TASK-015
- **Created**: 2026-02-28T20:00:00Z
- **Description**: Add a new ADK tool `query_knowledge_graph` to `insighter/tools.py`. The tool accepts a question and optional `use_cgr3` flag, queries the company's KG via `query_kg()` or `cgr3_query_kg()`, and returns a structured answer with evidence. This enables Insighter to answer "why" questions using entity-relationship reasoning. Gated by `cg_insighter_tool` feature flag. See `docs/design_luna_integration.md` Section 5.3.
- **Acceptance Criteria**:
  - New tool registered in Insighter agent's tool list
  - Standard and CGR3 query modes both functional
  - Returns structured dict with status, answer, and evidence
  - Feature-flag gated per company

### TASK-020: Add Precedent Lookup to Follow-up Automation
- **CR**: CR-003
- **Assigned To**: developer
- **Priority**: low
- **Phase**: 2 — Luna Integration
- **Depends On**: TASK-015
- **Created**: 2026-02-28T20:00:00Z
- **Description**: Modify follow-up automation (`followups/` daemon, `automation/reminders.py`) to query `find_kg_precedents()` before deciding how to handle a customer situation. Returns similar past decisions with outcomes so the system can apply institutional learning. See `docs/design_luna_integration.md` Section 3.2 (IP-5).
- **Acceptance Criteria**:
  - Follow-up evaluator queries precedents when available
  - Precedent results influence follow-up strategy
  - Graceful fallback when no precedents found
  - Feature-flag gated per company

### TASK-021: Create company_cg_config Database Table & Migration
- **CR**: CR-003
- **Assigned To**: developer
- **Priority**: medium
- **Phase**: 3 — Configuration
- **Depends On**: TASK-012
- **Created**: 2026-02-28T20:00:00Z
- **Description**: Create the `luna.company_cg_config` MySQL table and migration script. Fields: company (PK), enabled, auto_ingest, ai_augmentation, decision_tracking, ingest_trigger (enum), ingest_interval_hours, cgr3_max_iterations, created_at, updated_at. See `docs/design_luna_integration.md` Section 6.3.
- **Acceptance Criteria**:
  - Migration script creates table successfully
  - Schema matches design document specification
  - Default values set correctly (all features disabled by default)
  - Migration is reversible

### TASK-022: Add CG Feature Flags to Company Settings API
- **CR**: CR-003
- **Assigned To**: developer
- **Priority**: medium
- **Phase**: 3 — Configuration
- **Depends On**: TASK-021
- **Created**: 2026-02-28T20:00:00Z
- **Description**: Add Context Graph feature flags to Luna's company settings API. Expose CRUD endpoints for `company_cg_config` records, integrate with Luna's existing feature flag system (`feature_activation` table), and add environment variable support (`CG_ENABLED`, `CG_STORAGE_ROOT`, etc.). See `docs/design_luna_integration.md` Section 6.
- **Acceptance Criteria**:
  - API endpoints for reading/updating CG config per company
  - Feature flags integrated with Luna's existing system
  - Environment variables respected as defaults
  - Admin can enable/disable features per company

### TASK-023: Add REST Endpoints for CG Admin
- **CR**: CR-003
- **Assigned To**: developer
- **Priority**: low
- **Phase**: 3 — Configuration
- **Depends On**: TASK-015
- **Created**: 2026-02-28T20:00:00Z
- **Description**: Add optional REST admin endpoints for Context Graph debugging and monitoring: `POST /api/cg/{company}/ingest` (trigger ingestion), `POST /api/cg/{company}/query` (query KG), `POST /api/cg/{company}/cgr3` (CGR3 query), `GET /api/cg/{company}/precedents`, `POST /api/cg/{company}/decision`, `GET /api/cg/{company}/decisions/{entity}`. See `docs/design_luna_integration.md` Section 5.2.
- **Acceptance Criteria**:
  - All 6 admin endpoints functional
  - Proper authentication and authorization
  - Error handling with meaningful responses
  - Endpoints documented

### TASK-024: Unit Tests for cg_integration Module
- **CR**: CR-003
- **Assigned To**: integrator
- **Priority**: high
- **Phase**: 4 — Testing
- **Depends On**: TASK-015
- **Created**: 2026-02-28T20:00:00Z
- **Description**: Write comprehensive unit tests for all `cg_integration/` module components: `cg_config.py` (adapter functions), `cg_manager.py` (singleton, LRU, isolation), `cg_ingest.py` (ingestion, decision tracking), `cg_query.py` (all query modes). Use mocks for external dependencies (ContextGraph SDK, LLM APIs).
- **Acceptance Criteria**:
  - Test coverage for all public functions in cg_integration/
  - Tests for edge cases (empty KG, disabled features, LRU eviction)
  - All tests pass in CI environment
  - Mocks used for external dependencies

### TASK-025: Integration Tests — Ingestion & Query Round-Trip
- **CR**: CR-003
- **Assigned To**: integrator
- **Priority**: high
- **Phase**: 4 — Testing
- **Depends On**: TASK-016, TASK-017
- **Created**: 2026-02-28T20:00:00Z
- **Description**: Write integration tests that exercise the full ingestion → query round-trip: ingest a sample conversation, verify entities extracted, query the KG, verify meaningful results, test CGR3 reasoning, test decision tracking and precedent search. Use a lightweight storage backend (JSON/NetworkX).
- **Acceptance Criteria**:
  - End-to-end ingestion → query works
  - Entities and relations correctly extracted
  - CGR3 produces multi-hop answers
  - Decision traces are queryable

### TASK-026: E2E Test — Conversation to Augmented AI Suggestion
- **CR**: CR-003
- **Assigned To**: integrator
- **Priority**: medium
- **Phase**: 4 — Testing
- **Depends On**: TASK-017
- **Created**: 2026-02-28T20:00:00Z
- **Description**: Write an end-to-end test that simulates the full flow: customer conversation → KG ingestion → new message arrives → AI suggestion generated with KG context injected → verify suggestion includes knowledge from prior conversations. This validates the primary business value of the integration.
- **Acceptance Criteria**:
  - Full flow from conversation to KG-augmented suggestion works
  - AI prompt contains injected KG context
  - Suggestion quality demonstrably improved with context
  - Test is repeatable and deterministic

## In Progress

<!-- No tasks in progress -->

## In Review

### TASK-015: Implement KG Query, CGR3 & Precedent Search
- **CR**: CR-003
- **Assigned To**: developer
- **Priority**: high
- **Phase**: 1 — Foundation
- **Depends On**: TASK-013
- **Status**: review
- **Created**: 2026-02-28T20:00:00Z
- **Updated**: 2026-02-28T22:36:00Z
- **Description**: Implement `cg_integration/cg_query.py` with: (1) `query_kg(company, query, mode)` — standard KG query via `aquery()`, (2) `cgr3_query_kg(company, query, max_iterations, top_k)` — multi-hop CGR3 reasoning via `cgr3_query()`, (3) `find_kg_precedents(company, query_text, top_k, min_confidence)` — precedent search via `find_precedents()`, (4) `get_decision_trail(company, entity)` — decision history for an entity. See `docs/design_luna_integration.md` Section 5.1.
- **Acceptance Criteria**:
  - All 4 query functions work against a populated KG
  - CGR3 performs iterative reasoning with configurable iterations
  - Precedent search returns ranked results with confidence scores
  - Decision trail returns chronological decision history

### TASK-014: Implement Conversation Ingestion & Decision Tracking
- **CR**: CR-003
- **Assigned To**: developer
- **Priority**: high
- **Phase**: 1 — Foundation
- **Depends On**: TASK-013
- **Status**: review
- **Created**: 2026-02-28T20:00:00Z
- **Updated**: 2026-02-28T22:36:00Z
- **Description**: Implement `cg_integration/cg_ingest.py` with: (1) `ingest_conversation(company, opp_id)` — fetches conversation messages via `build_chat_no_wait()`, formats as document, calls `cg.ainsert()`, (2) `ingest_document(company, text, metadata)` — ingests arbitrary documents, (3) `track_decision(company, src, tgt, relation_type, context)` — calls `emit_decision_trace()` for status changes. See `docs/design_luna_integration.md` Sections 4.4 and 4.6.
- **Acceptance Criteria**:
  - `ingest_conversation` fetches and ingests a full conversation into KG
  - `ingest_document` ingests arbitrary text
  - `track_decision` records a decision event with full RelationContext
  - Returns extraction stats (entities, relations extracted)

## Testing

<!-- No tasks in testing -->

## Approved

### TASK-001: Document High-Level System Architecture
- **CR**: CR-001
- **Assigned To**: architect
- **Priority**: high
- **Created**: 2026-02-28T12:00:00Z
- **Approved**: 2026-02-28T18:00:00Z
- **Approved By**: manager
- **Notes**: ARCHITECTURE.md created (68KB, 14 sections). Component diagram, ingestion/query data flows, and key abstractions all documented. Excellent quality.

### TASK-002: Document Context Graph Data Model
- **CR**: CR-001
- **Assigned To**: architect
- **Priority**: high
- **Created**: 2026-02-28T12:00:00Z
- **Approved**: 2026-02-28T18:00:00Z
- **Approved By**: manager
- **Notes**: Section 10 covers quadruples, RelationContext (11 fields with categories), ContextNode/ContextEdge, extraction format, storage format per backend, and merge strategy.

### TASK-003: Document CGR3 Reasoning Pipeline
- **CR**: CR-001
- **Assigned To**: architect
- **Priority**: high
- **Created**: 2026-02-28T12:00:00Z
- **Approved**: 2026-02-28T18:00:00Z
- **Approved By**: manager
- **Notes**: Section 11 documents the full iterative pipeline with flow diagram, detailed step breakdown, prompt strategy table, and comparison with standard query modes. Includes worked example.

### TASK-004: Document Storage & API Architecture
- **CR**: CR-001
- **Assigned To**: architect
- **Priority**: medium
- **Created**: 2026-02-28T12:00:00Z
- **Approved**: 2026-02-28T18:00:00Z
- **Approved By**: manager
- **Notes**: Sections 12-13 cover backend matrix (11 backends), factory pattern, 13 storage instances, multi-tenant isolation, API route groups (30+ endpoints), JWT auth, and full config reference.

### TASK-009: Run Existing Unit Tests
- **CR**: CR-002
- **Assigned To**: integrator
- **Priority**: medium
- **Created**: 2026-02-28T15:00:00Z
- **Approved**: 2026-02-28T19:00:00Z
- **Approved By**: manager
- **Notes**: 80/80 tests passed (44 context graph + 36 API). Zero failures. 193 non-blocking deprecation warnings. Ran on Python 3.12.12 (3.14.3 incompatible per TASK-006).

### TASK-013: Implement CGManager Singleton with HTTP Connection Pool
- **CR**: CR-003
- **Assigned To**: developer
- **Priority**: high
- **Phase**: 1 — Foundation
- **Depends On**: TASK-012
- **Created**: 2026-02-28T20:00:00Z
- **Approved**: 2026-02-28T22:26:00Z
- **Approved By**: manager
- **Notes**: Architect reviewed and approved (22:25). Manager confirms. Singleton via get_manager() factory, LRU eviction via OrderedDict (max 50), per-company LIGHTRAG-WORKSPACE header isolation, context manager support, graceful shutdown. Tested: 11 PASS, 0 FAIL. Known caveat: LIGHTRAG-WORKSPACE not fully wired server-side yet — fine for local dev, noted for production multi-tenancy.

### TASK-012: Create cg_integration Module with HTTP Client Wrapper
- **CR**: CR-003
- **Assigned To**: developer
- **Priority**: high
- **Phase**: 1 — Foundation
- **Depends On**: TASK-027
- **Created**: 2026-02-28T20:00:00Z
- **Approved**: 2026-02-28T22:06:00Z
- **Approved By**: manager
- **Notes**: Architect reviewed and approved (22:05). Manager confirms. `CGHttpClient` wraps 11 LightRAG REST endpoints via httpx.AsyncClient. CGClientConfig with env-var defaults. Custom exceptions (CGHttpClientError, CGServiceUnavailable). Zero LightRAG/Pydantic 2.x imports. Tested: 6 PASS, 1 SKIP, 0 FAIL. All 4 acceptance criteria met.

### TASK-008: Create Runtime Validation Script
- **CR**: CR-002
- **Assigned To**: developer
- **Priority**: high
- **Depends On**: TASK-007
- **Created**: 2026-02-28T15:00:00Z
- **Approved**: 2026-02-28T21:10:00Z
- **Approved By**: manager
- **Notes**: Architect reviewed and approved (21:00). Manager confirms approval. Script validates 6 CG SDK operations. Steps 1/5/6 pass (init, decision trace, precedent search). Steps 2/3/4 fail due to infrastructure constraint (qwen2.5:7b timeout on 17.8 GiB RAM), not code bug. Script logic is correct. DevOp blocker Q-20260228-007 tracks resolution.

### TASK-010: Analyze Luna Project & Design Integration Architecture
- **CR**: CR-003
- **Assigned To**: architect
- **Priority**: high
- **Created**: 2026-02-28T19:00:00Z
- **Approved**: 2026-02-28T19:50:00Z
- **Approved By**: manager
- **Notes**: Integration design document (`docs/design_luna_integration.md`, ~765 lines, 11 sections). Luna analyzed: multi-tenant FastAPI platform, async MySQL, ARQ workers, Anthropic Claude primary LLM. 5 integration points designed (conversation ingestion, KG-augmented AI, decision tracking, CGR3 for Insighter, precedent search). 15 implementation tasks defined (TASK-012–TASK-026) across 4 phases (~13 dev-days). Comprehensive risk analysis. Excellent quality.

### TASK-005: Identify Architecture Risks & Improvement Opportunities
- **CR**: CR-001
- **Assigned To**: architect
- **Priority**: medium
- **Created**: 2026-02-28T12:00:00Z
- **Approved**: 2026-02-28T18:00:00Z
- **Approved By**: manager
- **Notes**: Section 14 identifies code complexity (40% in 3 files), module coupling risks, error handling issues (3 silent except:pass), test coverage gaps (60% untested), 9 tech debt items, 3-tier improvement plan, and 8 coding standards.

## Done

### TASK-027: Configure & Run LightRAG API Server as Sidecar Service
- **CR**: CR-003
- **Assigned To**: devop
- **Priority**: high
- **Phase**: 0 — Infrastructure
- **Created**: 2026-02-28T21:10:00Z
- **Completed**: 2026-02-28T21:40:00Z
- **Approved By**: manager
- **Notes**: LightRAG API server running on localhost:9621 in lightrag conda env. Health check verified, API endpoints functional (query, insert). API key: `lightrag-dev-key-2026`. Startup script at `/home/dsivov/Work/LightRAG/start_api_server.sh`. Developer unblocked for Phase 1.

### TASK-011: Luna Environment Setup
- **CR**: CR-003
- **Assigned To**: devop
- **Priority**: high
- **Created**: 2026-02-28T19:00:00Z
- **Completed**: 2026-02-28T20:30:00Z
- **Approved By**: manager
- **Notes**: Conda env "luna" created with Python 3.10.18. All Luna dependencies installed. CRITICAL finding: Pydantic 1.x (Luna) vs 2.x (LightRAG) incompatibility — cannot share env. Architect resolved via HTTP Microservice approach (Q-20260228-023). Both envs verified working independently.

### TASK-006: Install uv & Sync Project Dependencies
- **CR**: CR-002
- **Assigned To**: devop
- **Priority**: high
- **Created**: 2026-02-28T15:00:00Z
- **Completed**: 2026-02-28T16:30:00Z
- **Notes**: Used conda env "lightrag" with Python 3.12.12 (Python 3.14.3 incompatible). All dependencies installed.

### TASK-007: Pull Ollama LLM Model & Configure .env
- **CR**: CR-002
- **Assigned To**: devop
- **Priority**: high
- **Created**: 2026-02-28T15:00:00Z
- **Completed**: 2026-02-28T16:30:00Z
- **Notes**: Pulled qwen2.5:7b for LLM, nomic-embed-text for embeddings (768 dims). .env configured with USE_CONTEXT_GRAPH=true, Ollama backends, JSON/NetworkX/NanoVectorDB storage.

## Blocked

<!-- No blocked tasks -->
