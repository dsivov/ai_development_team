# Architecture — Context Graph (LightRAG)

<!-- Maintained by the Architect role -->
<!-- LAST_UPDATED: 2026-02-28T17:00:00Z -->
<!-- CR: CR-001 -->
<!-- CODEBASE: /home/dsivov/Work/LightRAG/ -->
<!-- VERSION: 1.4.10 -->

## 1. Overview

LightRAG is a **Retrieval-Augmented Generation (RAG) system** built on a knowledge graph paradigm. It ingests documents, extracts entities and relationships into a knowledge graph, and answers queries by retrieving relevant graph context and generating responses via LLMs.

The **Context Graph** extension enhances standard LightRAG by transforming knowledge graph triples `(head, relation, tail)` into **contextual quadruples** `(head, relation, tail, relation_context)`, where `relation_context` captures decision lineage, temporal validity, provenance, and quantitative data. This enables a novel **CGR3** (Context Graph Retrieve-Rank-Reason) iterative reasoning pipeline.

### Key Characteristics

- **Async-first**: All I/O operations use Python async/await
- **Pluggable storage**: 4 abstract storage interfaces with 19+ backend implementations
- **Multi-LLM**: 11+ LLM provider integrations via a unified function interface
- **Multi-tenant**: Workspace and namespace isolation for data separation
- **Production-ready**: FastAPI REST server with JWT authentication, Gunicorn deployment

## 2. Component Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          REST API Layer                                 │
│                       (FastAPI + Gunicorn)                              │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌─────────────┐  │
│  │ Document │ │  Query   │ │  Graph   │ │ Context  │ │   Ollama    │  │
│  │  Routes  │ │  Routes  │ │  Routes  │ │Graph Rts │ │  Compat API │  │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └──────┬──────┘  │
│       │             │            │             │              │         │
│  ┌────┴─────────────┴────────────┴─────────────┴──────────────┴──────┐  │
│  │                    Auth Middleware (JWT)                           │  │
│  └───────────────────────────┬───────────────────────────────────────┘  │
└──────────────────────────────┼──────────────────────────────────────────┘
                               │
┌──────────────────────────────┼──────────────────────────────────────────┐
│                              ▼                                          │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                     ContextGraph                                 │   │
│  │              (extends LightRAG orchestrator)                     │   │
│  │                                                                  │   │
│  │  ┌─────────────┐  ┌──────────────┐  ┌────────────────────────┐  │   │
│  │  │  Document    │  │   Query      │  │   CGR3 Reasoning       │  │   │
│  │  │  Ingestion   │  │   Engine     │  │   Pipeline             │  │   │
│  │  │  Pipeline    │  │  (6 modes)   │  │  (Retrieve-Rank-Reason)│  │   │
│  │  └──────┬───────┘  └──────┬───────┘  └───────────┬────────────┘  │   │
│  │         │                 │                       │               │   │
│  │  ┌──────┴─────────────────┴───────────────────────┴────────────┐  │   │
│  │  │                  Operations Layer (operate.py)               │  │   │
│  │  │  Entity Extraction · Chunking · Merging · Context Assembly  │  │   │
│  │  └─────────┬──────────────────┬─────────────────────┬──────────┘  │   │
│  └────────────┼──────────────────┼─────────────────────┼─────────────┘   │
│               │                  │                     │                  │
│  ┌────────────┴──────┐ ┌────────┴─────────┐ ┌─────────┴───────────┐     │
│  │   LLM Providers   │ │ Embedding Layer  │ │    Prompt Engine    │     │
│  │  (11+ providers)  │ │ (multi-provider) │ │    (prompt.py)      │     │
│  │                   │ │                  │ │                     │     │
│  │  OpenAI · Claude  │ │  OpenAI · Jina   │ │  Entity extraction  │     │
│  │  Gemini · Ollama  │ │  Ollama · HF     │ │  Keyword extraction │     │
│  │  Bedrock · Azure  │ │  Gemini · Voyage │ │  CGR3 ranking       │     │
│  │  HF · Zhipu · ... │ │  Bedrock · ...   │ │  Sufficiency check  │     │
│  └───────────────────┘ └──────────────────┘ └─────────────────────┘     │
│                                                                          │
│                     Core Engine Layer                                     │
└──────────────────────────────┬───────────────────────────────────────────┘
                               │
┌──────────────────────────────┼───────────────────────────────────────────┐
│                              ▼                                           │
│                    Pluggable Storage Layer                                │
│                                                                          │
│  ┌───────────────┐ ┌─────────────────┐ ┌─────────────┐ ┌─────────────┐  │
│  │  KV Storage   │ │ Vector Storage  │ │Graph Storage│ │ Doc Status  │  │
│  │  (4 backends) │ │  (6 backends)   │ │(5 backends) │ │(4 backends) │  │
│  │               │ │                 │ │             │ │             │  │
│  │  JSON (file)  │ │ NanoVectorDB    │ │ NetworkX    │ │ JSON (file) │  │
│  │  Redis        │ │ FAISS           │ │ Neo4j       │ │ Redis       │  │
│  │  PostgreSQL   │ │ Milvus          │ │ Memgraph    │ │ PostgreSQL  │  │
│  │  MongoDB      │ │ Qdrant          │ │ PostgreSQL  │ │ MongoDB     │  │
│  │               │ │ PostgreSQL      │ │ MongoDB     │ │             │  │
│  │               │ │ MongoDB         │ │             │ │             │  │
│  └───────────────┘ └─────────────────┘ └─────────────┘ └─────────────┘  │
│                                                                          │
│                    Storage Layer                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

## 3. Core Modules and Responsibilities

| Module | File(s) | Responsibility |
|--------|---------|----------------|
| **LightRAG Core** | `lightrag.py` | Main orchestrator — document ingestion, querying, storage lifecycle, entity/relation CRUD |
| **ContextGraph** | `context_graph.py` | Extends LightRAG with contextual quadruples, CGR3 reasoning, decision tracking |
| **Operations** | `operate.py` | Low-level extraction, chunking, merging, context assembly, query execution |
| **Prompts** | `prompt.py` | All LLM prompt templates for extraction, keyword generation, ranking, reasoning |
| **Storage Abstractions** | `base.py` | Abstract interfaces: BaseKVStorage, BaseVectorStorage, BaseGraphStorage, DocStatusStorage |
| **Storage Backends** | `kg/*.py` | 19+ concrete storage implementations across 4 categories |
| **LLM Providers** | `llm/*.py` | Async LLM completion and embedding functions for 11+ providers |
| **Data Types** | `context_graph_types.py`, `types.py` | RelationContext, ContextNode, ContextEdge, KnowledgeGraph models |
| **REST API** | `api/` | FastAPI server, routers, authentication, configuration |
| **Utilities** | `utils.py`, `utils_graph.py` | Tokenization, logging, caching, graph traversal helpers |
| **Namespace** | `namespace.py` | Storage namespace constants (KV stores, vector stores, graph stores) |
| **Configuration** | `constants.py` | Default parameter values (top_k, token budgets, chunk sizes) |

## 4. Data Flow — Document Ingestion Pipeline

