# Integration Design: Luna + Context Graph

<!-- CR: CR-003 | TASK: TASK-010 | Author: Architect | Date: 2026-02-28 -->

## 1. Executive Summary

This document defines the integration architecture between **Luna** (a multi-tenant customer engagement platform) and **Context Graph** (an extension of LightRAG that enriches knowledge graphs with contextual quadruples). The integration augments Luna's existing AI capabilities with structured knowledge graphs, temporal reasoning, decision tracking, and multi-hop CGR3 reasoning — enabling richer, evidence-based customer interactions.

### Key Value Propositions

| Capability | What Luna Gets | How Context Graph Delivers It |
|------------|----------------|-------------------------------|
| **Conversation Memory** | AI agents recall facts from past conversations across opportunities | KG entities/relations extracted from chat history |
| **Decision Audit Trail** | Traceable record of who approved what, when, and why | `emit_decision_trace()` with full `RelationContext` |
| **Temporal Reasoning** | "What changed since last quarter?" queries | `valid_from`/`valid_until` on RelationContext |
| **Precedent Lookup** | "Have we handled this scenario before?" | `find_precedents()` semantic search on decision edges |
| **Multi-Hop Reasoning** | Complex queries spanning multiple entities/relationships | CGR3 Retrieve-Rank-Reason iterative pipeline |
| **Cross-Customer Insights** | Patterns across customers within a company tenant | Company-scoped KG with aggregated relations |

---

## 2. System Landscape

### 2.1 Luna Architecture (Summary)

```
┌─────────────────────────────────────────────────────────────────┐
│                            LUNA                                  │
│                                                                  │
│  ┌─────────┐  ┌──────────────┐  ┌─────────────┐  ┌──────────┐ │
│  │ FastAPI  │  │ ARQ Workers  │  │  Insighter   │  │ AI Core  │ │
│  │ :2083    │  │ (7 queues)   │  │ (ADK Agent)  │  │ (LLMs)   │ │
│  └────┬─────┘  └──────┬───────┘  └──────┬───────┘  └────┬─────┘ │
│       │               │                 │                │       │
│  ┌────┴───────────────┴─────────────────┴────────────────┴─────┐ │
│  │                    Service Layer                             │ │
│  │  opportunity.py │ message_service.py │ company_ai_config.py │ │
│  └────────────────────────────┬────────────────────────────────┘ │
│                               │                                  │
│  ┌────────────────────────────┴────────────────────────────────┐ │
│  │  MySQL (RDS)  │  Redis  │  Redshift  │  pgvector/Weaviate  │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

**Key Characteristics:**
- Multi-tenant (company as isolation key)
- Async-first (FastAPI + aiomysql + ARQ)
- Multi-LLM (Anthropic Claude primary, GPT/Gemini/Deepseek fallbacks)
- Event-driven (webhook → ARQ job → processing → notification)
- Existing RAG: PostgresML/Korvus with OpenAI embeddings (doc search only)

### 2.2 Context Graph Architecture (Summary)

```
┌─────────────────────────────────────────────────────────────────┐
│                       CONTEXT GRAPH (LightRAG)                   │
│                                                                  │
│  ┌──────────────┐  ┌──────────┐  ┌─────────────┐               │
│  │ ContextGraph │  │  CGR3     │  │ Decision    │               │
│  │ (SDK class)  │  │  Engine   │  │ Tracker     │               │
│  └──────┬───────┘  └────┬─────┘  └──────┬──────┘               │
│         │               │               │                        │
│  ┌──────┴───────────────┴───────────────┴──────────────────────┐ │
│  │  Pluggable Storage (KV, Vector, Graph, DocStatus)           │ │
│  │  NetworkX │ NanoVectorDB │ JSON/Pickle │ + 19 backends      │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                  │
│  Core Concepts:                                                  │
│  • Quadruples: (head, relation, tail, RelationContext)           │
│  • RelationContext: 11 fields (temporal, decision, provenance)   │
│  • CGR3: Iterative Retrieve → Rank → Reason pipeline            │
│  • Decision tracking: emit_decision_trace(), find_precedents()   │
└─────────────────────────────────────────────────────────────────┘
```

**Key Characteristics:**
- Async Python SDK (single class: `ContextGraph`)
- LLM-agnostic (pluggable `llm_model_func`)
- Storage-agnostic (pluggable backends via factory)
- Currently configured for Ollama (local) — needs adaptation for Luna's LLM stack

---

## 3. Integration Points

### 3.1 Integration Point Map

```
  LUNA                          CONTEXT GRAPH
  ────                          ─────────────
  ┌──────────────┐    IP-1     ┌──────────────┐
  │ Chat History  ├───────────►│ Knowledge     │
  │ (messages)    │  Ingest    │ Graph         │
  └──────────────┘             └──────┬───────┘
                                      │
  ┌──────────────┐    IP-2            │
  │ AI Agent     │◄───────────────────┤
  │ (suggestion) │  KG-Augmented      │
  └──────────────┘  Context           │
                                      │
  ┌──────────────┐    IP-3     ┌──────┴───────┐
  │ Opportunity   ├───────────►│ Decision     │
  │ Status Change │  Decision  │ Tracker      │
  └──────────────┘  Tracking   └──────────────┘
                                      │
  ┌──────────────┐    IP-4            │
  │ Insighter    │◄───────────────────┤
  │ Analytics    │  CGR3 Reasoning    │
  └──────────────┘                    │
                                      │
  ┌──────────────┐    IP-5     ┌──────┴───────┐
  │ Follow-up     ├───────────►│ Precedent    │
  │ Automation    │◄───────────│ Search       │
  └──────────────┘  Precedents └──────────────┘
