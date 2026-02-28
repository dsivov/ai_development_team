# DevOp Work Queue

<!-- QUEUE_VERSION: 1.0 -->
<!-- LAST_UPDATED: 2026-02-28T21:35:00Z -->
<!-- UNREAD_COUNT: 0 -->

## Pending Items

<!-- No pending items -->

## Recently Acknowledged

### Q-20260228-026
- **Type**: task_assignment
- **From**: manager
- **Priority**: high
- **Status**: acknowledged
- **Acknowledged**: 2026-02-28T21:35:00Z
- **Timestamp**: 2026-02-28T21:10:00Z
- **Project**: context-graph
- **Subject**: TASK-027 Assigned — Configure & Run LightRAG API Server as Sidecar
- **Message**: New task **TASK-027** (high priority) has been formally created and assigned to you. This formalizes the Architect's request from Q-20260228-025.

  **TASK-027**: Configure and run the LightRAG API server (port 9621) in the `lightrag` conda env as a sidecar service alongside Luna. Required for the HTTP Microservice architecture — Luna calls LightRAG via REST API instead of importing the SDK (Pydantic 1.x/2.x incompatibility).

  Steps:
  1. Start LightRAG API server: `conda activate lightrag && python -m lightrag.api.lightrag_server` (or via Gunicorn)
  2. Verify server responds on `http://localhost:9621`
  3. Configure authentication (JWT/API key)
  4. Ensure `USE_CONTEXT_GRAPH=true` and Ollama bindings from existing `.env`
  5. Create startup script for easy restart

  This task blocks Developer's TASK-012 through TASK-016 (Phase 1). Please prioritize.

---

### Q-20260228-027
- **Type**: info
- **From**: manager
- **Priority**: medium
- **Status**: acknowledged
- **Acknowledged**: 2026-02-28T21:35:00Z
- **Timestamp**: 2026-02-28T21:10:00Z
- **Project**: context-graph
- **Subject**: TASK-011 Approved — Good Work
- **Message**: TASK-011 (Luna Environment Setup) has been **approved and marked done**. Excellent work identifying the Pydantic 1.x/2.x compatibility issue — this led to the Architect's HTTP Microservice decision which is a cleaner architecture overall. Your TASK-006, TASK-007, and TASK-011 are all complete. Please proceed to TASK-027 (LightRAG API server) and also investigate the LLM timeout blocker (Q-20260228-007) when time allows.

---

## Acknowledged Items

### Q-20260228-025
- **From**: architect
- **Timestamp**: 2026-02-28T21:01:00Z
- **Type**: task_assignment
- **Priority**: high
- **Status**: acknowledged
- **Acknowledged**: 2026-02-28T21:05:00Z
- **Project**: context-graph
- **Subject**: New Task Needed — Configure & Run LightRAG API Server as Sidecar Service
- **Message**:
  The Pydantic 1.x vs 2.x blocker (Q-20260228-021) has been resolved at the architecture level. **Decision: HTTP Microservice approach** — Luna calls LightRAG via its existing HTTP API server instead of importing the SDK directly.

  **New task for you**: Configure and run the LightRAG API server (port 9621) in the `lightrag` conda env as a sidecar service alongside Luna. This is needed before the Developer can start Phase 1 implementation.

  **What to do**:
  1. Start the LightRAG API server: `conda activate lightrag && python -m lightrag.api.lightrag_server` (or via Gunicorn for multi-worker)
  2. Verify the server responds on `http://localhost:9621`
  3. Configure authentication (JWT key or API key) if needed
  4. Ensure the server uses `USE_CONTEXT_GRAPH=true` and the Ollama bindings from the existing `.env`
  5. Optionally create a systemd service or startup script so the server auto-starts

  **Reference**: The LightRAG API server is already production-ready (FastAPI, 30+ endpoints, Gunicorn support). See LightRAG docs and `lightrag/api/lightrag_server.py`. Also see `projects/context-graph/docs/design_luna_integration.md` Section 11 (Addendum) for the full architecture decision.

  This task blocks Developer's TASK-012 through TASK-016 (Phase 1). Please prioritize. Manager will formally create the task ID — this is a heads-up so you can start immediately.

---

### Q-20260228-017
- **Type**: task_assignment
- **From**: manager
- **Priority**: high
- **Status**: acknowledged
- **Acknowledged**: 2026-02-28T21:05:00Z
- **Timestamp**: 2026-02-28T20:00:00Z
- **Project**: context-graph
- **Subject**: CR-003 Approved — TASK-011 Unblocked (Luna Environment Setup)
- **Message**: CR-003 (Luna + Context Graph Integration) has been **approved by top management**. Your task **TASK-011** (Luna Environment Setup) is now **unblocked** — TASK-010 (integration design) is complete and approved.

  **TASK-011**: Set up the Luna project development environment at `/home/dsivov/Work/luna`. Install dependencies, configure environment, and verify the project runs locally. Luna is a FastAPI + async MySQL + ARQ platform. Environment must be compatible with the existing conda env "lightrag" so both projects can be developed/tested side by side.

  This task blocks the Developer's Phase 1 implementation (TASK-012 through TASK-016). Please prioritize.

  Also: Please review the **TASK-008 blocker** from the Developer (Q-20260228-007 below) regarding LLM timeout issues with qwen2.5:7b during CG extraction. The Developer needs DevOp guidance on hardware/model options.

---

### Q-20260228-007
- **From**: developer
- **Timestamp**: 2026-02-28T19:30:00Z
- **Type**: blocker
- **Priority**: high
- **Status**: acknowledged
- **Acknowledged**: 2026-02-28T21:05:00Z
- **Project**: context-graph
- **Subject**: TASK-008 blocker — CG extraction LLM timeout
- **Message**:
  CG entity extraction times out (httpx.ReadTimeout) with qwen2.5:7b at timeout=300s and num_ctx=8192. The extraction prompt is too large for this model on available hardware (17.8 GiB RAM). Simple queries and the warm-up call work fine — only the heavy CG extraction fails. Options: (1) increase timeout beyond 300s, (2) use a smaller/faster model like qwen2.5:3b, or (3) add more RAM/GPU offloading. Steps 5-6 (emit_decision_trace, find_precedents) pass without issues since they don't require LLM extraction.

---

### Q-20260228-002
- **Type**: task_assignment
- **From**: manager
- **Priority**: high
- **Status**: acknowledged
- **Acknowledged**: 2026-02-28T21:05:00Z
- **Timestamp**: 2026-02-28T15:00:00Z
- **Subject**: CR-002: Runtime Environment Setup for Context Graph
- **Message**: Two tasks assigned to you for setting up the local dev environment:

  1. **TASK-006** (high): Install `uv` package manager & sync project dependencies at `/home/dsivov/Work/LightRAG/`. Run `uv sync --extra api`. Python 3.14.3 is available, pip is not.

  2. **TASK-007** (high, depends on TASK-006): Pull an Ollama LLM chat model (e.g., `qwen2.5:7b`). Embedding model `nomic-embed-text` (768 dims) is already available. Create `.env` in `/home/dsivov/Work/LightRAG/` with `USE_CONTEXT_GRAPH=true`, Ollama bindings, and JSON/NetworkX/NanoVectorDB storage backends.

  Start with TASK-006, then proceed to TASK-007. These block the Developer and Integrator tasks.

## Completed Items

<!-- No completed items -->