```
 Document Text
      │
      ▼
 ┌─────────────┐
 │  Chunking    │  Split into token-sized chunks (default 1200 tokens,
 │              │  100 token overlap). Custom chunking functions supported.
 └──────┬───────┘
        │
        ▼
 ┌─────────────┐
 │  Embedding   │  Generate vector embeddings for each chunk.
 │  Generation  │  Batched (default batch=10, configurable concurrency).
 └──────┬───────┘
        │
        ▼
 ┌──────────────────┐
 │ Entity/Relation   │  LLM extracts entities and relationships from chunks.
 │ Extraction        │  ContextGraph overrides this to also extract
 │                   │  RelationContext (the 'rc' in quadruples).
 │                   │  Supports multi-gleaning (re-extraction passes).
 └──────┬────────────┘
        │
        ▼
 ┌─────────────┐
 │  Merging &   │  Deduplicate entities, merge descriptions.
 │  Upsert      │  Force LLM summarization when merge count exceeds threshold.
 └──────┬───────┘
        │
        ├──────────────────────┬───────────────────────┐
        ▼                      ▼                       ▼
 ┌─────────────┐    ┌──────────────────┐    ┌──────────────────┐
 │ KV Storage   │    │ Vector Storage   │    │ Graph Storage    │
 │              │    │                  │    │                  │
 │ Full docs    │    │ Entity vectors   │    │ Nodes (entities) │
 │ Text chunks  │    │ Relation vectors │    │ Edges (relations)│
 │ Entity meta  │    │ Chunk vectors    │    │ Properties &     │
 │ Relation meta│    │ Decision vectors │    │ RelationContext   │
 │ LLM cache    │    │   (CG only)      │    │                  │
 └──────────────┘    └──────────────────┘    └──────────────────┘
        │
        ▼
 ┌──────────────┐
 │  Doc Status   │  Track processing state per document:
 │  Storage      │  PENDING → PROCESSING → PREPROCESSED → PROCESSED
 └──────────────┘  (or FAILED with error details)
```

### Ingestion Pipeline Details

1. **Chunking** (`operate.py: chunking_by_token_size`): Documents are split into overlapping chunks. Token counting uses tiktoken. Custom chunking functions can be injected.

2. **Embedding** (`EmbeddingFunc` wrapper): Provider-agnostic embedding generation with dimension validation, batching, and concurrency control.

3. **Entity/Relation Extraction** (`operate.py: extract_entities`): LLM-powered extraction using structured prompts. ContextGraph overrides `_process_extract_entities()` to invoke `extract_entities_with_context()`, which additionally extracts the 11-field `RelationContext` for each relationship.

4. **Merging** (`operate.py: merge_nodes_and_edges`): Deduplicates entities by name, merges descriptions. When merge count exceeds `force_llm_summary_on_merge`, triggers LLM-based summarization.

5. **Storage**: Results are persisted across all three storage categories concurrently. KV stores hold metadata and caches. Vector stores hold embeddings for similarity search. Graph stores hold the knowledge graph structure.

## 5. Data Flow — Query Pipeline

```
 User Query + QueryParam
      │
      ▼
 ┌──────────────────┐
 │ Mode Selection    │  Choose retrieval strategy:
 │                   │  local · global · hybrid · naive · mix · bypass
 └──────┬────────────┘
        │
        ▼
 ┌──────────────────┐
 │ Keyword Extraction│  LLM extracts high-level and low-level keywords
 │                   │  from the query. User can also provide keywords.
 └──────┬────────────┘
        │
        ├─────────────────────────────┐
        ▼                             ▼
 ┌──────────────────┐      ┌──────────────────┐
 │ Vector Search     │      │ Graph Traversal  │
 │                   │      │                  │
 │ Entity embeddings │      │ Node lookup      │
 │ Relation embeds   │      │ Edge traversal   │
 │ Chunk embeddings  │      │ Subgraph extract │
 └──────┬────────────┘      └──────┬───────────┘
        │                          │
        └──────────┬───────────────┘
                   ▼
        ┌──────────────────┐
        │ Reranking         │  Optional reranking of retrieved results.
        │ (if enabled)      │  Score-based filtering with cosine threshold.
        └──────┬────────────┘
               ▼
        ┌──────────────────┐
        │ Token Budget      │  Allocate entity, relation, and chunk tokens
        │ Allocation        │  within max_total_tokens budget (default 30K).
        └──────┬────────────┘
               ▼
        ┌──────────────────┐
        │ Context Assembly  │  Build prompt context from retrieved entities,
        │                   │  relations, text chunks, and conversation history.
        └──────┬────────────┘
               ▼
        ┌──────────────────┐
        │ LLM Generation    │  Send assembled prompt to LLM.
        │                   │  Supports streaming and non-streaming.
        └──────┬────────────┘
               ▼
        ┌──────────────────┐
        │ Post-Processing   │  Attach references, metadata.
        │                   │  Return QueryResult or stream iterator.
        └──────────────────┘
```

### Query Modes

| Mode | Strategy | Use Case |
|------|----------|----------|
| `local` | Entity-centric retrieval from graph neighborhood | Specific entity questions |
| `global` | Broad retrieval across entire knowledge graph | Summary/overview questions |
| `hybrid` | Combines local + global strategies | Balanced retrieval |
| `naive` | Direct vector/chunk similarity search (no KG) | Simple similarity lookup |
| `mix` | All strategies combined (default) | General-purpose queries |
| `bypass` | Skip retrieval, send query directly to LLM | LLM-only questions |

### CGR3 Query (ContextGraph Extension)

The `cgr3_query()` method implements an **iterative multi-hop reasoning loop**:

```
Query → [Iteration 1..N] → Final Answer
            │
            ├── Retrieve: Gather relevant context from KG + vectors
            ├── Rank: LLM ranks retrieved context by relevance
            └── Reason: LLM checks sufficiency and either:
                  ├── Generates final answer (sufficient), OR
                  └── Refines query for next iteration (insufficient)
```

Context accumulates across iterations. Each iteration can discover new entities and relationships, enabling multi-hop reasoning over the contextual knowledge graph.

## 6. Key Abstractions and Interfaces

### 6.1 Storage Interface Hierarchy

```
StorageNameSpace (ABC)
│   namespace, workspace, global_config
│   initialize(), finalize(), index_done_callback(), drop()
│
├── BaseKVStorage
│   │   get_by_id(), get_by_ids(), upsert(), delete(), filter_keys(), is_empty()
│   │
│   └── DocStatusStorage
│       get_status_counts(), get_docs_by_status(), get_docs_paginated()
│
├── BaseVectorStorage
│   query(), upsert(), delete(), get_by_id(), get_vectors_by_ids()
│   [+ batch methods: get_nodes_batch(), node_degrees_batch(), ...]
│
└── BaseGraphStorage
    has_node(), get_node(), upsert_node(), delete_node()
    has_edge(), get_edge(), upsert_edge(), get_node_edges()
    get_knowledge_graph(), get_all_labels()
    [+ batch methods]
```

### 6.2 Orchestrator Hierarchy

```
LightRAG (@final dataclass)
│   Core RAG orchestrator. Manages storage lifecycle,
│   document ingestion, querying, entity/relation CRUD.
│
└── ContextGraph (extends LightRAG)
    Adds: decisions_vdb storage, contextual extraction override,
    emit_decision_trace(), find_precedents(), get_all_decisions(),
    cgr3_query()
```

### 6.3 Key Configuration Objects

| Object | Location | Purpose |
|--------|----------|---------|
| `QueryParam` | `base.py` | Query configuration: mode, top_k, token budgets, streaming, reranking |
| `EmbeddingFunc` | `utils.py` | Embedding function wrapper with dimension validation and batching |
| `DocProcessingStatus` | `base.py` | Per-document processing state tracking |
| `QueryResult` | `base.py` | Unified query response (streaming or complete) with references |

### 6.4 Namespace Layout

All storage instances are organized by namespace, enabling data isolation:

| Category | Namespace Constants | Purpose |
|----------|-------------------|---------|
| **KV** | `KV_STORE_FULL_DOCS` | Complete ingested documents |
| | `KV_STORE_TEXT_CHUNKS` | Text chunks after splitting |
| | `KV_STORE_LLM_RESPONSE_CACHE` | Cached LLM responses |
| | `KV_STORE_FULL_ENTITIES` | Entity metadata and descriptions |
| | `KV_STORE_FULL_RELATIONS` | Relation metadata and descriptions |
| | `KV_STORE_ENTITY_CHUNKS` | Entity-to-chunk mappings |
| | `KV_STORE_RELATION_CHUNKS` | Relation-to-chunk mappings |
| **Vector** | `VECTOR_STORE_ENTITIES` | Entity embedding vectors |
| | `VECTOR_STORE_RELATIONSHIPS` | Relation embedding vectors |
| | `VECTOR_STORE_CHUNKS` | Chunk embedding vectors |
| | `VECTOR_STORE_DECISIONS` | Decision vectors (CG only) |
| **Graph** | `GRAPH_STORE_CHUNK_ENTITY_RELATION` | Main knowledge graph |
| **Status** | `DOC_STATUS` | Document processing status |

## 7. Technology Stack

| Layer | Technology | Notes |
|-------|-----------|-------|
| **Language** | Python 3.x | Async/await throughout |
| **Web Framework** | FastAPI + Uvicorn/Gunicorn | REST API server |
| **Authentication** | JWT (PyJWT + python-jose) | Token-based auth |
| **Data Validation** | Pydantic | Request/response models |
| **Graph (default)** | NetworkX | In-memory, file-persisted |
| **Vector (default)** | NanoVectorDB | Lightweight, file-persisted |
| **KV (default)** | JSON files | Multi-process safe with shared memory |
| **Tokenization** | tiktoken | OpenAI-compatible token counting |
| **LLM Clients** | openai, anthropic, google-genai, ollama, aioboto3 | Provider SDKs |
| **Retry** | tenacity | Exponential backoff for LLM calls |

## 8. Dependencies

### Core (always required)
- `networkx`, `nano-vectordb` — Default storage backends
- `numpy`, `pandas` — Numerical/data processing
- `pydantic` — Data validation
- `tiktoken` — Tokenization
- `tenacity` — Retry logic
- `aiohttp` — Async HTTP

### API Server (`api` extra)
- `fastapi`, `uvicorn`, `gunicorn` — Web server
- `PyJWT`, `python-jose` — Authentication
- `httpx`, `python-multipart` — HTTP client and file uploads

### Storage Backends (optional, per backend)
- PostgreSQL: `asyncpg`, `pgvector`
- MongoDB: `pymongo`
- Neo4j: `neo4j`
- Redis: `redis`
- Milvus: `pymilvus`
- Qdrant: `qdrant-client`
- FAISS: `faiss-cpu` or `faiss-gpu`

### LLM Providers (optional, per provider)
- `openai` — OpenAI / Azure OpenAI
- `anthropic` — Claude models
- `google-genai` — Gemini
- `ollama` — Local LLM server
- `aioboto3` — AWS Bedrock

### Document Processing
- `pypdf`, `python-docx`, `python-pptx`, `openpyxl` — File format parsing
- `docling` — Advanced document parsing

## 9. Architectural Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| **Async-first** | All storage and LLM operations are async | Enables high concurrency for I/O-bound RAG workloads |
| **Dataclass orchestrator** | LightRAG is a `@dataclass`, not a class hierarchy | Configuration-as-code, simple instantiation, all params in one place |
| **Pluggable storage via string names** | Storage backends selected by class name string | Enables lazy imports, avoids requiring all backend dependencies |
| **Function-based LLM interface** | LLM providers expose async functions, not classes | Simpler composition, easy to wrap with caching/retry |
| **Namespace isolation** | Workspace + namespace tuple identifies each storage instance | Enables multi-tenant deployments without separate instances |
| **ContextGraph as subclass** | ContextGraph extends LightRAG rather than composing it | Access to all internals; overrides extraction pipeline cleanly |
| **Undirected graph edges** | All edges are bidirectional | Knowledge relationships are navigable in both directions |
| **Token budget system** | Entity, relation, and total token limits for context | Prevents context overflow while maintaining retrieval quality |

## 10. Context Graph Data Model

### 10.1 From Triples to Contextual Quadruples

Standard LightRAG represents knowledge as **triples**: `(head, relation, tail)` — e.g., `(VP_Smith, APPROVES, Discount_15pct)`. This captures *what* relationships exist but not *why*, *when*, or *how* they were established.

The Context Graph extension transforms triples into **contextual quadruples**: `(h, r, t, rc)`, where `rc` is a `RelationContext` that captures the operational reality behind each relationship.

```
Standard LightRAG Triple:
  (VP_Smith, APPROVES, Discount_15pct)

Context Graph Quadruple:
  (VP_Smith, APPROVES, Discount_15pct, rc={
      supporting_sentences: ["VP Smith approved the 15% discount for Q4"],
      temporal_info: "Valid for Q4 2026",
      quantitative_data: "15% discount, $50K deal value",
      decision_trace: "Exception to standard 10% cap due to strategic account",
      approved_by: "VP_Smith",
      approved_via: "slack",
      valid_from: "2026-10-01",
      valid_until: "2026-12-31",
      policy_ref: "DiscountPolicy_Standard",
      provenance: "Slack thread #deals-2026-10-01T14:30Z",
      confidence_score: 0.95
  })
```

### 10.2 RelationContext — The rc Component

**Source**: `context_graph_types.py:16` — `@dataclass`

The `RelationContext` captures 11 fields organized into four categories:

#### Evidence & Provenance

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `supporting_sentences` | `List[str]` | Verbatim quotes from source documents | `["VP Smith approved the 15% discount for Q4"]` |
| `provenance` | `Optional[str]` | Source reference (thread ID, timestamp, section) | `"Slack thread #deals-2026-10-01T14:30Z"` |
| `confidence_score` | `float` | Extraction reliability (0.0–1.0) | `0.95` |

#### Temporal Validity

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `temporal_info` | `Optional[str]` | Human-readable validity description | `"Valid for Q4 2026"` |
| `valid_from` | `Optional[str]` | ISO-8601 effective date | `"2026-10-01"` |
| `valid_until` | `Optional[str]` | ISO-8601 expiration date | `"2026-12-31"` |

#### Decision Lineage

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `decision_trace` | `Optional[str]` | The "why": rationale, exceptions, overrides | `"Exception to 10% cap for strategic account"` |
| `approved_by` | `Optional[str]` | Approver entity name | `"VP_Smith"` |
| `approved_via` | `Optional[str]` | Approval channel | `"slack"`, `"zoom"`, `"email"`, `"in_person"`, `"jira"`, `"system"` |
| `policy_ref` | `Optional[str]` | Policy followed or overridden | `"DiscountPolicy_Standard"` |

#### Quantitative Data

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `quantitative_data` | `Optional[str]` | Numerical metrics (budgets, percentages) | `"15% discount, $50K deal value"` |

#### Key Methods

| Method | Purpose |
|--------|---------|
| `to_dict()` / `to_json()` | Serialize to dict or JSON string |
| `from_dict()` / `from_json()` | Deserialize (unknown fields silently ignored; malformed JSON returns empty RC) |
| `is_empty()` | True if no meaningful content captured (checks sentences, temporal, quantitative, decision, provenance) |
| `is_active(as_of)` | Temporal validity check against `valid_from`/`valid_until`; True if neither date is set |
| `to_text()` | Human-readable rendering for LLM prompts |
| `merge(contexts)` | Combine multiple RCs: deduplicate sentences, first-non-None for scalars, max confidence |

#### Merge Strategy

When multiple chunks produce `RelationContext` for the same edge, `_collect_relation_context()` in `operate.py` merges them:

- **`supporting_sentences`**: Union of all sentences, deduplicated, order preserved
- **Scalar string fields**: First non-None value wins (temporal_info, decision_trace, etc.)
- **`confidence_score`**: Maximum across all contexts

### 10.3 ContextNode — Entity with Entity Context

**Source**: `context_graph_types.py:183` — `@dataclass`

Extends LightRAG's entity representation with the `(e, ec)` pattern from the Context Graph paper.

| Field | Type | Purpose |
|-------|------|---------|
| `entity_name` | `str` | Unique identifier (e.g., `"Lead_Alpha"`) |
| `entity_type` | `str` | Classification: `LEAD`, `OPPORTUNITY`, `STAKEHOLDER`, etc. |
| `description` | `str` | Multi-source summary via LLM Profiling |
| `attributes` | `Dict[str, str]` | State attributes (e.g., Lead Score, Stage, Industry) |
| `reference_links` | `List[str]` | External references (LinkedIn, CRM links) |

### 10.4 ContextEdge — Relationship as Quadruple

**Source**: `context_graph_types.py:207` — `@dataclass`

The programmatic representation of a contextual quadruple.

| Field | Type | Quadruple Role |
|-------|------|---------------|
| `source_id` | `str` | Head entity (h) |
| `target_id` | `str` | Tail entity (t) |
| `relation_type` | `str` | Relationship keyword (r) |
| `weight` | `float` | Relationship strength (default 1.0) |
| `context` | `RelationContext` | The relation context (rc) |

### 10.5 Relationship to Standard LightRAG Data Model

LightRAG and ContextGraph share the same underlying graph storage — ContextGraph adds the `relation_context` field to edges without changing the schema.

#### Standard LightRAG Edge Properties

```python
{
    "src_id": str,          # Source entity
    "tgt_id": str,          # Target entity
    "weight": float,        # Default 1.0
    "description": str,     # Relationship description
    "keywords": str,        # Comma-separated keywords
    "source_id": str,       # Source chunk key(s), joined by GRAPH_FIELD_SEP
    "file_path": str,       # Source file path
    "created_at": int,      # Timestamp
}
```

#### Context Graph Edge Properties (adds one field)

```python
{
    # ... all standard fields above, plus:
    "relation_context": str  # JSON-serialized RelationContext (optional)
}
```

The `relation_context` field is **optional** — standard LightRAG edges simply lack it. This means:
- ContextGraph is **fully backwards-compatible** with existing LightRAG data
- Mixed graphs (some edges with RC, some without) work correctly
- `get_edge_context()` returns `None` for edges without RC

### 10.6 Extraction: How Quadruples Are Produced

Standard LightRAG uses a **5-field** extraction format:

```
relation<|#|>source<|#|>target<|#|>keywords<|#|>description
```

ContextGraph uses a **6-field** format (the CG extraction prompt adds a 6th field):

```
relation<|#|>source<|#|>target<|#|>keywords<|#|>description<|#|>RELATION_CONTEXT_JSON
```

The 6th field is a **single-line compact JSON** object containing the RelationContext fields. The LLM is instructed to:
- Include only fields where information is present in the source text
- Limit `supporting_sentences` to 3 direct verbatim quotes
- Use `null` for fields not evidenced in the text
- Assign `confidence_score` based on extraction certainty

The extraction is handled by `extract_entities_with_context()` in `context_graph.py`, which uses the `cg_entity_extraction_system_prompt` prompt template and the CG-specific relationship parser `_handle_single_cg_relationship_extraction()` that accepts both 5-field and 6-field records.

### 10.7 Storage Format Across Backends

The `relation_context` is stored as a **JSON string** in all backends. The format is consistent regardless of the storage engine:

| Backend | Edge Storage | relation_context Format |
|---------|-------------|------------------------|
| **NetworkX** | Python dict in memory, persisted as GraphML XML | JSON string in edge property dict |
| **Neo4j** | Native relationship property | String property on `DIRECTED` relationship |
| **Memgraph** | Native relationship property | String property (Neo4j-compatible) |
| **PostgreSQL/AGE** | Apache AGE graph property | JSON-serialized string in Cypher property |
| **MongoDB** | Document in `{namespace}_edges` collection | String field in edge document |

#### Retrieval Pattern

All backends return edge properties as `dict[str, str] | None` from `get_edge()`. To access the RelationContext:

```python
edge = await graph_storage.get_edge(src, tgt)
rc_json = edge.get("relation_context")  # JSON string or None
if rc_json:
    rc = RelationContext.from_json(rc_json)  # Parsed dataclass
```

#### Decision Vector Storage

ContextGraph adds a dedicated vector store (`decisions_vdb`, namespace `VECTOR_STORE_DECISIONS`) that indexes the `decision_trace` text from RelationContext objects. This enables semantic precedent search via `find_precedents()` — finding past decisions similar to a given scenario. Each entry stores:

```python
{
    "content": rc.decision_trace,  # Embedded text
    "src_id": str,                 # Head entity
    "tgt_id": str,                 # Tail entity
}
```

### 10.8 Data Model Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    Knowledge Graph                               │
│                                                                  │
│  ┌──────────────┐     ContextEdge (h,r,t,rc)    ┌────────────┐ │
│  │  ContextNode  │─────────────────────────────▶│ ContextNode │ │
│  │              │     relation_type (r)          │            │ │
│  │ entity_name  │     weight                     │ entity_name│ │
│  │ entity_type  │     ┌─────────────────────┐    │ entity_type│ │
│  │ description  │     │  RelationContext(rc) │    │ description│ │
│  │ attributes   │     │                     │    │ attributes │ │
│  │ ref_links    │     │ supporting_sentences│    │ ref_links  │ │
│  └──────────────┘     │ temporal_info       │    └────────────┘ │
│                       │ quantitative_data   │                    │
│                       │ decision_trace  ──────▶ decisions_vdb   │
│                       │ provenance          │    (vector index)  │
│                       │ approved_by         │                    │
│                       │ approved_via        │                    │
│                       │ valid_from          │                    │
│                       │ valid_until         │                    │
│                       │ policy_ref          │                    │
│                       │ confidence_score    │                    │
│                       └─────────────────────┘                    │
│                                                                  │
│  Storage: Graph edges store rc as JSON string                    │
│  All backends use identical serialization format                 │
└─────────────────────────────────────────────────────────────────┘
```

## 11. CGR3 Reasoning Pipeline

### 11.1 Overview

CGR3 (**Context Graph Retrieve-Rank-Reason**) is an iterative multi-hop reasoning pipeline that leverages the enriched contextual quadruples in the knowledge graph. Unlike standard LightRAG query modes which perform a single retrieval pass, CGR3 loops through up to N iterations, accumulating context until the LLM determines it has enough information to answer the query.

**Entry point**: `ContextGraph.cgr3_query()` in `context_graph.py:798`

```python
answer = await cg.cgr3_query(
    query="Why was the 15% discount approved for MegaCorp?",
    mode="hybrid",        # Retrieval strategy per iteration
    max_iterations=3,     # Maximum R-R-R loops
    top_k=60,             # Entities/relations retrieved per iteration
)
```

### 11.2 Step-by-Step Flow Diagram

```
                         User Query
                             │
                             ▼
                    ┌─────────────────┐
                    │  Initialize      │
                    │  current_query   │  current_query = original query
                    │  accumulated = []│  accumulated_context = []
                    └────────┬────────┘
                             │
               ┌─────────────┼──── iteration = 1..max_iterations
               │             ▼
               │    ┌─────────────────┐
               │    │ STEP 1: RETRIEVE│
               │    │                 │
               │    │  aquery() with  │  Uses standard LightRAG retrieval
               │    │  only_need_     │  (mode: local/global/hybrid/mix)
               │    │  context=True   │  Returns raw context string
               │    │                 │  (entities, relations, RC, chunks)
               │    └────────┬────────┘
               │             │
               │             ▼
               │    accumulated_context.append(raw_context)
               │             │
               │             ▼
               │    ┌─────────────────┐
               │    │  STEP 2: RANK   │
               │    │                 │
               │    │  LLM evaluates  │  Prompt: cgr3_rank_prompt
               │    │  candidates by: │  Input: query + candidates text
               │    │  - Relevance    │  Output: JSON array of ranked IDs
               │    │  - RC quality   │  (best-effort; continues on failure)
               │    │  - Temporality  │
               │    │  - Confidence   │
               │    └────────┬────────┘
               │             │
               │             ▼
               │    ┌─────────────────┐
               │    │ STEP 3: REASON  │
               │    │                 │
               │    │  LLM assesses   │  Prompt: cgr3_reason_prompt
               │    │  sufficiency of │  Input: original query + ALL
               │    │  ALL accumulated│    accumulated context (joined)
               │    │  context        │  Output: JSON object
               │    └────────┬────────┘
               │             │
               │             ▼
               │    ┌─────────────────┐
               │    │ Sufficient?      │
               │    └───┬─────────┬───┘
               │        │Yes      │No
               │        ▼         ▼
               │   Return     ┌──────────────┐
               │   answer     │ Refine query  │
               │              │               │
               │              │ Add focus on  │  follow_up_entities or
               │              │ follow-up     │  missing_info appended
               │              │ entities      │  to current_query
               │              └───────┬───────┘
               │                      │
               └──────────────────────┘
                             │
                    (max_iterations reached OR
                     no follow-up entities OR
                     JSON parse failure)
                             │
                             ▼
                    ┌─────────────────┐
                    │ FALLBACK:        │
                    │ Final aquery()   │  Uses accumulated context as
                    │ with accumulated │  user_prompt (truncated to 4K chars)
                    │ context          │  to generate best available answer
                    └─────────────────┘