```

### 3.2 Detailed Integration Points

#### IP-1: Conversation Ingestion (Messages → Knowledge Graph)

**Trigger**: After each inbound/outbound message is processed by Luna.

**Source**: `message_event` + `message` tables in Luna MySQL.

**Flow**:
```
Luna message_service → ARQ job (cg_ingest_task) → ContextGraph.ainsert(text)
```

**What gets extracted**: Entities (people, products, dates, decisions), relations, and contextual metadata via LLM-powered extraction.

**Scope**: Per-company ContextGraph instance (multi-tenant isolation via `working_dir`).

**Frequency**: Batch — on conversation close or periodically (not per-message, to manage LLM costs).

#### IP-2: KG-Augmented AI Suggestions

**Trigger**: When Luna's AI agent generates a suggestion for a sales rep.

**Source**: `new_core/anthropic_chat.py` → `run_anthropic()` (or GPT/Gemini equivalents).

**Flow**:
```
build_chat(opp_id) → fetch KG context via ContextGraph.aquery() →
inject into system_prompt as "KNOWLEDGE CONTEXT" section → run LLM
```

**What it adds**: Relevant entity relationships, temporal facts, historical precedents about the customer/company from the KG.

**Scope**: Query the company's ContextGraph with customer-specific context.

#### IP-3: Decision Tracking on Status Changes

**Trigger**: Opportunity status transitions (Open → ClosedWon, ClosedLost, etc.) and key business events (budget approvals, template sends).

**Source**: `opportunity.py` status update methods.

**Flow**:
```
Opportunity.update_status() → emit_decision_trace(
    src=agent_or_system, tgt=opportunity_entity,
    relation_type="CLOSED_WON" | "APPROVED_TEMPLATE" | ...,
    rc=RelationContext(decision_trace=..., approved_by=..., ...)
)
```

**What it captures**: Who made the decision, when, why, what evidence, confidence score.

#### IP-4: CGR3 Reasoning for Insighter Analytics

**Trigger**: When Insighter agent needs multi-hop reasoning beyond simple SQL queries.

**Source**: `insighter/agent.py` — add a new ADK tool `query_knowledge_graph`.

**Flow**:
```
Insighter Agent → query_knowledge_graph(question) → ContextGraph.cgr3_query() →
structured answer with evidence chain
```

**What it adds**: Entity-relationship reasoning that Redshift SQL cannot provide (e.g., "What decisions led to this customer's churn?").

#### IP-5: Precedent Search for Follow-up Automation

**Trigger**: When follow-up automation evaluates how to handle a customer situation.

**Source**: `followups/` daemon, `automation/reminders.py`.

**Flow**:
```
Follow-up evaluator → find_precedents(query_text, company_scope) →
returns similar past decisions with outcomes
```

**What it adds**: "How did we handle similar situations before?" with confidence-ranked results.

---

## 4. Integration Architecture

### 4.1 Component Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         LUNA APPLICATION                             │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  │                  cg_integration/ (NEW MODULE)                    │ │
│  │                                                                  │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌───────────────────────┐ │ │
│  │  │ cg_manager   │  │ cg_ingest    │  │ cg_query              │ │ │
│  │  │ .py          │  │ .py          │  │ .py                   │ │ │
│  │  │              │  │              │  │                       │ │ │
│  │  │ • init()     │  │ • ingest_    │  │ • query_kg()          │ │ │
│  │  │ • get_cg()   │  │   conversation│  │ • cgr3_query_kg()    │ │ │
│  │  │ • shutdown() │  │ • ingest_    │  │ • find_precedents()   │ │ │
│  │  │              │  │   document() │  │ • get_decision_trace()│ │ │
│  │  └──────┬───────┘  └──────┬───────┘  └───────────┬───────────┘ │ │
│  │         │                 │                       │             │ │
│  │  ┌──────┴─────────────────┴───────────────────────┴───────────┐ │ │
│  │  │              cg_config.py                                   │ │ │
│  │  │  • LLM adapter (Anthropic → ContextGraph llm_model_func)   │ │ │
│  │  │  • Embedding adapter (OpenAI → ContextGraph embedding_func) │ │ │
│  │  │  • Storage config (per-company working_dir)                 │ │ │
│  │  └────────────────────────────────────────────────────────────┘ │ │
│  └─────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  Existing modules that call cg_integration/:                         │
│  • new_core/anthropic_chat.py  (IP-2: inject KG context)            │
│  • opportunity.py              (IP-3: decision tracking)             │
│  • insighter/tools.py          (IP-4: new query_knowledge_graph)     │
│  • arq_impl/app.py             (IP-1: register cg_ingest_task)      │
│  • followups/                  (IP-5: precedent lookup)              │
└─────────────────────────────────────────────────────────────────────┘
         │
         │  imports ContextGraph SDK
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│  /home/dsivov/Work/LightRAG/lightrag/                               │
│  ContextGraph, QueryParam, RelationContext, EmbeddingFunc           │
└─────────────────────────────────────────────────────────────────────┘
```

