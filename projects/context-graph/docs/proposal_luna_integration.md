# Executive Summary

Luna is a multi-tenant, AI-powered customer engagement platform that automates sales communications across WhatsApp, Facebook Messenger, and SMS. It serves dozens of company tenants with intelligent conversation assistance, opportunity management, and analytics — powered by leading LLM providers including Anthropic Claude, OpenAI GPT, Google Gemini, and DeepSeek.

**Context Graph** is a knowledge graph technology that extends traditional entity-relationship storage with rich contextual metadata. Where standard systems store simple facts like *"Sarah Chen approved MegaCorp's deal"*, Context Graph captures the full decision context: *who* approved it, *why*, *when* it's valid, *what policy* was followed, and *how confident* the system is in the extraction. This enables sophisticated reasoning, auditable decision trails, and precedent-based intelligence.

This proposal presents the integration of Context Graph into Luna's existing AI stack. The integration adds five new capabilities — conversation memory, KG-augmented AI suggestions, decision tracking, multi-hop reasoning for analytics, and precedent search — delivered through a phased, feature-flag-gated rollout over approximately 7 weeks with an estimated 13 developer-days of effort.

| Capability | What Luna Gets | How Context Graph Delivers It |
|---|---|---|
| **Conversation Memory** | AI agents recall facts from all past conversations | Knowledge graph entities and relations extracted from chat history |
| **Decision Audit Trail** | Traceable record of who approved what, when, and why | Decision trace emission with full contextual metadata |
| **Temporal Reasoning** | "What changed since last quarter?" queries | Temporal validity fields on every relationship |
| **Precedent Lookup** | "Have we handled this scenario before?" | Semantic search on historical decision records |
| **Multi-Hop Reasoning** | Complex queries spanning multiple entities | CGR3 iterative Retrieve-Rank-Reason pipeline |
| **Cross-Customer Insights** | Patterns across customers within a company | Company-scoped knowledge graph with aggregated relations |

\newpage

# Current State: The Luna Platform

## Platform Overview

Luna operates as a comprehensive backend for AI-assisted sales engagement. The platform manages the full customer lifecycle — from initial contact through messaging channels, through AI-powered conversation assistance, to opportunity closure and follow-up automation.

**Key platform characteristics:**

- **Multi-Tenant**: Each company operates in a fully isolated environment with its own configuration, data, and AI settings
- **Multi-Channel**: Unified messaging across WhatsApp Business API, Facebook Messenger, and Twilio SMS
- **AI-First**: Five LLM providers (OpenAI, Anthropic, Google, DeepSeek, Meta) with automatic failover and streaming support
- **Async Architecture**: FastAPI with async MySQL, Redis caching, and ARQ background workers for high-concurrency workloads
- **Real-Time**: WebSocket-based live collaboration between sales teams and AI assistants

## Architecture at a Glance

```
                            LUNA PLATFORM
  ┌──────────────────────────────────────────────────────────┐
  │                                                          │
  │  ┌──────────┐  ┌──────────────┐  ┌───────────────────┐  │
  │  │ FastAPI   │  │ ARQ Workers  │  │ Insighter Agent   │  │
  │  │ HTTP API  │  │ (background  │  │ (ADK analytics    │  │
  │  │ (Port     │  │  processing) │  │  with Redshift    │  │
  │  │  2083)    │  │              │  │  SQL access)      │  │
  │  └─────┬─────┘  └──────┬──────┘  └────────┬──────────┘  │
  │        │               │                   │             │
  │  ┌─────┴───────────────┴───────────────────┴───────────┐ │
  │  │                 Service Layer                        │ │
  │  │  Opportunities · Messages · Contacts · Assignments  │ │
  │  └─────────────────────────┬───────────────────────────┘ │
  │                            │                             │
  │  ┌─────────────────────────┴───────────────────────────┐ │
  │  │   MySQL (RDS)  │  Redis  │  Redshift  │  pgvector   │ │
  │  └─────────────────────────────────────────────────────┘ │
  └──────────────────────────────────────────────────────────┘
```

## Current AI Capabilities

Luna's AI layer provides intelligent conversation assistance with context-aware response generation, multi-language translation, and structured output parsing. The system processes customer messages in real time, applying a three-phase prompt chain (analyze → reason → respond) with up to 40 days of conversation history as context.

