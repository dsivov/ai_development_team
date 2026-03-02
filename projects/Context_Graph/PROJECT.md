# Project: Context_Graph

## Overview
Context Graph is a **decision-aware knowledge graph system built on LightRAG** that extends standard triple-based knowledge graphs into contextual quadruples `(h, r, t, rc)`, where `rc` (RelationContext) captures the full decision lineage behind every relationship — who approved it, why, via which channel, under which policy, validity dates, and confidence scores.

**GitHub**: https://github.com/dsivov/Context_Graph

### Key Capabilities
- **RelationContext dataclass** — 11 fields capturing decision metadata (approved_by, approved_via, valid_from/until, policy_ref, provenance, confidence_score, decision_trace, etc.)
- **Two ingestion paths** — document extraction via LLM (`ainsert`) or real-time emission (`emit_decision_trace`)
- **CGR3 reasoning loop** — iterative multi-hop query (Retrieve → Rank → Reason, up to N iterations)
- **Precedent search** — semantic similarity over indexed decision traces
- **REST API server** — FastAPI with async Python SDK

## Status
- **State**: active
- **Created**: 2026-03-01
- **Last Updated**: 2026-03-01
- **Current Phase**: planning

## Team Assignments
- **Manager**: overall coordination and task tracking
- **Architect**: system design, architecture decisions, code review
- **Developer**: feature implementation and bug fixes
- **Integrator**: git operations, testing, dependency management
- **DevOp**: infrastructure, environment setup, deployment
- **Production Engineer**: release validation and main branch merges

## Branches
- Feature branches: `feature/CR-XXX-*`
- Development: `development`
- Production: `main`

## Technology Stack
- **Language**: Python 3.10+
- **Framework**: LightRAG (extended), FastAPI
- **LLM Providers**: OpenAI, Anthropic Claude, Ollama (pluggable)
- **Embedding**: text-embedding-3-large (OpenAI), nomic-embed-text (Ollama)
- **Storage (dev)**: NetworkXStorage (graph), NanoVectorDBStorage (vector), JsonKVStorage (KV)
- **Storage (prod)**: Neo4JStorage / PGVectorStorage / PGKVStorage (PostgreSQL)
- **Test Framework**: pytest (pytest-asyncio)
- **Build Tool**: uv / pip

## Key Files
- Architecture: `ARCHITECTURE.md`
- Tasks: `TASKS.md`
- Change Requests: `CHANGEREQUESTS.md`
- Changelog: `CHANGELOG.md`
- Design Docs: `docs/`
- Source: `src/` (team working files), upstream: `lightrag/` (GitHub repo)

## External Dependencies
- LightRAG (base framework — this project IS the fork/extension)
- OpenAI API or Anthropic API (LLM + embedding)
- Optional: PostgreSQL + pgvector, Neo4j, Ollama