### 4.2 LLM Adapter Strategy

Luna uses Anthropic Claude as its primary LLM. Context Graph (LightRAG) requires a `llm_model_func` callback. The adapter bridges the two:

```python
# cg_integration/cg_config.py

async def luna_llm_func(prompt, system_prompt=None, **kwargs) -> str:
    """Adapter: Luna's Anthropic client → ContextGraph llm_model_func."""
    from new_core.anthropic_chat import run_anthropic
    messages = [{"role": "system", "content": system_prompt or ""}]
    return await run_anthropic(messages, user_text=prompt, max_tokens=kwargs.get("max_tokens", 4096))

async def luna_embedding_func(texts: list[str]) -> list[list[float]]:
    """Adapter: Luna's OpenAI embeddings → ContextGraph embedding_func."""
    import openai
    client = openai.AsyncOpenAI()
    response = await client.embeddings.create(
        model="text-embedding-3-small",
        input=texts,
    )
    return [d.embedding for d in response.data]
```

**Key decision**: Use Luna's existing LLM keys (Anthropic, OpenAI) rather than Ollama. This avoids a separate Ollama dependency in production and reuses existing API rate limits and billing.

### 4.3 Multi-Tenant Isolation

Each Luna company gets its own ContextGraph instance with an isolated `working_dir`:

```
/data/context_graph/
  ├── company_acme/          # ContextGraph storage for "acme"
  │   ├── kv_store_*.json
  │   ├── graph_chunk_entity_relation.graphml
  │   └── vdb_*.json
  ├── company_beta/          # ContextGraph storage for "beta"
  │   └── ...
  └── company_gamma/
      └── ...
```

The `cg_manager.py` singleton manages a lazy-initialized cache of ContextGraph instances keyed by company name. Instances are initialized on first use and cached for the process lifetime. An LRU eviction policy ensures memory stays bounded.

### 4.4 Data Flow: Conversation Ingestion (IP-1)

```
                    LUNA                                    CONTEXT GRAPH
  ───────────────────────────────────────         ─────────────────────────────

  Inbound Message received
       │
       ▼
  message_service.py
  (creates message_event + message records)
       │
       ▼
  ARQ realtime queue
  handle_subscription_event
       │
       ▼
  After conversation reaches N messages    ─────►  cg_ingest_task (NEW ARQ task)
  OR opportunity status changes                         │
  OR explicit "sync to KG" trigger                      ▼
                                                  cg_integration/cg_ingest.py
                                                        │
                                                        ▼
                                                  build_chat_no_wait(opp_id)
                                                  → fetch all messages
                                                        │
                                                        ▼
                                                  Format as document:
                                                  "Conversation: {customer} ↔ {agent}
                                                   [{timestamp}] {role}: {text}
                                                   ..."
                                                        │
                                                        ▼
                                                  cg = cg_manager.get_cg(company)
                                                  await cg.ainsert(document)
                                                        │
                                                        ▼
                                                  LLM extracts entities + relations
                                                  with RelationContext (temporal,
                                                  provenance, decision_trace)
                                                        │
                                                        ▼
                                                  Stored in company's KG
```

**Ingestion triggers** (configurable per company):
1. **On opportunity close** — always ingest the full conversation
2. **Periodic batch** — every N hours, ingest new conversations
3. **On explicit request** — API endpoint to trigger ingestion

### 4.5 Data Flow: KG-Augmented AI Suggestions (IP-2)

```
  Inbound message received
       │
       ▼
  AI suggestion generation
  (new_core/anthropic_chat.py)
       │
       ▼
  build_chat(opp_id) → chat_history
       │
       ▼
  ┌─── IF context_graph feature enabled for company ───┐
  │                                                      │
  │  cg = cg_manager.get_cg(company)                    │
  │  customer_name = extract from opportunity            │
  │  kg_context = await cg.aquery(                      │
  │      f"What do we know about {customer_name}?",     │
  │      param=QueryParam(mode="hybrid")                │
  │  )                                                   │
  │                                                      │
  │  precedents = await cg.find_precedents(             │
  │      query_text=latest_customer_message,             │
  │      top_k=3, min_confidence=0.5                    │
  │  )                                                   │
  │                                                      │
  └──────────────────────────────────────────────────────┘
       │
       ▼
  Inject into system_prompt:
  """
  KNOWLEDGE CONTEXT (from company knowledge graph):
  {kg_context}

  SIMILAR PAST INTERACTIONS:
  {formatted_precedents}
  """
       │
       ▼
  run_anthropic(messages, system_prompt=enriched_prompt)
       │
       ▼
  Return AI suggestion to agent
```

### 4.6 Data Flow: Decision Tracking (IP-3)