**Existing RAG capability**: Luna currently uses PostgresML (Korvus) with OpenAI embeddings for document-level semantic search, enabling retrieval-augmented generation for product information and company knowledge bases.

## The Gap: What Luna Lacks Today

Despite sophisticated AI capabilities, Luna's current architecture has a structural limitation: **each AI interaction is essentially stateless across conversations**. The system can reference the current conversation history, but it cannot:

- Recall facts and relationships from *previous* customer conversations
- Track the chain of decisions made about a customer or opportunity over time
- Answer "why" questions that require reasoning across multiple data points
- Identify patterns and precedents from similar past situations
- Provide auditable decision trails for compliance purposes

**Context Graph directly addresses this gap** by adding a persistent, structured knowledge layer that accumulates intelligence over time.

\newpage

# Context Graph Technology

## What is a Knowledge Graph?

A knowledge graph is a structured representation of real-world entities and their relationships. Rather than storing data in flat tables, a knowledge graph captures the connections between people, companies, products, decisions, and events — enabling queries that follow these connections to discover insights.

**Traditional knowledge graphs** store relationships as simple triples: `(Entity A) → [relationship] → (Entity B)`. For example: *"Sarah Chen approves MegaCorp's deal"*. While useful, this loses critical context — when was it approved? Why? Under what policy? With what confidence?

## The Innovation: Contextual Quadruples

Context Graph extends the traditional triple to a **contextual quadruple**: `(head, relation, tail, RelationContext)`. The RelationContext is a rich metadata envelope that captures the full decision lineage of each relationship.

### Concrete Example

**Traditional Knowledge Graph (limited):**

A standard system would store:

```
  (Sarah Chen) ──[APPROVES]──> (MegaCorp Deal)
```

This tells us *what* happened, but nothing about *why*, *when*, *how*, or under what authority.

**Context Graph (rich and actionable):**

```
  (Sarah Chen) ──[APPROVES]──> (MegaCorp Deal)

  RelationContext:
    decision_trace:    "Approved 20% discount citing 5-year
                        relationship and Salesforce competition"
    approved_by:       "Sarah Chen (VP of Sales)"
    approved_via:      "in_person"
    valid_from:        "2024-08-14"
    valid_until:       "2024-12-31"
    policy_ref:        "DiscountPolicy_Standard"
    quantitative_data: "20% discount on enterprise tier"
    confidence_score:  0.97
    provenance:        "Slack #deals-review, August 14, 2024"
```

This single record captures WHO approved, WHAT they approved, WHY, HOW they communicated it, WHEN it is valid, and WHERE the information came from.

### RelationContext: 11 Fields Across 4 Categories

| Category | Fields | Purpose |
|---|---|---|
| **Temporal** | `valid_from`, `valid_until`, `temporal_info` | When is this relationship valid? Enables time-scoped queries |
| **Decision** | `decision_trace`, `approved_by`, `approved_via` | Who decided this, why, and through what channel? |
| **Provenance** | `provenance`, `supporting_sentences`, `policy_ref` | Where did this come from? What evidence supports it? |
| **Quantitative** | `quantitative_data`, `confidence_score` | What are the numbers? How reliable is this extraction? |

## CGR3: Multi-Hop Reasoning Pipeline

Context Graph includes a proprietary reasoning engine called **CGR3** (Contextual Graph Retrieve-Rank-Reason). Unlike standard search, CGR3 performs iterative multi-hop reasoning:

```
  ┌──────────┐     ┌──────────┐     ┌──────────┐
  │          │     │          │     │          │
  │ RETRIEVE │────>│   RANK   │────>│  REASON  │
  │          │     │          │     │          │
  │ Gather   │     │ Score by │     │ Enough   │──> Answer
  │ candidate│     │ relevance│     │ context? │
  │ entities │     │ with LLM │     │          │
  │ & edges  │     │          │     │ No? ─────│──> Iterate
  └──────────┘     └──────────┘     └──────────┘
```

**Why this matters**: Standard database queries can tell you *what* happened. CGR3 can tell you *why* it happened by following chains of relationships across the knowledge graph. For example: *"Why are we losing enterprise deals in Q4?"* — CGR3 traces connections between customer interactions, pricing decisions, competitor mentions, and outcomes to construct an evidence-based answer.

## Academic Foundation

The Context Graph methodology is grounded in peer-reviewed research by IDEA Research (International Digital Economy Academy) and the Chinese University of Hong Kong. Key benchmark results:

| Benchmark | CGR3 Performance | Improvement |
|---|---|---|
| Knowledge Graph Completion (Hits@1) | 26.3% – 30.1% | **+33% average** over baselines |
| QALD10-en Question Answering | 54.7% accuracy | **+43.6%** vs. no-context approach |
| WikiWebQuestion | 78.8% accuracy | **+17.1%** vs. no-context approach |

CGR3 achieves state-of-the-art results as a **training-free prompting approach**, outperforming even fine-tuned methods on standard benchmarks.

\newpage

# Integration Architecture

## Five Integration Points

The integration connects Luna and Context Graph through five well-defined touchpoints, each adding a distinct capability:

```
  LUNA                              CONTEXT GRAPH
  ────                              ─────────────
  ┌────────────────┐    IP-1       ┌────────────────┐
  │ Chat History   ├─────────────> │ Knowledge      │
  │ (messages)     │   Ingest      │ Graph          │
  └────────────────┘               └───────┬────────┘
                                           │
  ┌────────────────┐    IP-2               │
  │ AI Agent       │ <─────────────────────┤
  │ (suggestions)  │   KG-Augmented        │
  └────────────────┘   Context             │
                                           │
  ┌────────────────┐    IP-3       ┌───────┴────────┐
  │ Opportunity    ├─────────────> │ Decision       │
  │ Status Change  │   Decision    │ Tracker        │
  └────────────────┘   Tracking    └────────────────┘
                                           │
  ┌────────────────┐    IP-4               │
  │ Insighter      │ <─────────────────────┤
  │ Analytics      │   CGR3 Reasoning      │
  └────────────────┘                       │
                                           │
  ┌────────────────┐    IP-5       ┌───────┴────────┐
  │ Follow-up      │ <───────────> │ Precedent      │
  │ Automation     │  Precedents   │ Search         │
  └────────────────┘               └────────────────┘
```

### IP-1: Conversation Ingestion

Customer conversations are automatically processed to extract entities (people, products, dates, decisions) and their relationships into the knowledge graph. This happens in batches — on conversation close or periodically — to manage LLM processing costs.

### IP-2: KG-Augmented AI Suggestions

When Luna's AI generates a suggestion for a sales representative, it first queries the knowledge graph for relevant context about the customer, their history, and similar past interactions. This context is injected into the AI prompt, producing more informed and personalized recommendations.

### IP-3: Decision Tracking

Every significant business event — opportunity status changes, pricing approvals, template sends — is recorded as a decision trace in the knowledge graph with full contextual metadata (who, what, why, when, how).

### IP-4: CGR3 Reasoning for Analytics

Luna's Insighter analytics agent gains a new tool for querying the knowledge graph using multi-hop CGR3 reasoning. This enables complex analytical questions that cannot be answered by SQL alone, such as *"What decisions led to this customer's churn?"*

### IP-5: Precedent Search for Follow-ups

The follow-up automation system can search for similar past situations and their outcomes before deciding how to handle a current customer scenario, applying institutional learning automatically.

## Multi-Tenant Data Isolation

Each company tenant receives its own isolated knowledge graph instance. Data never crosses tenant boundaries. This mirrors Luna's existing multi-tenant architecture and ensures complete data separation.

## Feature Flag Architecture

Every integration capability is independently toggleable per company through feature flags:

| Feature Flag | Controls |
|---|---|
| `context_graph_enabled` | Master on/off switch |
| `cg_auto_ingest` | Automatic conversation ingestion |
| `cg_ai_augmentation` | KG context injection into AI suggestions |
| `cg_decision_tracking` | Decision trail recording |
| `cg_insighter_tool` | Knowledge graph tool in Insighter |

This enables gradual rollout, per-company customization, and **instant rollback** — if any issue arises, disabling a feature flag immediately returns Luna to its prior behavior with zero downtime.

\newpage

# Technical Benefits

Integrating Context Graph into Luna delivers measurable technical advantages across the platform:

| Benefit | Description |
|---|---|
| **Structured Conversation Memory** | AI agents access facts from all past conversations, not just the current one. The knowledge graph accumulates intelligence over time, building a comprehensive picture of each customer relationship. |
| **Multi-Hop Reasoning** | Answer complex queries that span multiple entities and relationships. CGR3 can trace chains of cause and effect that flat database queries cannot express. |
| **LLM-Agnostic Architecture** | Context Graph uses pluggable LLM adapters. The integration reuses Luna's existing Anthropic and OpenAI API keys — no new AI provider dependencies. |
| **Existing Infrastructure Reuse** | The integration shares Luna's Anthropic/OpenAI keys, can leverage the existing pgvector deployment, and runs within Luna's async Python ecosystem. No new infrastructure is required for Phase 1. |
| **Async-Native Compatibility** | Both Luna and Context Graph are built on Python's asyncio framework. There is zero impedance mismatch — all operations integrate naturally with Luna's non-blocking architecture. |
| **Pluggable Storage Backends** | Context Graph supports 19+ storage backends. Start with lightweight file-based storage for fast prototyping, then migrate to PostgreSQL and pgvector for production scale — with no code changes. |
| **Cost-Efficient Design** | Batch ingestion (not per-message), LLM response caching, and per-company activation controls ensure costs scale proportionally with usage and value delivered. |

\newpage

# Business Benefits

## Enhanced Sales Representative Productivity

AI suggestions enriched with complete customer history eliminate the need for sales representatives to manually research past interactions. When a returning customer reaches out, Luna's AI already knows their history, preferences, and the outcomes of previous engagements. Representatives receive contextual, actionable recommendations rather than generic responses — reducing time-to-resolution and increasing throughput.

## Improved Customer Engagement Quality

Responses informed by precedent data and relationship history are more consistent, relevant, and personalized. The system can reference that *"we offered this customer a discount last quarter"* or that *"similar customers responded well to this approach"* — producing interactions that feel informed and attentive rather than transactional.

## Data-Driven Decision Making

Luna's Insighter analytics agent currently answers "what" questions through SQL queries against Redshift. With CGR3 reasoning, Insighter can now answer "why" questions: *"Why are we losing enterprise deals in the EMEA region?"* or *"What patterns distinguish our fastest-closing opportunities?"* — reasoning across entities, relationships, and decision history that cannot be expressed in SQL.

## Decision Accountability and Compliance

Every pricing exception, template approval, and status change is recorded with full provenance: who approved it, when, why, under what policy, and with what supporting evidence. This creates a complete, searchable audit trail that serves both operational review and regulatory compliance requirements. The `policy_ref` field explicitly links each decision to the company policy that was followed (or overridden).

## Faster Team Onboarding

New sales representatives immediately inherit the full knowledge graph of their assigned accounts. Rather than spending weeks reading through old conversation logs to understand a customer's history, the knowledge graph provides a structured, queryable summary of all relevant relationships, decisions, and context — dramatically reducing the ramp-up period.

## Cross-Customer Pattern Recognition

By analyzing the knowledge graph across all customers within a company tenant, managers can identify winning strategies, common objection patterns, and successful approaches. *"Which talk track leads to the highest close rate for enterprise SaaS deals?"* becomes an answerable question, backed by evidence from actual conversation data.

## Competitive Differentiation

Knowledge graph-powered conversation intelligence is an emerging capability that few customer engagement platforms offer today. This positions Luna ahead of competitors who rely on stateless AI interactions, offering a genuinely differentiated feature for enterprise sales teams.

\newpage

# Additional Strategic Benefits

## Compliance and Audit Readiness

Regulated industries increasingly require demonstrable decision trails. Context Graph provides exactly this — every decision is timestamped, attributed, and linked to its evidence and governing policy. An auditor can query: *"Show all pricing exceptions above 15% approved in Q3"* and receive not just the list, but the full context of each decision.

## Scalability Path

The architecture supports growth from 10 to 1,000+ company tenants without fundamental changes. Key scaling mechanisms:

- **LRU instance caching** keeps memory bounded regardless of tenant count
- **Pluggable storage backends** allow migration from files to PostgreSQL/pgvector/Neo4j as data volumes grow
- **Dedicated ARQ queue** for ingestion prevents impact on Luna's existing background processing
- **Per-company configuration** allows resource allocation aligned with customer tier

## Zero-Downtime Deployment

Feature flags mean Context Graph can be activated company by company, capability by capability, without restarting Luna or affecting any other tenant. There is no "big bang" deployment — the integration is purely additive, and Luna operates exactly as before for any company where Context Graph is not enabled.

## Research-Backed Technology

The CGR3 reasoning methodology is grounded in peer-reviewed academic research, achieving state-of-the-art results on standard knowledge graph benchmarks. This provides confidence that the underlying technology is sound, validated, and represents genuine advancement rather than speculative innovation.