```

### 11.3 The Three Steps in Detail

#### Step 1: Retrieve

Each iteration calls the standard `aquery()` with `only_need_context=True`, which:
- Extracts keywords from the (possibly refined) query
- Performs vector similarity search on entity/relation/chunk embeddings
- Traverses the knowledge graph for related nodes and edges
- Assembles context including RelationContext data from edges
- Returns raw context text (no LLM generation)

The retrieval mode is configurable (default `hybrid`), and `top_k` controls how many items are retrieved (default 60).

**Key insight**: The query evolves between iterations. After the first iteration, `current_query` may include focus directives like `[Focus on: Entity_A, Entity_B]` or `[Also consider: missing information description]`, steering retrieval toward unexplored areas of the graph.

#### Step 2: Rank

The LLM receives the `cgr3_rank_prompt` with:
- The current query
- Iteration-labeled candidates text

The prompt instructs the LLM to evaluate candidates on four criteria:
1. **Semantic relevance** to the query
2. **RC quality** — specificity of supporting_sentences and decision_trace
3. **Temporal applicability** — whether temporal_info is relevant to query context
4. **Confidence score** — extraction reliability

**Output**: A JSON array of candidate IDs ordered by relevance.

**Fault tolerance**: If the LLM fails to produce valid JSON or the call fails entirely, the pipeline continues with an empty ranked list rather than aborting.

#### Step 3: Reason

The LLM receives the `cgr3_reason_prompt` with:
- The **original** query (not the refined version)
- **All** accumulated context from every iteration so far, joined by `---` separators

The prompt instructs the LLM to return a JSON object:

```json
{
    "is_sufficient": true|false,
    "answer": "The answer..." | null,
    "missing_info": "What's still needed..." | null,
    "follow_up_entities": ["Entity_A", "Entity_B"] | []
}
```

**Three possible outcomes**:
1. **Sufficient** (`is_sufficient: true`): Return the `answer` immediately
2. **Insufficient with follow-ups**: Append `[Focus on: entity1, entity2]` to the query and iterate
3. **Insufficient with missing info**: Append `[Also consider: missing description]` to the query and iterate

**Early termination**: If the reason step produces no follow-up entities and no missing info, the loop stops early to avoid wasteful iterations.

### 11.4 Context Accumulation

Context is **additive** across iterations — each iteration's retrieved context is appended to `accumulated_context[]`, never discarded. This means:

- Iteration 1 retrieves context about directly relevant entities
- Iteration 2 (guided by follow-up entities) retrieves context about indirectly related entities
- Iteration 3 fills remaining gaps identified by the reason step

The final reason prompt sees all context concatenated, enabling the LLM to synthesize information from multiple retrieval hops.

### 11.5 Prompt Strategy Summary

| Prompt | Template Key | Input | Output | Failure Behavior |
|--------|-------------|-------|--------|-----------------|
| **CG Extraction** | `cg_entity_extraction_system_prompt` | Source text chunk | Entities (4-field) + Relations (6-field with RC JSON) | Gleaning pass retries missed items |
| **CG Continue** | `cg_entity_continue_extraction_user_prompt` | Previous extraction + text | Missed/corrected entities and relations | Skipped if token limit exceeded |
| **CGR3 Rank** | `cgr3_rank_prompt` | Query + candidates | JSON array of ranked IDs | Empty list; pipeline continues |
| **CGR3 Reason** | `cgr3_reason_prompt` | Original query + all context | JSON: is_sufficient, answer, missing_info, follow_up_entities | Falls through to final generation |

### 11.6 Comparison with Standard Query Modes

| Aspect | Standard LightRAG Query | CGR3 Query |
|--------|------------------------|------------|
| **Retrieval passes** | Single pass | 1–N iterative passes (default max 3) |
| **Context accumulation** | One-shot retrieval | Additive across iterations |
| **Query refinement** | Static query | Query evolves with focus directives |
| **LLM calls (retrieval)** | 1 (keyword extraction) | 1 per iteration (keyword extraction) |
| **LLM calls (reasoning)** | 1 (final generation) | 2 per iteration (rank + reason) + optional final |
| **Multi-hop** | Limited to graph traversal within single retrieval | Explicit multi-hop via entity follow-ups |
| **RelationContext usage** | Included in retrieved context | Explicitly evaluated during ranking (RC quality, temporality) |
| **Sufficiency checking** | None — always generates answer | LLM judges whether context is sufficient |
| **Cost** | Lower (fewer LLM calls) | Higher (2-3x more LLM calls per iteration) |
| **Best for** | Direct factual questions | Complex questions requiring reasoning across multiple entities |
| **Entry point** | `aquery(query, QueryParam)` | `cgr3_query(query, mode, max_iterations, top_k)` |
| **Available modes** | local, global, hybrid, naive, mix, bypass | Uses any standard mode internally for retrieval step |

### 11.7 CGR3 Iteration Example

```
Query: "Why was the discount exception approved for MegaCorp, and does it comply with policy?"

Iteration 1:
  RETRIEVE → Finds: MegaCorp, discount approval, VP_Smith, 15% discount
             RC: decision_trace="Exception to 10% cap", approved_by="VP_Smith"
  RANK    → VP_Smith→MegaCorp ranked highest (relevant RC, high confidence)
  REASON  → is_sufficient: false
            missing_info: "Need policy details and compliance status"
            follow_up_entities: ["DiscountPolicy_Standard", "Finance_Team"]