```
  Opportunity status change (e.g., ClosedWon)
       │
       ▼
  opportunity.py → update_status()
       │
       ▼
  ┌─── IF context_graph feature enabled ───────────────┐
  │                                                      │
  │  from cg_integration.cg_ingest import track_decision │
  │                                                      │
  │  await track_decision(                              │
  │      company=company,                                │
  │      src_entity=agent_name or "system",             │
  │      tgt_entity=f"opportunity:{opp_id}",            │
  │      relation_type="CLOSED_WON",                    │
  │      context=RelationContext(                        │
  │          decision_trace="Agent closed as won...",    │
  │          approved_by=user_email,                     │
  │          temporal_info=f"Closed on {now}",           │
  │          confidence_score=1.0,                       │
  │          provenance="luna:opportunity_update",       │
  │      )                                               │
  │  )                                                   │
  └──────────────────────────────────────────────────────┘
```

### 4.7 Data Flow: CGR3 for Insighter (IP-4)

```
  Insighter query: "Why did customer X churn?"
       │
       ▼
  Insighter ADK Agent
       │
       ▼
  Agent selects tool: query_knowledge_graph  (NEW)
       │
       ▼
  cg_integration/cg_query.py
       │
       ▼
  cg = cg_manager.get_cg(company)
  result = await cg.cgr3_query(
      query="Why did customer X churn?",
      mode="hybrid",
      max_iterations=3,
      top_k=60,
  )
       │
       ▼
  Return structured answer with evidence chain
  → Agent incorporates into final response
```

---

## 5. API Contracts

### 5.1 Internal Python API (`cg_integration/`)

```python
# --- cg_manager.py ---

class CGManager:
    """Singleton manager for per-company ContextGraph instances."""

    async def get_cg(self, company: str) -> ContextGraph:
        """Get or lazily initialize a ContextGraph for the given company."""

    async def shutdown(self):
        """Finalize all active ContextGraph instances."""


# --- cg_ingest.py ---

async def ingest_conversation(company: str, opp_id: str) -> dict:
    """Ingest a full conversation into the company's KG.
    Returns: {"entities_extracted": int, "relations_extracted": int}
    """

async def ingest_document(company: str, text: str, metadata: dict = None) -> dict:
    """Ingest an arbitrary document (product catalog, policy, etc.)."""

async def track_decision(
    company: str,
    src_entity: str,
    tgt_entity: str,
    relation_type: str,
    context: RelationContext,
) -> None:
    """Record a decision event in the KG."""


# --- cg_query.py ---

async def query_kg(
    company: str,
    query: str,
    mode: str = "hybrid",
) -> str:
    """Simple KG query, returns text answer."""

async def cgr3_query_kg(
    company: str,
    query: str,
    max_iterations: int = 3,
    top_k: int = 60,
) -> str:
    """Multi-hop CGR3 reasoning query."""

async def find_kg_precedents(
    company: str,
    query_text: str,
    top_k: int = 5,
    min_confidence: float = 0.5,
) -> list[dict]:
    """Find precedent decisions similar to the query."""

async def get_decision_trail(
    company: str,
    entity: str,
) -> list[dict]:
    """Get all decisions related to an entity."""
```

### 5.2 New REST Endpoints (Optional, for external access)

```
POST /api/cg/{company}/ingest          # Trigger conversation ingestion
POST /api/cg/{company}/query           # Query the KG
POST /api/cg/{company}/cgr3            # CGR3 reasoning query
GET  /api/cg/{company}/precedents      # Find precedent decisions
POST /api/cg/{company}/decision        # Record a manual decision
GET  /api/cg/{company}/decisions/{entity}  # Get decision trail for entity
```

These are optional and primarily useful for debugging/admin. The main integration happens through the internal Python API.

### 5.3 New Insighter Tool

```python
# insighter/tools.py (addition)

async def query_knowledge_graph(
    question: str,
    use_cgr3: bool = False,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Query the company knowledge graph for entity-relationship insights.

    Use this tool when you need to understand relationships between people,
    decisions, products, or events that cannot be answered by SQL alone.

    Args:
        question: The question to answer using the knowledge graph.
        use_cgr3: If True, use iterative multi-hop reasoning (slower but deeper).

    Returns:
        dict: Contains 'status', 'answer', and 'evidence' fields.
    """
```

---

## 6. Configuration & Feature Flags

### 6.1 Company-Level Feature Activation

Integration is controlled via Luna's existing feature flag system (`luna.feature_activation` table):

| Feature Flag | Default | Description |
|-------------|---------|-------------|
| `context_graph_enabled` | `false` | Master switch for CG integration |
| `cg_auto_ingest` | `false` | Auto-ingest conversations on close |
| `cg_ai_augmentation` | `false` | Inject KG context into AI suggestions |
| `cg_decision_tracking` | `false` | Track status changes as decisions |
| `cg_insighter_tool` | `false` | Enable KG tool in Insighter agent |

### 6.2 Environment Variables

```bash
# Context Graph integration
CG_ENABLED=true                           # Global enable/disable
CG_STORAGE_ROOT=/data/context_graph       # Root dir for CG storage
CG_LLM_PROVIDER=anthropic                 # LLM backend (anthropic|openai|ollama)
CG_EMBEDDING_MODEL=text-embedding-3-small # Embedding model
CG_EMBEDDING_DIM=1536                     # Embedding dimensions
CG_MAX_INSTANCES=50                       # Max cached CG instances (LRU)
CG_INGEST_BATCH_SIZE=10                   # Conversations per batch
CG_CGR3_MAX_ITERATIONS=3                  # Default CGR3 iteration limit
```