## Vendor Independence

Context Graph's LLM-agnostic design means the integration is not locked to any single AI provider. If Luna switches primary LLM providers or adds new ones, the knowledge graph layer adapts through its pluggable adapter architecture — protecting the investment from vendor dependency.

\newpage

# Risk Assessment

## Technical Risks

| Risk | Severity | Likelihood | Mitigation |
|---|---|---|---|
| **Increased LLM API costs** — Knowledge extraction uses LLM calls during ingestion | High | High | Batch ingestion (not per-message), LLM response caching, configurable per-company activation, cost monitoring dashboard |
| **AI suggestion latency** — KG query adds 1–3 seconds to response generation | Medium | High | Async pre-fetch while building prompt, cached recent queries, make augmentation optional per-request |
| **Storage growth** — Knowledge graph data grows with each ingested conversation | Medium | Medium | Configurable retention policies, LRU eviction of stale entities, periodic cleanup, S3 archival path |
| **Multi-tenant data leakage** — Incorrect company scoping could expose cross-tenant data | Critical | Low | Strict company isolation by design (separate storage directories), no cross-tenant query capability, code review gates |
| **LightRAG API stability** — Context Graph depends on an evolving open-source codebase | Medium | Medium | Pin to specific version, comprehensive integration tests as contract tests, abstract behind internal adapter layer |

## Operational Risks

| Risk | Severity | Likelihood | Mitigation |
|---|---|---|---|
| **Disk and memory pressure** — Multiple ContextGraph instances consume server resources | Medium | Medium | LRU eviction with configurable max instances (default 50), lazy initialization, monitoring alerts |
| **ARQ queue saturation** — Ingestion jobs compete with existing background tasks | Medium | Low | Dedicated `cg_ingest` queue with separate concurrency limits, priority scheduling |

## Financial Risks

| Risk | Severity | Likelihood | Mitigation |
|---|---|---|---|
| **Incremental API costs** — Embedding and extraction calls per company | Medium | High | Estimated at less than $50/company/month for typical usage; configurable activation controls costs to paying tiers |
| **Development investment** — 13 developer-days across 4 phases | Low | — | Phased approach delivers value incrementally; Phase 1 alone provides core capabilities |

\newpage

# Implementation Roadmap

## Phased Delivery Plan

The integration is delivered across five phases, each building on the previous and independently valuable:

### Phase 1: Foundation (Weeks 1–2, ~5 developer-days)

Build the core integration module within Luna's codebase:

