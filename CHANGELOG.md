# Changelog

All notable changes to projects managed by this team will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added — Context Graph Project (CR-003)
- **cg_integration module** — New Luna integration module for Context Graph (Phase 1 Foundation):
  - `cg_http_client.py` — Async HTTP client wrapping 11 LightRAG REST endpoints via `httpx.AsyncClient`. Custom exceptions, connection pooling, env-var configuration. Zero LightRAG/Pydantic 2.x imports. (TASK-012)
  - `cg_manager.py` — CGManager singleton with LRU cache (OrderedDict, max 50 companies), per-company HTTP connection pool, `LIGHTRAG-WORKSPACE` header for multi-tenant isolation, context manager support, graceful shutdown. (TASK-013)
  - `cg_ingest.py` — Conversation ingestion (`ingest_conversation`, `ingest_document`) and decision tracking (`track_decision`). `RelationContext` dataclass with 11 fields. Accepts pre-fetched messages for Luna decoupling. (TASK-014)
  - `cg_query.py` — KG query (`query_kg`), CGR3 multi-hop reasoning (`cgr3_query_kg`), precedent search (`find_kg_precedents`), decision trail (`get_decision_trail`). Field normalization for API variants, chronological sorting. (TASK-015)
- **LightRAG API server sidecar** — Configured and running on `localhost:9621` (conda `lightrag` env, Python 3.12). FastAPI server with qwen2.5:7b LLM and nomic-embed-text embeddings. Startup script at `/home/dsivov/Work/LightRAG/start_api_server.sh`. (TASK-027)
- **Luna environment** — Conda env `luna` (Python 3.10.18) with all Luna dependencies. Identified Pydantic 1.x/2.x incompatibility leading to HTTP microservice architecture. (TASK-011)
- **Luna integration design** — `design_luna_integration.md` (~765 lines, 11 sections). 5 integration points, 15 implementation tasks across 4 phases, risk analysis. (TASK-010)

### Added — Context Graph Project (CR-002)
- **Runtime validation script** — `validate_runtime.py` exercising 6 ContextGraph SDK operations (init, insert, query, CGR3, decision trace, precedent search). 3/6 pass (LLM timeout is hardware constraint). (TASK-008)
- **Development environment** — Conda `lightrag` env (Python 3.12.12), LightRAG 1.4.10, Ollama models, `.env` configuration. (TASK-006, TASK-007)
- **Test validation** — 80/80 existing unit tests pass (44 context graph + 36 API). (TASK-009)

### Added — Context Graph Project (CR-001)
- **ARCHITECTURE.md** — Comprehensive architecture documentation (1,242 lines, 14 sections). System overview, contextual quadruples data model, CGR3 reasoning pipeline, storage backends (11), API architecture (30+ endpoints), risk assessment, coding standards. (TASK-001 through TASK-005)
- **Project scaffolding** — Task board, queue files, skills framework (18 skills across 6 roles)
- Merged to `development` branch (commit `a2b7eb4`, 40 files, 3,874 insertions)

### Added — Team Framework
- Initial AI Development Team framework setup (6 roles, queue communication, task workflow)

### Changed

### Fixed

### Removed