### 6.3 Per-Company AI Config Extension

Add to `luna.company_ai_config` or a new `luna.company_cg_config` table:

```sql
CREATE TABLE `luna`.`company_cg_config` (
    company         VARCHAR(100) PRIMARY KEY,
    enabled         BOOLEAN DEFAULT FALSE,
    auto_ingest     BOOLEAN DEFAULT FALSE,
    ai_augmentation BOOLEAN DEFAULT FALSE,
    decision_tracking BOOLEAN DEFAULT FALSE,
    ingest_trigger  ENUM('on_close', 'periodic', 'manual') DEFAULT 'on_close',
    ingest_interval_hours INT DEFAULT 24,
    cgr3_max_iterations INT DEFAULT 3,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

---

## 7. Storage Strategy

### 7.1 Recommended Storage Backends

For Luna production, the default lightweight backends (JSON/NetworkX/NanoVectorDB) are **not suitable**. The recommended backends depend on scale:

| Backend Type | Small Scale (< 10 companies) | Production Scale |
|-------------|------------------------------|------------------|
| **KV Store** | JSON files | PostgreSQL (via `asyncpg`) |
| **Vector DB** | NanoVectorDB | pgvector (aligns with Luna's existing pgvector) |
| **Graph** | NetworkX | Neo4j or NetworkX (depends on query complexity) |
| **Doc Status** | JSON files | PostgreSQL |

**Phase 1 recommendation**: Start with JSON/NetworkX/NanoVectorDB for fast prototyping. Migrate to PostgreSQL + pgvector for production (leverages Luna's existing pgvector setup).

### 7.2 Storage Layout

```
$CG_STORAGE_ROOT/
  ├── {company_name}/                    # One directory per tenant
  │   ├── kv_store_full_docs.json       # Full document store
  │   ├── kv_store_text_chunks.json     # Text chunk store
  │   ├── kv_store_llm_response_cache.json  # LLM cache (reduces costs)
  │   ├── vdb_chunks.json               # Chunk embeddings
  │   ├── vdb_entities.json             # Entity embeddings
  │   ├── vdb_relationships.json        # Relation embeddings
  │   ├── graph_chunk_entity_relation.graphml  # Knowledge graph
  │   └── doc_status.json               # Ingestion tracking
  └── _shared/                           # Shared assets (if any)