- LLM and embedding adapter layer (bridges Luna's Anthropic/OpenAI to Context Graph)
- Per-company ContextGraph instance manager with LRU caching
- Conversation ingestion service
- Knowledge graph query service (standard + CGR3 + precedent search)
- Background ARQ task for batch ingestion

**Milestone**: First company's conversations ingested into a knowledge graph; basic queries returning results.

### Phase 2: Luna Feature Integration (Weeks 3–4, ~3.5 developer-days)

Connect Context Graph to Luna's existing features:

- Inject knowledge graph context into AI suggestion generation
- Record opportunity status changes as decision traces
- Add knowledge graph reasoning tool to Insighter analytics agent
- Connect precedent search to follow-up automation

**Milestone**: AI suggestions enriched with customer history; decisions tracked automatically.

### Phase 3: Configuration and Administration (Weeks 4–5, ~2 developer-days)

Build the configuration layer:

- Database migration for per-company CG configuration table
- Feature flag integration with Luna's company settings
- Optional REST admin endpoints for monitoring and debugging

**Milestone**: Companies can be individually enabled/disabled via configuration UI.

### Phase 4: Testing and Quality Assurance (Weeks 5–6, ~3 developer-days)

Comprehensive testing:

- Unit tests for all integration module components
- Integration tests for ingestion and query round-trips
- End-to-end test: full conversation flow through KG to augmented AI suggestion

**Milestone**: All tests passing; ready for pilot deployment.

### Phase 5: Pilot and General Availability (Week 7+)

Controlled rollout:

- Enable for a single internal test company
- Expand to 3–5 pilot companies with monitoring
- Measure LLM costs, query latency, storage growth, and user feedback
- General availability as opt-in feature flag per company

**Milestone**: Production-ready feature available to all qualifying companies.

## Rollback Capability

At every phase, rollback is instant and risk-free:

1. Set `context_graph_enabled = false` for the affected company
2. Luna continues operating exactly as before — Context Graph is purely additive
3. Knowledge graph data is preserved on disk for future re-enablement
4. No data migration or schema rollback required

\newpage

# Future Work

Beyond the initial integration, Context Graph opens several strategic directions for Luna's evolution:

## Production Storage Migration

Migrate from lightweight file-based storage to PostgreSQL and pgvector for enterprise-scale deployments. This leverages Luna's existing database infrastructure and provides better performance, backup capabilities, and operational tooling for large knowledge graphs.

## Cross-Company Knowledge Sharing

With explicit opt-in consent, create shared "industry knowledge" graphs that aggregate anonymized patterns across company tenants. This enables benchmarking and best-practice recommendations: *"Companies in your industry with similar deal sizes typically close 20% faster when using this approach."*

## Visual Knowledge Graph Explorer

Build an interactive dashboard that allows managers to visually explore the knowledge graph — seeing customer relationships, decision chains, and entity connections as a navigable network visualization rather than text-based queries.

## Automated Sales Playbook Generation

Use precedent search and CGR3 reasoning to automatically generate sales playbooks from historical wins. The system identifies the communication patterns, decision sequences, and timing that led to successful outcomes, and packages them as reusable templates for the team.

## Real-Time Knowledge Streaming

As LLM costs decrease over time, move from batch ingestion to per-message knowledge extraction, enabling truly real-time knowledge graph updates that reflect the latest conversation developments immediately.

## Multi-Language Knowledge Graphs

Extend knowledge extraction to support Luna's multi-language capabilities, building knowledge graphs from conversations in Hebrew, Portuguese, and other supported languages — enabling cross-language insights and reasoning.

\newpage

# Conclusion

The Context Graph integration represents a strategic enhancement to Luna's AI capabilities — transforming it from a system that assists with individual conversations to one that accumulates, reasons over, and leverages institutional knowledge across all customer interactions.

**The core value proposition is clear**: Luna's AI becomes smarter with every conversation, every decision, and every outcome. Sales representatives get more informed suggestions, managers get deeper analytics, and the organization builds a growing, queryable knowledge base that compounds in value over time.

**The risk profile is favorable**: A phased, feature-flag-gated rollout ensures that value is delivered incrementally and rollback is always instant. The integration reuses Luna's existing infrastructure, requires no new external dependencies, and is built on academically validated technology.

**The investment is modest**: Approximately 13 developer-days across 4 implementation phases, with the first phase delivering core capabilities within 2 weeks.

**We recommend approval to proceed with Phase 1 development**, enabling the foundation for knowledge graph integration and validating the approach with a single test company before expanding to broader deployment.

\newpage

# Appendix A: Glossary of Key Terms

| Term | Definition |
|---|---|
| **Knowledge Graph** | A structured database of entities (people, companies, products) and the relationships between them, enabling queries that follow connections to discover insights |
| **Contextual Quadruple** | An extended relationship record `(head, relation, tail, context)` that stores not just what the relationship is, but why it exists, when it is valid, and who established it |
| **RelationContext** | The metadata envelope attached to each relationship, containing 11 fields across temporal, decision, provenance, and quantitative categories |
| **CGR3** | Contextual Graph Retrieve-Rank-Reason — an iterative reasoning pipeline that performs multi-hop queries across the knowledge graph to answer complex questions |
| **RAG** | Retrieval-Augmented Generation — a technique that retrieves relevant information from a database before generating an AI response, improving accuracy and grounding |
| **Multi-Hop Reasoning** | The ability to answer questions that require following multiple steps across a knowledge graph (e.g., connecting a customer to a decision to an outcome to a pattern) |
| **Feature Flag** | A configuration switch that enables or disables a specific capability per company, allowing gradual rollout and instant rollback without code changes |
| **ARQ Worker** | A background task processor in Luna that handles asynchronous jobs like message processing, notifications, and (with this integration) knowledge graph ingestion |
| **Multi-Tenant** | An architecture where a single deployment serves multiple independent companies, each with isolated data and configuration |
| **LLM** | Large Language Model — AI models (such as Claude, GPT, Gemini) that understand and generate natural language, used for conversation assistance and knowledge extraction |
| **pgvector** | A PostgreSQL extension for storing and searching vector embeddings, used by Luna for semantic search and potentially by Context Graph for production-scale storage |
