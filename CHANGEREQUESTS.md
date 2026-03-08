# Change Requests

<!-- LAST_UPDATED: 2026-03-08T21:00:00Z -->
<!-- NEXT_ID: CR-003 -->

## Open
<!-- No open change requests -->

## In Progress

### CR-002: SPUR Service — User Satisfaction Analysis
- **Status**: in_progress
- **Current Phase**: A (Infrastructure)
- **Priority**: high
- **Project**: LunaLocalDev
- **Scope**: large
- **Created**: 2026-03-08T20:45:00Z
- **Created By**: manager
- **Requested By**: architect
- **Design Document**: `projects/LunaLocalDev/docs/design_spur_service.md`
- **Description**: Build a standalone SPUR (Supervised Prompting for User satisfaction Rubrics) service that analyzes Luna conversations to determine why users are satisfied or dissatisfied. Uses DSPy for automatic prompt optimization and produces interpretable rubrics — named patterns scored individually — rather than opaque numeric scores. The service runs as a companion to Luna, reading conversation data via an adapter pattern.
- **Requirements**:
  - Standalone FastAPI service (port 8100) with its own MySQL database (`spur`, 7 tables)
  - Three DSPy pipeline phases: Pattern Extraction, Rubric Summarization, Satisfaction Scoring
  - REST API (~18 endpoints) for conversations, rubrics, scoring, and optimization
  - Conversation data source abstraction: standalone SPUR tables + Luna DB adapter (read-only)
  - Redis caching for rubrics and optimization state
  - Pydantic 2.0+ data models
  - Configurable LLM provider (Gemini 2.5 Pro default, Claude, GPT-4)
  - Unit tests with mocked LLM calls (no live API calls in test suite)
  - Schema migration scripts
- **Phasing** (recommended by Manager based on design review):
  - **Phase A**: Infrastructure — config, DB pool, schema migration, Pydantic models, health endpoint
  - **Phase B**: DSPy pipeline — PatternExtractor, RubricSummarizer, SatisfactionScorer modules + metrics
  - **Phase C**: Data access layer — SPUR repo, Luna adapter, rubric/score repositories
  - **Phase D**: REST API — conversation, rubric, scoring, optimization endpoints
  - **Phase E**: Redis caching, rate limiting, batch processing
  - **Phase F**: Integration testing, E2E tests
- **Risks**:
  - High LLM cost exposure (20 calls per scored conversation, optimization runs generate hundreds of calls)
  - Luna conversations lack satisfaction labels — labeling mechanism needed before rubric learning works
  - No authentication on REST API (design gap)
  - DSPy 2.6+ required — version-specific optimizer APIs
- **Dependencies**: CR-001 (complete), Luna backend running, MySQL, Redis, LLM API keys
- **Phase A Tasks**: TASK-007 through TASK-012

## Completed

### CR-001: Local Development Environment Setup
- **Status**: completed
- **Priority**: high
- **Project**: LunaLocalDev
- **Scope**: medium
- **Created**: 2026-03-02T14:05:00Z
- **Completed**: 2026-03-08T20:30:00Z
- **Created By**: manager
- **Requested By**: owner
- **Description**: Set up the complete local development environment for the Luna project on macOS. Luna originally runs on an AWS Ubuntu instance. This CR covers cloning both source repositories, configuring database access, and running both the backend application server and web UI server locally.
- **Tasks**: TASK-001 through TASK-006 (all approved)
- **Outcomes**:
  - Backend repo cloned (Python 3.10+ / FastAPI / Uvicorn on :2083)
  - UI repo cloned (Vue 3 / Vite on :8080)
  - MySQL 8.0 running in Docker (67 tables), Redis 7 running in Docker
  - Conda env `luna` (Python 3.10.19) with all dependencies
  - Backend server verified (HTTP 200, MySQL pool 20 connections)
  - UI server verified (node_modules installed, npm run dev ready)
  - Local setup guide created (248 lines, architecture diagram, known limitations)

## Closed
<!-- No closed change requests -->