```

---

## 8. Implementation Tasks for Developer

### Phase 1: Foundation (Core Integration Module)

| Task ID | Title | Priority | Estimated Effort | Dependencies |
|---------|-------|----------|------------------|--------------|
| TASK-012 | Create `cg_integration/` module with `cg_config.py` (LLM + embedding adapters) | high | 1 day | TASK-010 |
| TASK-013 | Implement `cg_manager.py` (singleton, LRU cache, per-company init) | high | 1 day | TASK-012 |
| TASK-014 | Implement `cg_ingest.py` (conversation ingestion + decision tracking) | high | 2 days | TASK-013 |
| TASK-015 | Implement `cg_query.py` (query, cgr3, precedents) | high | 1 day | TASK-013 |
| TASK-016 | Create ARQ task `cg_ingest_task.py` for background ingestion | medium | 1 day | TASK-014 |

### Phase 2: Integration with Luna Features

| Task ID | Title | Priority | Estimated Effort | Dependencies |
|---------|-------|----------|------------------|--------------|
| TASK-017 | Add KG context injection to `anthropic_chat.py` (IP-2) | high | 1 day | TASK-015 |
| TASK-018 | Add decision tracking to `opportunity.py` status changes (IP-3) | medium | 0.5 days | TASK-014 |
| TASK-019 | Add `query_knowledge_graph` tool to Insighter agent (IP-4) | medium | 1 day | TASK-015 |
| TASK-020 | Add precedent lookup to follow-up automation (IP-5) | low | 1 day | TASK-015 |

### Phase 3: Configuration & Admin

| Task ID | Title | Priority | Estimated Effort | Dependencies |
|---------|-------|----------|------------------|--------------|
| TASK-021 | Create `company_cg_config` table + migration | medium | 0.5 days | TASK-012 |
| TASK-022 | Add CG feature flags to company settings API | medium | 0.5 days | TASK-021 |
| TASK-023 | Add REST endpoints for CG admin (optional) | low | 1 day | TASK-015 |

### Phase 4: Testing & Validation

| Task ID | Title | Priority | Estimated Effort | Dependencies |
|---------|-------|----------|------------------|--------------|
| TASK-024 | Unit tests for `cg_integration/` module | high | 1 day | TASK-015 |
| TASK-025 | Integration tests: ingestion + query round-trip | high | 1 day | TASK-016, TASK-017 |
| TASK-026 | E2E test: full conversation → KG → augmented suggestion | medium | 1 day | TASK-017 |

**Total estimated effort**: ~13 days of developer work across 4 phases.

---

## 9. Risks & Dependencies

### 9.1 Technical Risks

| Risk | Severity | Likelihood | Mitigation |
|------|----------|------------|------------|
| **LLM cost increase** — CG extraction uses LLM calls per ingestion | High | High | Batch ingestion (not per-message), LLM response caching, configurable per company |
| **Latency on AI suggestions** — KG query adds ~1-3s to suggestion generation | Medium | High | Async pre-fetch, cache recent KG queries, make augmentation optional |
| **Storage growth** — KG data per company grows with conversations | Medium | Medium | Periodic cleanup, configurable retention, LRU eviction of old entities |
| **LightRAG API stability** — ContextGraph is a fork/extension, may diverge | Medium | Medium | Pin to specific commit, integration tests as contract tests |
| **Multi-tenant data leakage** — incorrect company scope in queries | Critical | Low | Strict company isolation in `cg_manager.py`, no cross-tenant queries |
| **Embedding model mismatch** — Luna uses `text-embedding-3-small`, CG defaults may differ | Low | Medium | Explicit embedding config in adapter, dimension validation at init |

### 9.2 Operational Risks

| Risk | Severity | Likelihood | Mitigation |
|------|----------|------------|------------|
| **Disk space on server** — KG files stored locally | Medium | Medium | Monitor disk usage, S3 backup, PostgreSQL backend for production |
| **Memory pressure** — multiple ContextGraph instances in memory | Medium | Medium | LRU eviction, max instance cap, lazy init |
| **Ollama not available in production** — current CG setup uses Ollama | High | High | **LLM adapter** uses Luna's Anthropic/OpenAI keys directly — no Ollama needed |
| **ARQ queue saturation** — ingestion jobs compete with existing tasks | Medium | Low | Dedicated `cg_ingest` queue, configurable concurrency |

### 9.3 Dependencies

| Dependency | Type | Status | Notes |
|------------|------|--------|-------|
| LightRAG/ContextGraph SDK | Python package | Available at `/home/dsivov/Work/LightRAG/` | Add to `sys.path` or install as editable |
| Anthropic API key | Secret | Available in Luna `.env` | Reuse existing key |
| OpenAI API key | Secret | Available in Luna `.env` | For embeddings |
| Disk storage | Infrastructure | Needs provisioning | ~100MB per active company (estimate) |
| MySQL migration | Database | Needs creation | `company_cg_config` table |
| Feature flags | Configuration | Existing system | Add new flags to `feature_activation` |
| Python 3.10+ compatibility | Runtime | Verified | Luna and LightRAG both target 3.10+ |

### 9.4 Compatibility Notes

| Aspect | Luna | Context Graph | Compatible? |
|--------|------|---------------|-------------|
| Python version | 3.10+ | 3.10+ (tested 3.12.12) | Yes |
| Async framework | asyncio (FastAPI) | asyncio | Yes |
| Pydantic | 1.x | 2.x (core CG uses dataclasses, but SDK imports Pydantic 2.x) | **NO** — see Section 11 Addendum |
| LLM provider | Anthropic (primary) | Pluggable (`llm_model_func`) | Yes (via adapter) |
| Embeddings | OpenAI `text-embedding-3-small` | Pluggable (`embedding_func`) | Yes (via adapter) |
| Database | MySQL (async) | Pluggable storage | Yes (use JSON initially) |
| Vector DB | pgvector (Korvus) | NanoVectorDB / pgvector | Yes (can share pgvector) |

---

## 10. Migration & Rollout Strategy

### 10.1 Rollout Phases

**Phase 1 — Internal Testing (Week 1-2)**:
- Deploy `cg_integration/` module with lightweight storage (JSON/NetworkX)
- Enable for a single test company
- Manually trigger ingestion, verify KG quality
- Test AI augmentation with real conversations

**Phase 2 — Limited Pilot (Week 3-4)**:
- Enable for 3-5 pilot companies
- Turn on auto-ingestion (on_close trigger)
- Monitor LLM costs, latency, storage growth
- Collect qualitative feedback from sales reps

**Phase 3 — General Availability (Week 5+)**:
- Enable as opt-in feature flag per company
- Add to company settings UI
- Production storage backend (PostgreSQL/pgvector if needed)
- Documentation and training

### 10.2 Rollback Plan

All integration points are guarded by feature flags (`context_graph_enabled`, etc.). Rollback is instant:
1. Set `context_graph_enabled = false` for the affected company
2. Luna continues operating exactly as before — CG is purely additive
3. KG data is preserved on disk for future re-enablement

---

## 11. ADDENDUM: Pydantic 1.x vs 2.x Compatibility Resolution

> **Added**: 2026-02-28T20:40:00Z — In response to TASK-011 blocker (Q-20260228-021)

### 11.1 Problem Statement

Luna uses **Pydantic 1.x** (1.10.7). LightRAG lists `pydantic` as an unconditional dependency and installs **Pydantic 2.x**. They cannot coexist in the same Python environment. Two conda envs are required: "luna" (Python 3.10, Pydantic 1.x) and "lightrag" (Python 3.12, Pydantic 2.x).

### 11.2 Investigation Findings

Detailed analysis of LightRAG's Pydantic usage reveals:

| Layer | Pydantic Required? | Details |
|-------|-------------------|---------|
| **ContextGraph SDK** (`context_graph.py`, `context_graph_types.py`) | **NO** | Uses pure `@dataclass`, no Pydantic imports |
| **Core types** (`types.py`) | **YES** | `KnowledgeGraph`, `KnowledgeGraphNode`, `KnowledgeGraphEdge` extend `BaseModel` |
| **API server** (`api/`) | **YES** | All request/response models are Pydantic `BaseModel` |
| **Core LightRAG** (`lightrag.py`) | **Indirect** | Imports `types.py` which imports Pydantic |

**Key insight**: The import chain `from lightrag import ContextGraph` triggers `types.py` → Pydantic import, even though ContextGraph itself never uses Pydantic. However, LightRAG already ships a **production-ready HTTP API server** on port 9621 with 30+ endpoints covering all CG operations.

### 11.3 Options Analysis

| Option | Effort | Latency | Complexity | Verdict |
|--------|--------|---------|------------|---------|
| **A. HTTP Microservice** — Run LightRAG API server as sidecar, Luna calls via HTTP | Low (1-2 days) | +5-20ms per call | Low | **RECOMMENDED** |
| **B. Subprocess bridge** — Luna spawns Python subprocess in lightrag env | Low (1 day) | +100-500ms per call | Medium | Too slow for real-time |
| **C. Pydantic upgrade** — Upgrade Luna to Pydantic 2.x | Very High (weeks) | None | Very High | Not feasible for CR-003 |
| **D. Compatibility shim** — Make LightRAG work with Pydantic 1.x | Medium (2-3 days) | None | High | Fragile, breaks on LightRAG updates |

### 11.4 Recommended Approach: HTTP Microservice (Option A)

**Architecture**:
```
┌──────────────────────────────────┐     ┌──────────────────────────────────┐
│  LUNA PROCESS                     │     │  LIGHTRAG SIDECAR                │
│  (conda env: luna)                │     │  (conda env: lightrag)           │
│  Python 3.10, Pydantic 1.x       │     │  Python 3.12, Pydantic 2.x      │
│                                   │     │                                   │
│  ┌─────────────────────────────┐ │     │  ┌─────────────────────────────┐ │
│  │ cg_integration/             │ │     │  │ lightrag-server              │ │
│  │  cg_http_client.py  ───────┼─┼─HTTP─┼──►  :9621                     │ │
│  │  (async httpx client)       │ │     │  │  FastAPI + ContextGraph     │ │
│  │                             │ │     │  │  Per-company working_dir    │ │
│  │  cg_manager.py              │ │     │  │                             │ │
│  │  (maps company → base URL)  │ │     │  │  Endpoints:                 │ │
│  │                             │ │     │  │  POST /documents/text       │ │
│  │  cg_ingest.py               │ │     │  │  POST /query                │ │
│  │  cg_query.py                │ │     │  │  POST /cgr3/query           │ │
│  └─────────────────────────────┘ │     │  │  POST /graph/decision/emit  │ │
│                                   │     │  │  GET  /graph/decisions/search│ │
│  Existing Luna code:              │     │  └─────────────────────────────┘ │
│  • anthropic_chat.py              │     │                                   │
│  • opportunity.py                 │     │  Storage: /data/context_graph/    │
│  • insighter/tools.py             │     │    ├── company_a/                 │
│  • followups/                     │     │    ├── company_b/                 │
└──────────────────────────────────┘     └──────────────────────────────────┘
```

**Why this is the best option**:

1. **Zero dependency conflict** — Each process runs in its own conda env
2. **LightRAG API server already exists** — 30+ endpoints, production-ready with Gunicorn
3. **All required endpoints are built-in**:
   - `POST /documents/text` → document/conversation ingestion
   - `POST /query` → standard KG query (all modes)
   - `POST /cgr3/query` → CGR3 iterative reasoning
   - `POST /graph/decision/emit` → decision trace emission
   - `GET /graph/decisions/search` → precedent search
   - `GET /graph/decisions` → all decisions
4. **Minimal latency overhead** — localhost HTTP adds ~5-20ms (negligible vs LLM calls at 1-30s)
5. **Multi-tenant isolation** — One LightRAG server per company, or use `working_dir` per company
6. **No LightRAG code changes** — Uses the server as-is

### 11.5 Revised `cg_integration/` Module Design

The original design assumed direct Python SDK calls. The revised design replaces SDK imports with HTTP client calls:

```python
# cg_integration/cg_http_client.py (REPLACES cg_config.py)