Iteration 2:
  Query refined: "Why was the discount exception approved...
                  [Focus on: DiscountPolicy_Standard, Finance_Team]"
  RETRIEVE → Finds: DiscountPolicy_Standard (10% cap), Finance_Team review
             RC: policy_ref="DiscountPolicy_Standard", valid_until="2024-12-31"
  RANK    → Policy-related edges ranked highest
  REASON  → is_sufficient: true
            answer: "The 15% discount for MegaCorp was approved by VP Smith
                     as an exception to the standard 10% cap under
                     DiscountPolicy_Standard, justified by the five-year
                     relationship and competitive pressure from Salesforce.
                     The exception was time-bounded to Q4 2024."
```

## 12. Storage Architecture

### 12.1 Backend Matrix

Each storage category has multiple pluggable implementations. The default backends are file-based (no external dependencies).

| Backend | KV Storage | Vector Storage | Graph Storage | Doc Status | Env Vars Required |
|---------|-----------|---------------|--------------|------------|-------------------|
| **JSON/File** | JsonKVStorage | -- | -- | JsonDocStatusStorage | None |
| **NanoVectorDB** | -- | NanoVectorDBStorage | -- | -- | None |
| **NetworkX** | -- | -- | NetworkXStorage | -- | None |
| **FAISS** | -- | FaissVectorDBStorage | -- | -- | None |
| **PostgreSQL** | PGKVStorage | PGVectorStorage | PGGraphStorage | PGDocStatusStorage | `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DATABASE` |
| **MongoDB** | MongoKVStorage | MongoVectorDBStorage | MongoGraphStorage | MongoDocStatusStorage | `MONGO_URI`, `MONGO_DATABASE` |
| **Redis** | RedisKVStorage | -- | -- | RedisDocStatusStorage | `REDIS_URI` |
| **Neo4j** | -- | -- | Neo4JStorage | -- | `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD` |
| **Memgraph** | -- | -- | MemgraphStorage | -- | `MEMGRAPH_URI` |
| **Milvus** | -- | MilvusVectorDBStorage | -- | -- | `MILVUS_URI`, `MILVUS_DB_NAME` |
| **Qdrant** | -- | QdrantVectorDBStorage | -- | -- | `QDRANT_URL` |

**Defaults**: JsonKVStorage, NanoVectorDBStorage, NetworkXStorage, JsonDocStatusStorage

### 12.2 Backend Selection and Configuration

Backends are selected by class name string in the LightRAG/ContextGraph constructor:

```python
cg = ContextGraph(
    kv_storage="JsonKVStorage",            # or "PGKVStorage", "MongoKVStorage", etc.
    vector_storage="NanoVectorDBStorage",   # or "MilvusVectorDBStorage", etc.
    graph_storage="NetworkXStorage",        # or "Neo4JStorage", etc.
    doc_status_storage="JsonDocStatusStorage",
    working_dir="./storage",
    workspace="my_project",
)
```

Or via environment variables for the API server:

```
LIGHTRAG_KV_STORAGE=PGKVStorage
LIGHTRAG_VECTOR_STORAGE=PGVectorStorage
LIGHTRAG_GRAPH_STORAGE=PGGraphStorage
LIGHTRAG_DOC_STATUS_STORAGE=PGDocStatusStorage
POSTGRES_USER=lightrag
POSTGRES_PASSWORD=secret
POSTGRES_DATABASE=lightrag_db
```

#### Factory Pattern

The `_get_storage_class()` method uses a hybrid import strategy:

1. **Direct import** for 4 default backends (JsonKVStorage, NanoVectorDBStorage, NetworkXStorage, JsonDocStatusStorage) — no external dependencies
2. **Lazy import** via `lazy_external_import()` for all others — defers heavy dependency loading (e.g., `neo4j`, `pymongo`, `pymilvus`) until actually needed

The `STORAGES` registry in `kg/__init__.py` maps class names to module paths for lazy resolution.

### 12.3 Storage Instances

LightRAG creates **12 storage instances** from 4 backend types, distinguished by namespace:

| Instance | Category | Namespace | Purpose |
|----------|----------|-----------|---------|
| `full_docs` | KV | `full_docs` | Complete ingested documents |
| `text_chunks` | KV | `text_chunks` | Split text chunks |
| `llm_response_cache` | KV | `llm_response_cache` | Cached LLM responses |
| `full_entities` | KV | `full_entities` | Entity metadata and descriptions |
| `full_relations` | KV | `full_relations` | Relation metadata and descriptions |
| `entity_chunks` | KV | `entity_chunks` | Entity-to-chunk mappings |
| `relation_chunks` | KV | `relation_chunks` | Relation-to-chunk mappings |
| `entities_vdb` | Vector | `entities` | Entity embedding vectors |
| `relationships_vdb` | Vector | `relationships` | Relation embedding vectors |
| `chunks_vdb` | Vector | `chunks` | Chunk embedding vectors |
| `chunk_entity_relation_graph` | Graph | `chunk_entity_relation` | Main knowledge graph |
| `doc_status` | DocStatus | `doc_status` | Document processing status |

ContextGraph adds a 13th: `decisions_vdb` (Vector, namespace `decisions`).

### 12.4 Multi-Tenant Isolation

Storage instances are isolated by `{workspace}:{namespace}`. Multiple LightRAG/ContextGraph instances can share the same backend database without data collision:

- File-based backends: `kv_store_{workspace}_{namespace}.json`
- Neo4j/Memgraph: Workspace-prefixed labels
- MongoDB: `{workspace}_{namespace}` collections
- PostgreSQL: Workspace-scoped rows

### 12.5 Multi-Process Coordination

For multi-worker deployments (Gunicorn), `kg/shared_storage.py` provides:

- **`UnifiedLock`**: Abstracts `multiprocessing.Lock` and `asyncio.Lock` behind a single interface
- **Shared dictionaries**: Cross-process data access via `_shared_dicts`
- **Update flags**: `_update_flags` notify workers when storage has changed, enabling lazy reload
- **Keyed locks**: Namespace-specific fine-grained locking with automatic cleanup (300s TTL, cleanup at 500+ locks)
- **Pipeline status**: Per-workspace pipeline tracking for document processing progress

## 13. REST API Architecture

### 13.1 Server Stack

- **Framework**: FastAPI with automatic OpenAPI/Swagger documentation
- **ASGI Server**: Uvicorn (development) or Gunicorn with Uvicorn workers (production)
- **Entry points**: `lightrag-server` (Uvicorn) or `lightrag-gunicorn` (Gunicorn)
- **Default port**: 9621
- **CORS**: Configurable origins (default `*`), all methods and headers allowed

### 13.2 Route Groups

```
┌─────────────────────────────────────────────────────────────┐
│  FastAPI Application                                         │
│                                                              │
│  /documents/*       Document Routes      [documents]         │
│  /query, /query/*   Query Routes         [query]             │
│  /graph/*           Graph Routes         [graph]             │
│  /cgr3/*, /decisions/* Context Graph Routes [context-graph]  │
│  /api/*             Ollama Compat API    [ollama]            │
│                                                              │
│  /, /login, /health, /auth-status  Built-in endpoints        │
│  /docs, /redoc                     API documentation         │
│  /webui                            Web UI (if available)     │
└─────────────────────────────────────────────────────────────┘
```

### 13.3 Endpoint Summary

#### Document Routes (`/documents`)

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/documents/upload` | Upload single document file |
| POST | `/documents/insert` | Insert document by file path |
| POST | `/documents/scan` | Scan input directory for documents |
| POST | `/documents/commit` | Commit document to RAG pipeline |
| POST | `/documents/upload-by-stream` | Stream-based upload |
| POST | `/documents/retry-failed` | Retry failed document insertions |
| GET | `/documents/get-documents` | List all documents |
| GET | `/documents/get-document-status` | Get document processing status |
| POST | `/documents/{doc_id}/create-insight` | Generate document insights |
| GET | `/documents/{doc_id}/get-insight` | Retrieve document insights |
| DELETE | `/documents/{track_id}` | Cancel document scan |
| DELETE | `/documents/{doc_id}` | Delete document from RAG |
| DELETE | `/documents/clear-deleted` | Clear soft-deleted documents |

#### Query Routes

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/query` | RAG query (non-streaming) |
| POST | `/query/stream` | RAG query (NDJSON streaming) |
| POST | `/query/data` | Structured data retrieval (no LLM generation) |

#### Graph Routes

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/graph/label/list` | Get all entity types/labels |
| GET | `/graph/label/popular` | Get most-connected entities |
| GET | `/graph/label/search` | Fuzzy search labels |
| GET | `/graphs` | Get knowledge graph (with optional filters) |
| GET | `/graph/entity/exists` | Check entity existence |
| POST | `/graph/entity/edit` | Update entity (supports rename/merge) |
| POST | `/graph/entity/create` | Create new entity |
| POST | `/graph/relation/edit` | Update relationship |
| POST | `/graph/relation/create` | Create new relationship |
| POST | `/graph/entities/merge` | Merge duplicate entities |

#### Context Graph Routes (ContextGraph mode only; returns 503 otherwise)

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/cgr3/query` | CGR3 iterative reasoning query |
| GET | `/graph/edge/context` | Get RelationContext for specific edge |
| GET | `/graph/entity/edges-with-context` | Get all context-enriched edges for entity |
| POST | `/decisions/emit` | Store decision trace with approval metadata |
| GET | `/decisions/search` | Search decisions with filters |
| GET | `/decisions` | Retrieve decisions with pagination |

#### Ollama Compatibility API (`/api`)

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/version` | Ollama version info |
| GET | `/api/tags` | List available models |
| GET | `/api/ps` | List running models |
| POST | `/api/generate` | Text generation |
| POST | `/api/chat` | Chat completion with LightRAG integration |

### 13.4 Authentication

**Mechanism**: JWT (JSON Web Tokens) via `AuthHandler` class

- **Token creation**: `POST /login` with username/password (OAuth2 form)
- **Token validation**: Bearer token in `Authorization` header
- **Token payload**: `{sub: username, exp: expiration, role: "user"|"guest", metadata: {}}`
- **Expiration**: 48 hours (regular), 24 hours (guest)
- **Auto-renewal**: When token passes the renewal threshold (default 50% of TTL), a new token is returned in `X-New-Token` response header
- **API key auth**: Alternative via `LIGHTRAG_API_KEY` environment variable
- **Guest access**: When auth is disabled, guest tokens are auto-generated

**Configuration**:

| Variable | Default | Purpose |
|----------|---------|---------|
| `AUTH_ACCOUNTS` | (none) | User credentials: `"user1:pass1,user2:pass2"` |
| `TOKEN_SECRET` | `"lightrag-jwt-default-secret"` | JWT signing secret |
| `JWT_ALGORITHM` | `"HS256"` | JWT algorithm |
| `TOKEN_EXPIRE_HOURS` | `48` | Regular token TTL |
| `GUEST_TOKEN_EXPIRE_HOURS` | `24` | Guest token TTL |
| `TOKEN_AUTO_RENEW` | `true` | Auto-renew expiring tokens |
| `LIGHTRAG_API_KEY` | (none) | Static API key auth |

### 13.5 Server Configuration Reference

**Core Settings:**

| Variable | Default | Purpose |
|----------|---------|---------|
| `HOST` | `0.0.0.0` | Server bind address |
| `PORT` | `9621` | Server port |
| `WORKING_DIR` | `./rag_storage` | RAG data directory |
| `INPUT_DIR` | `./inputs` | Document input directory |
| `WORKSPACE` | `""` | Multi-tenant workspace name |
| `USE_CONTEXT_GRAPH` | `false` | Enable ContextGraph mode |
| `LOG_LEVEL` | `INFO` | Logging level |

**LLM & Embedding:**

| Variable | Default | Purpose |
|----------|---------|---------|
| `LLM_BINDING` | -- | Provider: `ollama`, `openai`, `gemini`, `azure_openai`, `aws_bedrock`, `lollms` |
| `LLM_MODEL` | `mistral-nemo:latest` | Model name |
| `LLM_BINDING_HOST` | -- | Provider endpoint URL |
| `LLM_BINDING_API_KEY` | -- | Provider API key |
| `EMBEDDING_BINDING` | -- | Embedding provider |
| `EMBEDDING_MODEL` | (binding default) | Embedding model name |
| `EMBEDDING_DIM` | (binding default) | Embedding dimensions |
| `MAX_ASYNC` | `10` | Max concurrent LLM calls |

**Retrieval:**

| Variable | Default | Purpose |
|----------|---------|---------|
| `TOP_K` | `60` | Entities/relations per query |
| `CHUNK_TOP_K` | `10` | Text chunks per query |
| `CHUNK_SIZE` | `1200` | Tokens per chunk |
| `CHUNK_OVERLAP_SIZE` | `100` | Overlap tokens |
| `COSINE_THRESHOLD` | `0.5` | Similarity threshold |
| `CGR3_MAX_ITERATIONS` | `3` | Max CGR3 iterations |

**Storage:**

| Variable | Default | Purpose |
|----------|---------|---------|
| `LIGHTRAG_KV_STORAGE` | `JsonKVStorage` | KV backend class |
| `LIGHTRAG_VECTOR_STORAGE` | `NanoVectorDBStorage` | Vector backend class |
| `LIGHTRAG_GRAPH_STORAGE` | `NetworkXStorage` | Graph backend class |
| `LIGHTRAG_DOC_STATUS_STORAGE` | `JsonDocStatusStorage` | Doc status backend class |

## 14. Architecture Risks & Improvement Opportunities

### 14.1 Code Complexity

**Total codebase: ~31,300 lines across 67 Python files.**

#### Files Exceeding 1000 Lines

| File | Lines | Risk |
|------|-------|------|
| `kg/postgres_impl.py` | 5,778 | **HIGH** — Single file implements KV, Vector, Graph, DocStatus for PostgreSQL |
| `operate.py` | 5,111 | **HIGH** — Core extraction + query logic in one monolith |
| `lightrag.py` | 4,079 | **HIGH** — Orchestrator, configuration, storage lifecycle, CRUD, query routing |
| `kg/mongo_impl.py` | 2,505 | HIGH — Same pattern as postgres: all 4 storage types in one file |
| `kg/neo4j_impl.py` | 1,877 | MEDIUM |
| `kg/shared_storage.py` | 1,717 | HIGH — Complex multi-process coordination |
| `api/lightrag_server.py` | 1,554 | HIGH — Server setup, middleware, LightRAG instantiation |
| `kg/milvus_impl.py` | 1,371 | MEDIUM |
| `kg/memgraph_impl.py` | 1,146 | MEDIUM |
| `kg/redis_impl.py` | 1,119 | MEDIUM |
| `llm/openai.py` | 1,020 | MEDIUM |

**Key finding**: ~40% of the codebase is concentrated in 3 files (`postgres_impl.py`, `operate.py`, `lightrag.py`).

#### Long Functions

| Function | File | Lines | Issue |
|----------|------|-------|-------|
| `__post_init__` | `lightrag.py:452-677` | ~226 | Storage setup, config normalization, embedding init all in one method |

### 14.2 Module Coupling

```
context_graph.py (11 internal imports)
    ├── lightrag.py (10 internal imports)
    │   ├── operate.py (6 internal imports)
    │   │   ├── base.py, prompt.py, utils.py
    │   │   └── kg/shared_storage.py
    │   ├── kg/* (all backends)
    │   └── llm/openai.py (direct import for token counting)
    ├── operate.py (shared dependency)
    └── prompt.py, utils.py, namespace.py
```

**Risk**: `context_graph.py` → `lightrag.py` → `operate.py` forms a tight dependency chain, and `context_graph.py` also imports directly from `operate.py`, creating a fragile triangle. Adding new dependencies between these modules risks circular imports.

### 14.3 Error Handling Assessment

**Strengths**:
- 12 custom exception types defined in `exceptions.py` (PipelineCancelledException, StorageNotInitializedError, InvalidResponseError, etc.)
- Most error handlers log before re-raising
- LLM calls use tenacity retry with exponential backoff

**Issues found**:

| Location | Issue | Severity |
|----------|-------|----------|
| `kg/milvus_impl.py` | `except Exception: pass` — silent failure | **HIGH** |
| `kg/shared_storage.py` (2 places) | `except Exception: pass` — cleanup errors silenced | MEDIUM |
| `llm/gemini.py` | Ambiguous except-pass-reraise pattern | MEDIUM |

**Recommendation**: Replace all `except Exception: pass` with at minimum `logger.warning()`. Silent failures in storage backends can cause data loss or inconsistent state.

### 14.4 Test Coverage Analysis

**232 tests across 21 test files.** Test framework: pytest with `@pytest.mark.asyncio` and `@pytest.mark.offline` markers.

#### Well-Tested

| Module | Tests | Coverage |
|--------|-------|----------|
| Context Graph types + API | 80 | Comprehensive (RelationContext, ContextNode, extraction, API routes, Phase 5 features) |
| Chunking algorithms | 56 | Comprehensive (token boundaries, multi-token chars, edge cases) |
| PostgreSQL storage | 26 | Moderate (migrations, retries, index naming) |
| API token renewal | 11 | Good (rate limiting, guest vs user) |

#### Critical Gaps

| Module | Lines | Tests | Risk |
|--------|-------|-------|------|
| `operate.py` | 5,111 | <5 indirect | **CRITICAL** — Core query logic (kg_query, naive_query, keyword extraction) untested |
| `lightrag.py` | 4,079 | 0 direct | **CRITICAL** — Main orchestrator never tested directly |
| LLM providers (9 total) | ~5,000 | 0 | **HIGH** — All LLM calls use mocks; no validation of prompt formatting or API error handling |
| `auth.py` | ~100 | 0 direct | HIGH — JWT creation/validation, role-based access untested |
| MongoDB backend | 2,505 | 0 | HIGH |
| Redis backend | 1,119 | 0 | HIGH |
| Milvus backend | 1,371 | 0 | HIGH |
| FAISS backend | ~800 | 0 | MEDIUM |
| Multi-process coordination | 1,717 | 11 indirect | MEDIUM — Only workspace isolation tested |

**Assessment**: The test suite is well-structured for what it covers, but ~60% of the codebase has no dedicated tests. Heavy mock usage hides integration issues.

### 14.5 Tech Debt Catalogue

| ID | Item | Severity | Location | Description |
|----|------|----------|----------|-------------|
| TD-01 | Deprecated methods retained | MEDIUM | `lightrag.py:1193,1205` | `insert_custom_kg`, `insert_custom_kg_batch` marked TODO:deprecated but still present |
| TD-02 | Deprecated endpoint | MEDIUM | `document_routes.py:2696` | `/documents/get-documents` deprecated in favor of `/documents/paginated` |
| TD-03 | Deprecated logger setup | LOW | `lightrag.py:162` | Duplicate logger setup, TODO says use `utils.py` version |
| TD-04 | Unclear TODO | LOW | `lightrag.py:124` | `TODO: TO REMOVE @Yannick` — stale contributor reference |
| TD-05 | Deprecated constant | LOW | `constants.py:56` | `DEFAULT_CONVERSATION_HISTORY_MAX_TURNS` unused |
| TD-06 | Storage backend duplication | HIGH | `kg/*.py` | 12 backends implement ~40 common methods with similar patterns; no template/base implementation |
| TD-07 | Hardcoded batch sizes | MEDIUM | various `kg/*.py` | Batch sizes (200, 500, 1000) hardcoded per backend instead of centralized |
| TD-08 | Monolithic operate.py | HIGH | `operate.py` | 5,111 lines mixing extraction, query, merging, token management — should be split |
| TD-09 | 226-line `__post_init__` | MEDIUM | `lightrag.py:452` | Complex initialization logic should be extracted into helper methods |

### 14.6 Improvement Recommendations

#### Priority 1 — High Impact, Low Effort

| Recommendation | Effort | Impact | Rationale |
|----------------|--------|--------|-----------|
| Fix silent `except: pass` (3 locations) | 1 hour | HIGH | Prevents silent data corruption in storage backends |
| Add tests for `operate.py` core query functions | 2-3 days | HIGH | kg_query and naive_query are the most critical untested paths |
| Extract `__post_init__` into helpers | 1 day | MEDIUM | Improves testability and readability of LightRAG initialization |
| Remove deprecated code with TODO markers | 1 day | LOW | Reduces confusion and dead code |

#### Priority 2 — High Impact, Medium Effort

| Recommendation | Effort | Impact | Rationale |
|----------------|--------|--------|-----------|
| Split `operate.py` into extraction/query/merge modules | 1 week | HIGH | Reduces coupling, enables independent testing |
| Add LLM provider unit tests with mocked HTTP | 1 week | HIGH | Validates prompt formatting and error handling per provider |
| Add auth system tests | 2-3 days | HIGH | JWT validation is a security-critical path |
| Create storage backend base template with shared logic | 1-2 weeks | HIGH | Reduces 12x duplication of common patterns (upsert_node, get_edge, etc.) |

#### Priority 3 — Strategic, Higher Effort

| Recommendation | Effort | Impact | Rationale |
|----------------|--------|--------|-----------|
| Introduce dependency injection between context_graph/lightrag/operate | 2-3 weeks | HIGH | Breaks coupling triangle, enables modular testing |
| Add E2E integration tests (ingest → query) | 1-2 weeks | HIGH | Validates full pipeline; catches cross-module regressions |
| Extract `postgres_impl.py` into 4 separate files | 1 week | MEDIUM | 5,778-line file is unmaintainable; separate KV, Vector, Graph, DocStatus |
| Formalize storage interface contracts with Protocol classes | 1 week | MEDIUM | Enables static type checking of backend implementations |
| Add deprecation timeline with version markers | 1 day | LOW | Replace bare TODOs with `@deprecated(since="1.4", remove_in="2.0")` |

### 14.7 Coding Standards for Future Development

Based on the codebase analysis, the following standards should be observed:

1. **File size limit**: No Python file should exceed 2,000 lines. Split at logical boundaries (extraction, query, storage).

2. **Function length**: No function should exceed 100 lines. Extract helpers for complex logic.

3. **Error handling**: Never use bare `except: pass`. At minimum log a warning. Use the custom exception types in `exceptions.py`.

4. **Storage backends**: New backends should use the base abstract methods from `base.py`. Shared logic should be extracted into utility functions rather than duplicated.

5. **Testing**: Every new module must have a corresponding test file. New features require both unit tests (mocked) and integration test markers. Target: at least one test per public method.

6. **Constants**: All magic numbers must be defined in `constants.py`. No hardcoded values in implementation files.

7. **Deprecation**: Mark deprecated code with `@deprecated` decorator and include version numbers. Remove after one minor version.

8. **Imports**: Avoid importing from deep module paths. Use `__init__.py` exports. Never create circular imports between `context_graph`, `lightrag`, and `operate`.