import httpx
from typing import Optional

class CGHttpClient:
    """Async HTTP client for LightRAG/ContextGraph API server."""

    def __init__(self, base_url: str = "http://localhost:9621", api_key: str = None):
        self.base_url = base_url
        self.api_key = api_key
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            headers = {}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=httpx.Timeout(300.0),  # LLM calls can be slow
            )
        return self._client

    async def ingest_text(self, text: str) -> dict:
        client = await self._get_client()
        resp = await client.post("/documents/text", json={"text": text})
        resp.raise_for_status()
        return resp.json()

    async def query(self, query: str, mode: str = "hybrid") -> dict:
        client = await self._get_client()
        resp = await client.post("/query", json={"query": query, "mode": mode})
        resp.raise_for_status()
        return resp.json()

    async def cgr3_query(self, query: str, mode: str = "hybrid",
                         max_iterations: int = 3, top_k: int = 60) -> dict:
        client = await self._get_client()
        resp = await client.post("/cgr3/query", json={
            "query": query, "mode": mode,
            "max_iterations": max_iterations, "top_k": top_k,
        })
        resp.raise_for_status()
        return resp.json()

    async def emit_decision(self, src: str, tgt: str, relation_type: str,
                            relation_context: dict) -> dict:
        client = await self._get_client()
        resp = await client.post("/graph/decision/emit", json={
            "src": src, "tgt": tgt,
            "relation_type": relation_type,
            "relation_context": relation_context,
            "upsert": True,
        })
        resp.raise_for_status()
        return resp.json()

    async def search_decisions(self, query_text: str, top_k: int = 5,
                               min_confidence: float = 0.5) -> dict:
        client = await self._get_client()
        resp = await client.get("/graph/decisions/search", params={
            "query_text": query_text, "top_k": top_k,
            "min_confidence": min_confidence,
        })
        resp.raise_for_status()
        return resp.json()

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.close()
```

```python
# cg_integration/cg_manager.py (REVISED — manages HTTP clients, not SDK instances)

class CGManager:
    """Manages per-company HTTP connections to LightRAG server(s)."""

    def __init__(self, default_base_url: str = "http://localhost:9621"):
        self._default_base_url = default_base_url
        self._clients: dict[str, CGHttpClient] = {}

    def get_client(self, company: str) -> CGHttpClient:
        """Get or create HTTP client for a company's CG server."""
        if company not in self._clients:
            # For single-server multi-tenant: same URL, company passed via working_dir
            # For multi-server: look up company → URL mapping
            self._clients[company] = CGHttpClient(
                base_url=self._default_base_url,
            )
        return self._clients[company]

    async def shutdown(self):
        for client in self._clients.values():
            await client.close()
        self._clients.clear()
```

### 11.6 Multi-Tenant Strategy with HTTP Approach

Two options for multi-tenancy:

| Strategy | Pros | Cons |
|----------|------|------|
| **Single server, shared `working_dir`** | Simple, one process | All companies share one ContextGraph instance |
| **One server per company** | Full isolation | More processes, more memory |
| **Single server, company as namespace** | Balanced | Requires LightRAG multi-tenant support |

**Recommendation for Phase 1**: Single LightRAG server with per-request company routing. Use the `--working-dir` flag to point to a shared root, and Luna passes the company name in API calls. This may require a thin proxy or LightRAG configuration for multi-tenant support.

**If LightRAG doesn't natively support multi-tenant**: Run one LightRAG server per active company (launched on demand), managed by a supervisor process. With LRU eviction, keep at most N servers running.

### 11.7 Revised Environment Variables

```bash
# Context Graph HTTP integration (replaces direct SDK config)
CG_ENABLED=true                           # Global enable/disable
CG_SERVER_URL=http://localhost:9621       # LightRAG server URL
CG_API_KEY=                               # Optional API key
CG_REQUEST_TIMEOUT=300                    # HTTP timeout (seconds)
CG_STORAGE_ROOT=/data/context_graph       # Storage root (for server config)
```

### 11.8 Impact on Implementation Tasks

The HTTP approach **simplifies** several tasks:

| Task | Original | Revised | Impact |
|------|----------|---------|--------|
| TASK-012 | LLM + embedding adapters | HTTP client module | **Simpler** — no adapter code needed |
| TASK-013 | CGManager with LRU (SDK instances) | CGManager with HTTP clients | **Simpler** — no in-process memory management |
| TASK-014 | Direct SDK calls for ingestion | HTTP POST to `/documents/text` | **Same effort**, different transport |
| TASK-015 | Direct SDK calls for queries | HTTP POST to `/query`, `/cgr3/query` | **Same effort**, different transport |
| TASK-016 | ARQ task for batch ingestion | Same, but calls HTTP | **Same** |
| TASK-017-020 | Feature integration | Same, calls `cg_manager.get_client()` | **Same** |
| **NEW** | — | DevOp: Configure & run LightRAG server | **New task** (~0.5 days) |

**Net effect**: ~1 day less Developer effort (simpler adapters), +0.5 days DevOp effort (server setup). No change to Phase 2-4 tasks.

### 11.9 DevOp Action Required

A new DevOp task is needed to configure and run the LightRAG API server:

- **Run in lightrag conda env**: `conda activate lightrag && lightrag-server --port 9621 --working-dir /data/context_graph --llm-binding ollama --embedding-binding ollama`
- **For production**: Configure with Anthropic/OpenAI bindings instead of Ollama
- **Systemd service**: Create a systemd unit for auto-start
- **Health check**: `GET /health` endpoint available

---

## 12. Open Questions

1. **Embedding cost budget** — Luna currently uses OpenAI embeddings for pgvector. Adding CG embeddings per ingestion increases costs. What's the per-company monthly budget?

2. **Storage backend for production** — JSON files work for development but not at scale. Should we invest in PostgreSQL CG backend upfront or prototype with files first?

3. **Ingestion scope** — Should we ingest ALL conversations or only specific opportunity types (e.g., Purchasing Assistance, not Abandoned Cart)?

4. **Cross-company knowledge** — Should there be a "global" KG with industry knowledge, or strictly per-company isolation?

5. **KG retention policy** — How long should KG data be kept? Should it follow the same retention as `ai_max_history_days`?
