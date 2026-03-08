# SPUR Service — Complete Architecture Document

**Author**: Architect
**Date**: 2026-03-04
**Version**: 1.0
**Status**: Design Phase
**Reference**: [Interpretable User Satisfaction Estimation with LLMs (arXiv:2403.12388)](https://arxiv.org/abs/2403.12388)
**Scope**: Standalone SPUR service with DSPy optimization and MySQL conversation API

---

## Table of Contents

1. [Service Overview](#1-service-overview)
2. [Technology Stack](#2-technology-stack)
3. [High-Level Architecture](#3-high-level-architecture)
4. [DSPy Module Design](#4-dspy-module-design)
5. [DSPy Optimizer Strategy](#5-dspy-optimizer-strategy)
6. [Conversation Data API (MySQL)](#6-conversation-data-api-mysql)
7. [REST API Design](#7-rest-api-design)
8. [Data Models](#8-data-models)
9. [Pipeline Flows](#9-pipeline-flows)
10. [Storage Layer](#10-storage-layer)
11. [Configuration Reference](#11-configuration-reference)
12. [Module Layout](#12-module-layout)
13. [Mathematical Reference](#13-mathematical-reference)

---

## 1. Service Overview

### 1.1 What is SPUR?

SPUR (**S**upervised **P**rompting for **U**ser satisfaction **R**ubrics) is a framework from the paper *"Interpretable User Satisfaction Estimation for Conversational Systems with Large Language Models"* (Lin et al., 2024). It addresses a critical gap: understanding **why** users are satisfied or dissatisfied, not just **whether** they are.

Unlike embedding-based classifiers that output opaque scores, SPUR produces **interpretable rubrics** — named patterns like "Gratitude", "Repetition", "Errors" — each scored individually, giving a full breakdown of what drove the satisfaction verdict.

### 1.2 The Three Phases

| Phase | Name | Input | Output | Purpose |
|-------|------|-------|--------|---------|
| **1** | Supervised Extraction | Labeled conversations | Up to 3 SAT/DSAT patterns per conversation | Mine raw satisfaction/dissatisfaction signals from data |
| **2** | Rubric Summarization | All extracted patterns | Consolidated rubric (10 SAT + 10 DSAT items) | Distill hundreds of patterns into a compact, reusable rubric |
| **3** | Satisfaction Estimation | New conversation + rubric | Per-item Yes/No + impact (1-10) + final score | Score any conversation with full interpretable breakdown |

### 1.3 Why DSPy?

Instead of hand-crafting prompts for each phase (fragile, model-specific), we implement each phase as a **DSPy Module** with typed Signatures. DSPy optimizers then **automatically learn** the best prompts, few-shot examples, and instructions for each module by optimizing against a metric on labeled data.

| Benefit | Explanation |
|---------|-------------|
| **Automatic prompt optimization** | MIPROv2/COPRO find better instructions than manual engineering |
| **Few-shot bootstrapping** | BootstrapFewShot generates high-quality demonstrations automatically |
| **Model portability** | Switch LLM provider (GPT-4, Claude, Gemini) without rewriting prompts |
| **Reproducibility** | Optimized programs saved as JSON, version-controlled |
| **Composability** | Modules nest and chain naturally, optimizers trace the full pipeline |

### 1.4 Goals

- Standalone FastAPI service deployable independently from Luna
- Clean MySQL API for conversation data with adapter pattern (new tables + Luna adapter)
- Domain-agnostic: works for any conversation dataset, not just Luna
- Full interpretability: every prediction comes with a per-item rubric breakdown
- Optimizable: DSPy optimizers improve accuracy with minimal labeled data (as few as 50 examples)

---

## 2. Technology Stack

| Layer | Technology | Version | Purpose |
|-------|-----------|---------|---------|
| **Runtime** | Python | 3.12+ | Async throughout |
| **Web Framework** | FastAPI + Uvicorn | Latest | REST API with auto OpenAPI docs |
| **LLM Framework** | DSPy | 2.6+ | Module system, optimizers, program serialization |
| **Database** | MySQL 8 | 8.0+ | Conversation storage, rubrics, scores |
| **Async DB Driver** | aiomysql | 0.2+ | Async MySQL connection pooling |
| **Cache** | Redis 7 | 7.0+ | Rubric cache, optimization state, rate limiting |
| **Data Validation** | Pydantic | 2.0+ | Request/response models, settings |
| **LLM Providers** | Gemini 2.5 Pro, Claude Sonnet 4.6, GPT-4 | — | Configurable via DSPy LM |
| **Testing** | pytest + pytest-asyncio | — | Unit and integration tests |

---

## 3. High-Level Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                        SPUR Service (FastAPI)                        │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │                      REST API Layer                            │  │
│  │                                                                │  │
│  │  /api/conversations/*    /api/rubrics/*    /api/score          │  │
│  │  /api/optimize           /api/health       /api/score/batch    │  │
│  └──────────────┬───────────────┬──────────────┬─────────────────┘  │
│                 │               │              │                     │
│  ┌──────────────▼───────────────▼──────────────▼─────────────────┐  │
│  │                    Pipeline Layer                              │  │
│  │                                                                │  │
│  │  ┌────────────────┐  ┌──────────────┐  ┌───────────────────┐  │  │
│  │  │ Pattern        │  │ Rubric       │  │ Satisfaction      │  │  │
│  │  │ Extractor      │  │ Summarizer   │  │ Scorer            │  │  │
│  │  │ (DSPy Module)  │  │ (DSPy Module)│  │ (DSPy Module)     │  │  │
│  │  │                │  │              │  │                   │  │  │
│  │  │ MIPROv2        │  │ COPRO        │  │ BootstrapFewShot  │  │  │
│  │  │ optimized      │  │ optimized    │  │ WithRandomSearch  │  │  │
│  │  └───────┬────────┘  └──────┬───────┘  └────────┬──────────┘  │  │
│  │          │                  │                    │             │  │
│  │  ┌───────▼──────────────────▼────────────────────▼──────────┐  │  │
│  │  │              DSPy LM Configuration                       │  │  │
│  │  │  dspy.LM("gemini/gemini-2.5-pro")  (configurable)       │  │  │
│  │  └──────────────────────────────────────────────────────────┘  │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                 │               │              │                     │
│  ┌──────────────▼───────────────▼──────────────▼─────────────────┐  │
│  │                  Data Access Layer                             │  │
│  │                                                                │  │
│  │  ┌─────────────────────────────────────────────────────────┐   │  │
│  │  │           ConversationSource (Abstract)                 │   │  │
│  │  │                     │                                   │   │  │
│  │  │   ┌─────────────────┴──────────────────┐                │   │  │
│  │  │   │                                    │                │   │  │
│  │  │   ▼                                    ▼                │   │  │
│  │  │ SPURConversationRepo          LunaConversationAdapter   │   │  │
│  │  │ (new SPUR tables)             (Luna message_event/msg)  │   │  │
│  │  └─────────────────────────────────────────────────────────┘   │  │
│  │                                                                │  │
│  │  RubricRepository  │  ScoreRepository  │  OptimizationRunRepo  │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                                                                      │
└──────────────────────────┬───────────────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────────────┐
│                       Storage Layer                                   │
│                                                                       │
│  MySQL (spur DB)              Redis (cache)        Disk (artifacts)   │
│  - spur_conversation          - rubric:{id}        - optimized/       │
│  - spur_turn                  - score_cache:*        {module}.json    │
│  - spur_rubric                - opt_state:*                           │
│  - spur_rubric_item                                                   │
│  - spur_score_run                                                     │
│  - spur_score_item                                                    │
│  - spur_optimization_run                                              │
└───────────────────────────────────────────────────────────────────────┘
```

---

## 4. DSPy Module Design

### 4.1 PatternExtractor (Phase 1)

Extracts up to 3 satisfaction and 3 dissatisfaction patterns from a single labeled conversation.

**DSPy Signature:**

```python
class ExtractPatterns(dspy.Signature):
    """Given a conversation between a user and an AI assistant, and the user's
    satisfaction label, identify up to 3 specific patterns in the conversation
    that explain WHY the user was satisfied or dissatisfied.

    Each pattern must be grounded in the actual conversation text.
    Do not extrapolate or hallucinate patterns not present in the conversation.
    """

    conversation: str = dspy.InputField(
        desc="Full conversation transcript between user and AI assistant"
    )
    label: Literal["satisfied", "dissatisfied"] = dspy.InputField(
        desc="User's satisfaction label for this conversation"
    )
    patterns: list[str] = dspy.OutputField(
        desc="Up to 3 concise pattern descriptions explaining the user's "
             "satisfaction/dissatisfaction, each grounded in conversation text"
    )
    evidence: list[str] = dspy.OutputField(
        desc="Direct quotes from the conversation supporting each pattern"
    )
```

**Module:**

```python
class PatternExtractor(dspy.Module):
    """Phase 1: Extract SAT/DSAT patterns from labeled conversations."""

    def __init__(self):
        self.extract = dspy.ChainOfThought(ExtractPatterns)

    def forward(self, conversation: str, label: str) -> dspy.Prediction:
        result = self.extract(conversation=conversation, label=label)
        # Enforce k <= 3 constraint
        result.patterns = result.patterns[:3]
        result.evidence = result.evidence[:3]
        return result
```

**Why ChainOfThought**: The extraction task requires reasoning about conversation dynamics — step-by-step thinking produces higher-quality, better-grounded patterns.

### 4.2 RubricSummarizer (Phase 2)

Consolidates hundreds of raw patterns into a compact rubric of exactly `n` items (default: 10). Uses iterative batching to handle context window limits.

**DSPy Signature:**

```python
class SummarizePatterns(dspy.Signature):
    """Given a batch of user satisfaction/dissatisfaction patterns extracted
    from multiple conversations, and an existing partial rubric, produce an
    updated rubric with exactly {rubric_size} items.

    Each rubric item must be:
    - User-centric (describes user behavior or reaction)
    - Concise (short name + one-sentence description)
    - Mutually exclusive (no overlapping items)
    - General enough to apply across many conversations
    """

    pattern_batch: list[str] = dspy.InputField(
        desc="Batch of raw patterns extracted from labeled conversations"
    )
    current_rubric: str = dspy.InputField(
        desc="Current rubric from previous iterations (empty string if first batch)"
    )
    rubric_size: int = dspy.InputField(
        desc="Exact number of items the rubric must contain"
    )
    updated_rubric: str = dspy.OutputField(
        desc="Updated rubric as a numbered list. Each item: 'Name: Description'. "
             "Must contain exactly rubric_size items, incorporating new patterns "
             "while preserving important existing items"
    )
```

**Module:**

```python
class RubricSummarizer(dspy.Module):
    """Phase 2: Iteratively summarize patterns into a consolidated rubric."""

    def __init__(self, batch_size: int = 100, rubric_size: int = 10):
        self.summarize = dspy.ChainOfThought(SummarizePatterns)
        self.batch_size = batch_size
        self.rubric_size = rubric_size

    def forward(self, all_patterns: list[str]) -> dspy.Prediction:
        rubric = ""
        for i in range(0, len(all_patterns), self.batch_size):
            batch = all_patterns[i : i + self.batch_size]
            result = self.summarize(
                pattern_batch=batch,
                current_rubric=rubric,
                rubric_size=self.rubric_size,
            )
            rubric = result.updated_rubric
        return dspy.Prediction(rubric=rubric)
```

**Why iterative batching**: With hundreds or thousands of patterns, a single LLM call would exceed context limits. Processing in batches of 100 with carry-forward ensures coherent rubric evolution. Each batch refines the rubric by merging new patterns with existing items.

### 4.3 SatisfactionScorer (Phase 3)

Scores a conversation against a learned rubric. For each rubric item, determines if the pattern is present (Yes/No) and assigns an impact score (1-10).

**DSPy Signature:**

```python
class ScoreRubricItem(dspy.Signature):
    """Given a conversation and a single rubric item, determine:
    1. Whether this pattern is present in the conversation (Yes/No)
    2. If present, how strongly it impacts user satisfaction (1-10 scale)

    The impact score reflects how likely this pattern will influence
    the user's overall satisfaction with the conversation.
    """

    conversation: str = dspy.InputField(
        desc="Full conversation transcript to evaluate"
    )
    rubric_item: str = dspy.InputField(
        desc="A rubric item in format 'Name: Description'"
    )
    item_type: Literal["satisfaction", "dissatisfaction"] = dspy.InputField(
        desc="Whether this is a satisfaction or dissatisfaction rubric item"
    )
    match: bool = dspy.OutputField(
        desc="True if this pattern is present in the conversation"
    )
    impact: int = dspy.OutputField(
        desc="Impact score 1-10 if matched, 0 if not matched. "
             "Higher means stronger impact on user satisfaction/dissatisfaction"
    )
    reasoning: str = dspy.OutputField(
        desc="Brief explanation of why this pattern is/isn't present"
    )
```

**Module:**

```python
class SatisfactionScorer(dspy.Module):
    """Phase 3: Score a conversation against a learned rubric."""

    def __init__(self):
        self.score_item = dspy.Predict(ScoreRubricItem)

    def forward(
        self,
        conversation: str,
        sat_items: list[str],
        dsat_items: list[str],
    ) -> dspy.Prediction:
        sat_scores = []
        dsat_scores = []

        # Score satisfaction items
        for item in sat_items:
            result = self.score_item(
                conversation=conversation,
                rubric_item=item,
                item_type="satisfaction",
            )
            score = result.impact if result.match else 0
            sat_scores.append({
                "item": item,
                "match": result.match,
                "impact": score,
                "reasoning": result.reasoning,
            })

        # Score dissatisfaction items
        for item in dsat_items:
            result = self.score_item(
                conversation=conversation,
                rubric_item=item,
                item_type="dissatisfaction",
            )
            score = result.impact if result.match else 0
            dsat_scores.append({
                "item": item,
                "match": result.match,
                "impact": score,
                "reasoning": result.reasoning,
            })

        # Aggregate: R = sum(sat_scores) - sum(dsat_scores)
        total_sat = sum(s["impact"] for s in sat_scores)
        total_dsat = sum(s["impact"] for s in dsat_scores)
        raw_score = total_sat - total_dsat
        # Normalize to [-1, 1]
        max_possible = 10 * len(sat_items)
        min_possible = -10 * len(dsat_items)
        normalized = (2 * (raw_score - min_possible) / (max_possible - min_possible)) - 1
        label = "satisfied" if raw_score > 0 else "dissatisfied"

        return dspy.Prediction(
            label=label,
            raw_score=raw_score,
            normalized_score=round(normalized, 4),
            sat_breakdown=sat_scores,
            dsat_breakdown=dsat_scores,
        )
```

**Why dspy.Predict (not ChainOfThought)**: Each rubric item scoring is a focused binary + numeric task. The `reasoning` field is explicitly included in the signature, so ChainOfThought's automatic reasoning would be redundant. Using Predict keeps token usage lower across 20 items.

### 4.4 Full Pipeline Module

```python
class SPURPipeline(dspy.Module):
    """End-to-end SPUR pipeline: learn rubrics and score conversations."""

    def __init__(self, batch_size: int = 100, rubric_size: int = 10):
        self.extractor = PatternExtractor()
        self.summarizer = RubricSummarizer(batch_size, rubric_size)
        self.scorer = SatisfactionScorer()

    def learn_rubric(
        self, conversations: list[dict]
    ) -> tuple[list[str], list[str]]:
        """Phase 1+2: Extract patterns and build rubric from labeled data."""
        sat_patterns = []
        dsat_patterns = []

        for conv in conversations:
            result = self.extractor(
                conversation=conv["text"], label=conv["label"]
            )
            if conv["label"] == "satisfied":
                sat_patterns.extend(result.patterns)
            else:
                dsat_patterns.extend(result.patterns)

        sat_rubric = self.summarizer(all_patterns=sat_patterns)
        dsat_rubric = self.summarizer(all_patterns=dsat_patterns)

        return sat_rubric.rubric, dsat_rubric.rubric

    def forward(
        self,
        conversation: str,
        sat_items: list[str],
        dsat_items: list[str],
    ) -> dspy.Prediction:
        """Phase 3: Score a conversation against a learned rubric."""
        return self.scorer(
            conversation=conversation,
            sat_items=sat_items,
            dsat_items=dsat_items,
        )
```

---

## 5. DSPy Optimizer Strategy

### 5.1 Optimizer Selection

| Module | Optimizer | Rationale |
|--------|-----------|-----------|
| `PatternExtractor` | **MIPROv2** | Most critical module — extraction quality drives everything. MIPROv2's Bayesian optimization over instructions + few-shot demos finds prompts that produce well-grounded, diverse patterns. |
| `RubricSummarizer` | **COPRO** | Summarization benefits from iterative instruction refinement via coordinate ascent. The prompt must balance deduplication, generalization, and coverage — COPRO hill-climbs to find the optimal instruction. |
| `SatisfactionScorer` | **BootstrapFewShotWithRandomSearch** | With labeled data, this bootstraps demonstrations of correct scoring. Random search over multiple candidate programs finds robust scorers. Fast enough for the 20-item scoring loop. |
| Full pipeline (optional) | **BetterTogether** | Meta-optimizer combining prompt optimization (Phases 1-2) with finetuning (Phase 3) for production distillation. |

### 5.2 Optimizer Configurations

**PatternExtractor — MIPROv2:**

```python
import dspy

# Configure LM
lm = dspy.LM("gemini/gemini-2.5-pro", api_key=GEMINI_API_KEY)
dspy.configure(lm=lm)

# Define metric
def extraction_metric(example, prediction, trace=None):
    """Measures pattern quality: groundedness + diversity."""
    patterns = prediction.patterns
    evidence = prediction.evidence

    # Check grounding: each pattern must have supporting evidence
    grounded = all(len(e.strip()) > 10 for e in evidence[:len(patterns)])

    # Check constraint: at most 3 patterns
    within_limit = len(patterns) <= 3 and len(patterns) >= 1

    # Check diversity: patterns should not be redundant
    unique_ratio = len(set(patterns)) / max(len(patterns), 1)

    if trace is not None:
        # Strict mode during bootstrapping
        return grounded and within_limit and unique_ratio == 1.0
    # Lenient scoring during evaluation
    return (0.5 * grounded + 0.3 * within_limit + 0.2 * unique_ratio)

# Optimize
optimizer = dspy.MIPROv2(
    metric=extraction_metric,
    auto="medium",           # Balanced optimization budget
    num_threads=8,
)

optimized_extractor = optimizer.compile(
    PatternExtractor(),
    trainset=labeled_conversations,  # list[dspy.Example]
)

# Save optimized program
optimized_extractor.save("artifacts/extractor_optimized.json")
```

**RubricSummarizer — COPRO:**

```python
def summarization_metric(example, prediction, trace=None):
    """Measures rubric quality: correct count, mutual exclusivity."""
    rubric = prediction.rubric
    items = [line.strip() for line in rubric.split("\n") if line.strip()]

    # Check: exactly rubric_size items
    correct_count = len(items) == 10

    # Check: items follow "Name: Description" format
    well_formatted = all(":" in item for item in items)

    if trace is not None:
        return correct_count and well_formatted
    return (0.6 * correct_count + 0.4 * well_formatted)

optimizer = dspy.COPRO(
    metric=summarization_metric,
    depth=5,  # 5 iterations of coordinate ascent
)

optimized_summarizer = optimizer.compile(
    RubricSummarizer(),
    trainset=pattern_batches,
)

optimized_summarizer.save("artifacts/summarizer_optimized.json")
```

**SatisfactionScorer — BootstrapFewShotWithRandomSearch:**

```python
def scoring_metric(example, prediction, trace=None):
    """Measures classification accuracy."""
    correct_label = example.label == prediction.label

    if trace is not None:
        return correct_label
    # Weighted score: label accuracy + score direction
    score_direction = (
        (prediction.raw_score > 0) == (example.label == "satisfied")
    )
    return 0.7 * correct_label + 0.3 * score_direction

optimizer = dspy.BootstrapFewShotWithRandomSearch(
    metric=scoring_metric,
    max_bootstrapped_demos=4,
    max_labeled_demos=4,
    num_candidate_programs=10,
    num_threads=8,
)

optimized_scorer = optimizer.compile(
    SatisfactionScorer(),
    trainset=labeled_with_rubric,
)

optimized_scorer.save("artifacts/scorer_optimized.json")
```

### 5.3 Optimization Data Requirements

| Module | Min Training Examples | Recommended | Format |
|--------|----------------------|-------------|--------|
| PatternExtractor | 20 | 50-200 | `{conversation, label, patterns (optional)}` |
| RubricSummarizer | 5 batches | 10+ batches | `{pattern_batch, rubric_size, expected_rubric (optional)}` |
| SatisfactionScorer | 30 | 100-500 | `{conversation, sat_items, dsat_items, label}` |

### 5.4 Saving and Loading Optimized Programs

```python
# Save after optimization
optimized_extractor.save("artifacts/extractor_v1.json")
optimized_summarizer.save("artifacts/summarizer_v1.json")
optimized_scorer.save("artifacts/scorer_v1.json")

# Load for inference
extractor = PatternExtractor()
extractor.load("artifacts/extractor_v1.json")

summarizer = RubricSummarizer()
summarizer.load("artifacts/summarizer_v1.json")

scorer = SatisfactionScorer()
scorer.load("artifacts/scorer_v1.json")
```

---

## 6. Conversation Data API (MySQL)

### 6.1 Design Principles

- **Adapter pattern**: Abstract `ConversationSource` interface with two implementations
- **Async-first**: All database operations use `aiomysql` with connection pooling
- **Clean separation**: Data access layer independent from DSPy pipeline logic
- **Paginated**: All list endpoints support cursor-based pagination

### 6.2 Abstract Interface

```python
from abc import ABC, abstractmethod
from typing import Optional
from datetime import datetime


class ConversationSource(ABC):
    """Abstract interface for fetching conversation data."""

    @abstractmethod
    async def get_by_id(self, conversation_id: str) -> Optional[Conversation]:
        """Fetch a single conversation with all its turns."""
        ...

    @abstractmethod
    async def get_by_company(
        self,
        company: str,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ConversationSummary]:
        """List conversations for a company, paginated."""
        ...

    @abstractmethod
    async def get_by_date_range(
        self,
        start: datetime,
        end: datetime,
        company: Optional[str] = None,
        label: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ConversationSummary]:
        """Fetch conversations within a date range, with optional filters."""
        ...

    @abstractmethod
    async def get_labeled(
        self,
        label: Optional[str] = None,
        company: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ConversationSummary]:
        """Fetch conversations that have satisfaction labels."""
        ...

    @abstractmethod
    async def get_full_text(self, conversation_id: str) -> Optional[str]:
        """Get conversation as a single formatted text string for LLM input."""
        ...

    @abstractmethod
    async def count(
        self,
        company: Optional[str] = None,
        label: Optional[str] = None,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
    ) -> int:
        """Count conversations matching filters."""
        ...

    @abstractmethod
    async def search(
        self,
        query: str,
        company: Optional[str] = None,
        limit: int = 20,
    ) -> list[ConversationSummary]:
        """Full-text search across conversation content."""
        ...
```

### 6.3 SPUR Conversation Repository (New Tables)

```python
class SPURConversationRepository(ConversationSource):
    """Repository for SPUR-owned conversation tables."""

    def __init__(self, pool: aiomysql.Pool):
        self._pool = pool

    async def get_by_id(self, conversation_id: str) -> Optional[Conversation]:
        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                # Fetch conversation header
                await cur.execute(
                    """
                    SELECT id, company, source, participant_user_id,
                           participant_name, label, metadata,
                           created_at, updated_at
                    FROM spur_conversation
                    WHERE id = %s
                    """,
                    (conversation_id,),
                )
                row = await cur.fetchone()
                if not row:
                    return None

                # Fetch all turns ordered by sequence
                await cur.execute(
                    """
                    SELECT id, role, content, turn_index,
                           timestamp, metadata
                    FROM spur_turn
                    WHERE conversation_id = %s
                    ORDER BY turn_index ASC
                    """,
                    (conversation_id,),
                )
                turns = await cur.fetchall()

                return Conversation(
                    **row,
                    turns=[Turn(**t) for t in turns],
                )

    async def get_by_company(
        self, company: str, limit: int = 50, offset: int = 0
    ) -> list[ConversationSummary]:
        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    """
                    SELECT c.id, c.company, c.source, c.label,
                           c.created_at, COUNT(t.id) AS turn_count
                    FROM spur_conversation c
                    LEFT JOIN spur_turn t ON t.conversation_id = c.id
                    WHERE c.company = %s
                    GROUP BY c.id
                    ORDER BY c.created_at DESC
                    LIMIT %s OFFSET %s
                    """,
                    (company, limit, offset),
                )
                rows = await cur.fetchall()
                return [ConversationSummary(**r) for r in rows]

    async def get_by_date_range(
        self,
        start: datetime,
        end: datetime,
        company: Optional[str] = None,
        label: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ConversationSummary]:
        conditions = ["c.created_at BETWEEN %s AND %s"]
        params: list = [start, end]

        if company:
            conditions.append("c.company = %s")
            params.append(company)
        if label:
            conditions.append("c.label = %s")
            params.append(label)

        where = " AND ".join(conditions)
        params.extend([limit, offset])

        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    f"""
                    SELECT c.id, c.company, c.source, c.label,
                           c.created_at, COUNT(t.id) AS turn_count
                    FROM spur_conversation c
                    LEFT JOIN spur_turn t ON t.conversation_id = c.id
                    WHERE {where}
                    GROUP BY c.id
                    ORDER BY c.created_at DESC
                    LIMIT %s OFFSET %s
                    """,
                    params,
                )
                rows = await cur.fetchall()
                return [ConversationSummary(**r) for r in rows]

    async def get_labeled(
        self,
        label: Optional[str] = None,
        company: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ConversationSummary]:
        conditions = ["c.label IS NOT NULL"]
        params: list = []

        if label:
            conditions.append("c.label = %s")
            params.append(label)
        if company:
            conditions.append("c.company = %s")
            params.append(company)

        where = " AND ".join(conditions)
        params.extend([limit, offset])

        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    f"""
                    SELECT c.id, c.company, c.source, c.label,
                           c.created_at, COUNT(t.id) AS turn_count
                    FROM spur_conversation c
                    LEFT JOIN spur_turn t ON t.conversation_id = c.id
                    WHERE {where}
                    GROUP BY c.id
                    ORDER BY c.created_at DESC
                    LIMIT %s OFFSET %s
                    """,
                    params,
                )
                rows = await cur.fetchall()
                return [ConversationSummary(**r) for r in rows]

    async def get_full_text(self, conversation_id: str) -> Optional[str]:
        conv = await self.get_by_id(conversation_id)
        if not conv:
            return None
        lines = []
        for turn in conv.turns:
            role = turn.role.capitalize()
            lines.append(f"{role}: {turn.content}")
        return "\n".join(lines)

    async def count(
        self,
        company: Optional[str] = None,
        label: Optional[str] = None,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
    ) -> int:
        conditions = ["1=1"]
        params: list = []

        if company:
            conditions.append("company = %s")
            params.append(company)
        if label:
            conditions.append("label = %s")
            params.append(label)
        if start:
            conditions.append("created_at >= %s")
            params.append(start)
        if end:
            conditions.append("created_at <= %s")
            params.append(end)

        where = " AND ".join(conditions)
        async with self._pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    f"SELECT COUNT(*) FROM spur_conversation WHERE {where}",
                    params,
                )
                result = await cur.fetchone()
                return result[0]

    async def search(
        self, query: str, company: Optional[str] = None, limit: int = 20
    ) -> list[ConversationSummary]:
        conditions = ["MATCH(t.content) AGAINST(%s IN NATURAL LANGUAGE MODE)"]
        params: list = [query]

        if company:
            conditions.append("c.company = %s")
            params.append(company)

        where = " AND ".join(conditions)
        params.append(limit)

        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    f"""
                    SELECT DISTINCT c.id, c.company, c.source, c.label,
                           c.created_at, COUNT(t2.id) AS turn_count
                    FROM spur_conversation c
                    JOIN spur_turn t ON t.conversation_id = c.id
                    LEFT JOIN spur_turn t2 ON t2.conversation_id = c.id
                    WHERE {where}
                    GROUP BY c.id
                    ORDER BY c.created_at DESC
                    LIMIT %s
                    """,
                    params,
                )
                rows = await cur.fetchall()
                return [ConversationSummary(**r) for r in rows]
```

### 6.4 Luna Conversation Adapter

```python
class LunaConversationAdapter(ConversationSource):
    """Adapter that reads conversations from Luna's existing tables.

    Maps Luna's message_event/message/opportunity tables to the
    ConversationSource interface. A "conversation" in Luna is a sequence
    of messages linked to an opportunity.
    """

    def __init__(self, pool: aiomysql.Pool):
        self._pool = pool

    async def get_by_id(self, conversation_id: str) -> Optional[Conversation]:
        """conversation_id maps to Luna's opportunity_id."""
        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                # Get opportunity as conversation header
                await cur.execute(
                    """
                    SELECT o.id, o.company, o.source,
                           o.customer_name AS participant_name,
                           o.created_at
                    FROM opportunity o
                    WHERE o.id = %s
                    """,
                    (conversation_id,),
                )
                opp = await cur.fetchone()
                if not opp:
                    return None

                # Get messages as turns
                await cur.execute(
                    """
                    SELECT m.id, m.direction AS role,
                           m.body AS content,
                           m.created_at AS timestamp
                    FROM message m
                    JOIN message_event me ON me.message_id = m.id
                    WHERE me.opportunity_id = %s
                    ORDER BY m.created_at ASC
                    """,
                    (conversation_id,),
                )
                messages = await cur.fetchall()

                turns = []
                for i, msg in enumerate(messages):
                    role = "user" if msg["role"] == "inbound" else "assistant"
                    turns.append(Turn(
                        id=str(msg["id"]),
                        role=role,
                        content=msg["content"] or "",
                        turn_index=i,
                        timestamp=msg["timestamp"],
                    ))

                return Conversation(
                    id=str(opp["id"]),
                    company=opp["company"],
                    source=opp.get("source", "luna"),
                    participant_name=opp.get("participant_name"),
                    turns=turns,
                    created_at=opp["created_at"],
                    label=None,  # Luna doesn't store satisfaction labels
                )

    async def get_by_company(
        self, company: str, limit: int = 50, offset: int = 0
    ) -> list[ConversationSummary]:
        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    """
                    SELECT o.id, o.company, o.source, NULL AS label,
                           o.created_at,
                           COUNT(me.id) AS turn_count
                    FROM opportunity o
                    LEFT JOIN message_event me ON me.opportunity_id = o.id
                    WHERE o.company = %s
                    GROUP BY o.id
                    ORDER BY o.created_at DESC
                    LIMIT %s OFFSET %s
                    """,
                    (company, limit, offset),
                )
                rows = await cur.fetchall()
                return [ConversationSummary(**r) for r in rows]

    # ... remaining methods follow the same adaptation pattern:
    # opportunity -> conversation, message -> turn, inbound/outbound -> user/assistant

    async def get_full_text(self, conversation_id: str) -> Optional[str]:
        conv = await self.get_by_id(conversation_id)
        if not conv:
            return None
        lines = []
        for turn in conv.turns:
            role = turn.role.capitalize()
            lines.append(f"{role}: {turn.content}")
        return "\n".join(lines)

    async def get_by_date_range(self, start, end, company=None, label=None,
                                 limit=50, offset=0):
        # Same pattern as get_by_company with date filters on opportunity.created_at
        ...

    async def get_labeled(self, label=None, company=None, limit=50, offset=0):
        # Luna has no native labels; return empty or join with spur_conversation_label
        ...

    async def count(self, company=None, label=None, start=None, end=None):
        # COUNT on opportunity table with filters
        ...

    async def search(self, query, company=None, limit=20):
        # FULLTEXT search on message.body joined with opportunity
        ...
```

### 6.5 Connection Pool Setup

```python
import aiomysql


async def create_pool(config: DatabaseConfig) -> aiomysql.Pool:
    """Create an async MySQL connection pool."""
    return await aiomysql.create_pool(
        host=config.host,
        port=config.port,
        user=config.user,
        password=config.password,
        db=config.database,
        minsize=config.pool_min,
        maxsize=config.pool_max,
        charset="utf8mb4",
        autocommit=True,
        pool_recycle=3600,
    )


class DatabaseConfig(BaseModel):
    host: str = "localhost"
    port: int = 3306
    user: str = "spur"
    password: str
    database: str = "spur"
    pool_min: int = 2
    pool_max: int = 20
```

### 6.6 Data Source Factory

```python
class ConversationSourceFactory:
    """Factory that returns the correct data source based on configuration."""

    @staticmethod
    async def create(
        source_type: str,
        pool: aiomysql.Pool,
    ) -> ConversationSource:
        if source_type == "spur":
            return SPURConversationRepository(pool)
        elif source_type == "luna":
            return LunaConversationAdapter(pool)
        else:
            raise ValueError(f"Unknown source type: {source_type}")
```

---

## 7. REST API Design

### 7.1 Conversation Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/conversations` | List conversations (paginated, filterable) |
| GET | `/api/conversations/{id}` | Get full conversation with turns |
| GET | `/api/conversations/{id}/text` | Get conversation as formatted text |
| GET | `/api/conversations/count` | Count conversations matching filters |
| GET | `/api/conversations/search` | Full-text search across conversations |
| POST | `/api/conversations` | Import a conversation (with optional label) |
| POST | `/api/conversations/batch` | Batch import conversations |
| PATCH | `/api/conversations/{id}/label` | Set/update satisfaction label |

**GET /api/conversations** — List with filters:

```
Query params:
  company: str (optional)
  label: "satisfied" | "dissatisfied" (optional)
  start: ISO-8601 datetime (optional)
  end: ISO-8601 datetime (optional)
  source: "spur" | "luna" (default: "spur")
  limit: int (default: 50, max: 200)
  offset: int (default: 0)

Response 200:
{
  "conversations": [
    {
      "id": "conv_abc123",
      "company": "acme",
      "source": "slack",
      "label": "satisfied",
      "turn_count": 12,
      "created_at": "2026-03-04T10:30:00Z"
    }
  ],
  "total": 1234,
  "limit": 50,
  "offset": 0
}
```

**GET /api/conversations/{id}** — Full conversation:

```
Query params:
  source: "spur" | "luna" (default: "spur")

Response 200:
{
  "id": "conv_abc123",
  "company": "acme",
  "source": "slack",
  "participant_name": "John Doe",
  "label": "satisfied",
  "created_at": "2026-03-04T10:30:00Z",
  "turns": [
    {
      "id": "turn_001",
      "role": "user",
      "content": "Hi, I need help with...",
      "turn_index": 0,
      "timestamp": "2026-03-04T10:30:00Z"
    },
    {
      "id": "turn_002",
      "role": "assistant",
      "content": "Of course! Let me...",
      "turn_index": 1,
      "timestamp": "2026-03-04T10:30:15Z"
    }
  ]
}
```

**POST /api/conversations** — Import:

```
Request:
{
  "company": "acme",
  "source": "slack",
  "participant_name": "John Doe",
  "label": "satisfied",  // optional
  "turns": [
    {"role": "user", "content": "Hi there"},
    {"role": "assistant", "content": "Hello! How can I help?"}
  ]
}

Response 201:
{
  "id": "conv_new456",
  "turn_count": 2,
  "created_at": "2026-03-04T12:00:00Z"
}
```

### 7.2 Rubric Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/rubrics/learn` | Learn a new rubric from labeled conversations |
| GET | `/api/rubrics` | List all rubrics |
| GET | `/api/rubrics/{id}` | Get rubric with all items |
| DELETE | `/api/rubrics/{id}` | Delete a rubric |

**POST /api/rubrics/learn** — Learn rubric:

```
Request:
{
  "name": "customer_support_v1",
  "domain": "customer_support",
  "company": "acme",              // optional: filter training data
  "rubric_size": 10,              // items per rubric (default: 10)
  "batch_size": 100,              // patterns per summarization batch
  "max_conversations": 500,       // cap on training conversations
  "source": "spur"                // data source: "spur" | "luna"
}

Response 202 (async — returns immediately):
{
  "rubric_id": "rub_xyz789",
  "status": "learning",
  "conversation_count": 342,
  "estimated_duration_seconds": 120
}
```

**GET /api/rubrics/{id}** — Get rubric:

```
Response 200:
{
  "id": "rub_xyz789",
  "name": "customer_support_v1",
  "domain": "customer_support",
  "status": "ready",
  "created_at": "2026-03-04T12:00:00Z",
  "conversation_count": 342,
  "sat_items": [
    {"index": 1, "name": "Gratitude", "description": "The user thanks or compliments the AI agent"},
    {"index": 2, "name": "Positive Feedback", "description": "The user explicitly states satisfaction"},
    // ... 10 items total
  ],
  "dsat_items": [
    {"index": 1, "name": "Repetition", "description": "The user repeats their query or request multiple times"},
    {"index": 2, "name": "Errors", "description": "The agent provides incorrect or contradictory information"},
    // ... 10 items total
  ],
  "optimizer_artifact": "artifacts/rubric_rub_xyz789.json"
}
```

### 7.3 Scoring Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/score` | Score a single conversation |
| POST | `/api/score/batch` | Score multiple conversations |
| GET | `/api/score/runs` | List scoring runs |
| GET | `/api/score/runs/{run_id}` | Get scoring run results |

**POST /api/score** — Score a conversation:

```
Request:
{
  "conversation_id": "conv_abc123",  // OR provide inline text
  "conversation_text": null,         // Alternative: raw text
  "rubric_id": "rub_xyz789",
  "source": "spur"                   // data source for conversation_id lookup
}

Response 200:
{
  "conversation_id": "conv_abc123",
  "rubric_id": "rub_xyz789",
  "label": "satisfied",
  "raw_score": 18,
  "normalized_score": 0.68,
  "sat_breakdown": [
    {
      "item": "Gratitude: The user thanks or compliments the AI agent",
      "match": true,
      "impact": 8,
      "reasoning": "User said 'Thank you so much, this is exactly what I needed!'"
    },
    {
      "item": "Positive Feedback: The user explicitly states satisfaction",
      "match": true,
      "impact": 7,
      "reasoning": "User expressed 'This is really helpful'"
    },
    // ... all 10 sat items
  ],
  "dsat_breakdown": [
    {
      "item": "Repetition: The user repeats their query multiple times",
      "match": false,
      "impact": 0,
      "reasoning": "No repeated queries observed"
    },
    // ... all 10 dsat items
  ],
  "scored_at": "2026-03-04T12:05:00Z"
}
```

**POST /api/score/batch** — Batch scoring:

```
Request:
{
  "conversation_ids": ["conv_001", "conv_002", "conv_003"],
  "rubric_id": "rub_xyz789",
  "source": "spur"
}

Response 202 (async):
{
  "run_id": "run_batch_456",
  "status": "processing",
  "total": 3,
  "completed": 0
}
```

### 7.4 Optimization Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/optimize` | Run DSPy optimizer on a module |
| GET | `/api/optimize/runs` | List optimization runs |
| GET | `/api/optimize/runs/{run_id}` | Get optimization run status/results |

**POST /api/optimize** — Run optimizer:

```
Request:
{
  "module": "extractor" | "summarizer" | "scorer",
  "optimizer": "miprov2" | "copro" | "bootstrap_random_search",
  "config": {
    "auto": "medium",           // MIPROv2 auto mode
    "num_threads": 8,
    "max_bootstrapped_demos": 4,
    "max_labeled_demos": 4,
    "num_candidate_programs": 10,
    "depth": 5                  // COPRO depth
  },
  "trainset_filter": {
    "company": "acme",
    "label": "satisfied",
    "limit": 200
  }
}

Response 202:
{
  "run_id": "opt_run_789",
  "module": "extractor",
  "optimizer": "miprov2",
  "status": "running",
  "started_at": "2026-03-04T12:10:00Z"
}
```

### 7.5 Health & Info

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/health` | Service health check |
| GET | `/api/info` | Service version, LLM config, DB status |

---

## 8. Data Models

### 8.1 Core Domain Models (Pydantic)

```python
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime


# --- Conversation Models ---

class Turn(BaseModel):
    id: str
    role: Literal["user", "assistant", "system"]
    content: str
    turn_index: int
    timestamp: Optional[datetime] = None
    metadata: Optional[dict] = None


class Conversation(BaseModel):
    id: str
    company: str
    source: str                                  # "slack", "web", "whatsapp", etc.
    participant_user_id: Optional[str] = None
    participant_name: Optional[str] = None
    label: Optional[Literal["satisfied", "dissatisfied"]] = None
    turns: list[Turn] = []
    metadata: Optional[dict] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


class ConversationSummary(BaseModel):
    id: str
    company: str
    source: str
    label: Optional[str] = None
    turn_count: int = 0
    created_at: datetime


# --- Rubric Models ---

class RubricItem(BaseModel):
    index: int
    name: str
    description: str


class Rubric(BaseModel):
    id: str
    name: str
    domain: str
    status: Literal["learning", "ready", "failed"]
    sat_items: list[RubricItem] = []
    dsat_items: list[RubricItem] = []
    conversation_count: int = 0
    optimizer_artifact: Optional[str] = None
    created_at: datetime


# --- Score Models ---

class ItemScore(BaseModel):
    item: str                    # "Name: Description"
    match: bool
    impact: int = Field(ge=0, le=10)
    reasoning: str


class ConversationScore(BaseModel):
    conversation_id: str
    rubric_id: str
    label: Literal["satisfied", "dissatisfied"]
    raw_score: int               # R = sum(sat) - sum(dsat)
    normalized_score: float      # [-1, 1]
    sat_breakdown: list[ItemScore]
    dsat_breakdown: list[ItemScore]
    scored_at: datetime


# --- Optimization Models ---

class OptimizationRun(BaseModel):
    id: str
    module: Literal["extractor", "summarizer", "scorer"]
    optimizer: str
    status: Literal["pending", "running", "completed", "failed"]
    config: dict
    metric_before: Optional[float] = None
    metric_after: Optional[float] = None
    artifact_path: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
```

### 8.2 API Request/Response Models

```python
# --- Conversation API ---

class ImportConversationRequest(BaseModel):
    company: str
    source: str = "manual"
    participant_name: Optional[str] = None
    label: Optional[Literal["satisfied", "dissatisfied"]] = None
    turns: list[TurnInput]
    metadata: Optional[dict] = None


class TurnInput(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str
    timestamp: Optional[datetime] = None


class BatchImportRequest(BaseModel):
    conversations: list[ImportConversationRequest]


class SetLabelRequest(BaseModel):
    label: Literal["satisfied", "dissatisfied"]


class PaginatedResponse(BaseModel):
    conversations: list[ConversationSummary]
    total: int
    limit: int
    offset: int


# --- Rubric API ---

class LearnRubricRequest(BaseModel):
    name: str
    domain: str
    company: Optional[str] = None
    rubric_size: int = 10
    batch_size: int = 100
    max_conversations: int = 500
    source: Literal["spur", "luna"] = "spur"


class LearnRubricResponse(BaseModel):
    rubric_id: str
    status: str
    conversation_count: int
    estimated_duration_seconds: int


# --- Score API ---

class ScoreRequest(BaseModel):
    conversation_id: Optional[str] = None
    conversation_text: Optional[str] = None
    rubric_id: str
    source: Literal["spur", "luna"] = "spur"


class BatchScoreRequest(BaseModel):
    conversation_ids: list[str]
    rubric_id: str
    source: Literal["spur", "luna"] = "spur"


class BatchScoreResponse(BaseModel):
    run_id: str
    status: str
    total: int
    completed: int


# --- Optimize API ---

class OptimizeRequest(BaseModel):
    module: Literal["extractor", "summarizer", "scorer"]
    optimizer: Literal["miprov2", "copro", "bootstrap_random_search"]
    config: dict = {}
    trainset_filter: Optional[dict] = None
```

---

## 9. Pipeline Flows

### 9.1 Rubric Learning Flow

```
POST /api/rubrics/learn
  │
  ├── 1. Validate request, create rubric record (status: "learning")
  │
  ├── 2. Fetch labeled conversations
  │      └── ConversationSource.get_labeled(company, limit=max_conversations)
  │
  ├── 3. Phase 1: Pattern Extraction
  │      ├── For each conversation:
  │      │   └── PatternExtractor.forward(text, label)
  │      │       → up to 3 patterns + evidence
  │      ├── Collect all SAT patterns → sat_patterns[]
  │      └── Collect all DSAT patterns → dsat_patterns[]
  │
  ├── 4. Phase 2: Rubric Summarization
  │      ├── RubricSummarizer.forward(sat_patterns)
  │      │   └── Iterates in batches of 100, carry-forward rubric
  │      │   → sat_rubric (10 items)
  │      ├── RubricSummarizer.forward(dsat_patterns)
  │      │   → dsat_rubric (10 items)
  │      └── Parse rubric text → list[RubricItem]
  │
  ├── 5. Persist
  │      ├── Store rubric + items in spur_rubric / spur_rubric_item tables
  │      ├── Cache rubric in Redis (rubric:{id}, 1h TTL)
  │      └── Update rubric status → "ready"
  │
  └── 6. Return rubric_id + status
```

### 9.2 Conversation Scoring Flow

```
POST /api/score
  │
  ├── 1. Resolve conversation
  │      ├── If conversation_id: ConversationSource.get_full_text(id)
  │      └── If conversation_text: use directly
  │
  ├── 2. Load rubric
  │      ├── Check Redis cache (rubric:{rubric_id})
  │      └── Fallback: load from spur_rubric + spur_rubric_item tables
  │
  ├── 3. Phase 3: Satisfaction Scoring
  │      └── SatisfactionScorer.forward(text, sat_items, dsat_items)
  │          ├── For each of 10 SAT items:
  │          │   └── ScoreRubricItem(conversation, item, "satisfaction")
  │          │       → {match: bool, impact: 0-10, reasoning: str}
  │          ├── For each of 10 DSAT items:
  │          │   └── ScoreRubricItem(conversation, item, "dissatisfaction")
  │          │       → {match: bool, impact: 0-10, reasoning: str}
  │          ├── Aggregate: R = sum(sat_impacts) - sum(dsat_impacts)
  │          ├── Normalize to [-1, 1]
  │          └── Label: "satisfied" if R > 0, else "dissatisfied"
  │
  ├── 4. Persist score to spur_score_run + spur_score_item tables
  │
  └── 5. Return ConversationScore with full breakdown
```

### 9.3 Optimization Flow

```
POST /api/optimize
  │
  ├── 1. Create optimization_run record (status: "running")
  │
  ├── 2. Prepare trainset
  │      ├── Fetch labeled conversations (trainset_filter)
  │      └── Convert to list[dspy.Example]
  │
  ├── 3. Evaluate baseline metric
  │      └── Run module on devset, compute metric → metric_before
  │
  ├── 4. Run DSPy optimizer
  │      ├── extractor → MIPROv2(metric, auto, num_threads)
  │      ├── summarizer → COPRO(metric, depth)
  │      └── scorer → BootstrapFewShotWithRandomSearch(metric, config)
  │      └── optimized_module = optimizer.compile(module, trainset)
  │
  ├── 5. Evaluate optimized metric
  │      └── Run optimized module on devset → metric_after
  │
  ├── 6. Save artifacts
  │      ├── optimized_module.save(f"artifacts/{module}_{run_id}.json")
  │      └── Update optimization_run (status, metrics, artifact_path)
  │
  └── 7. Return run_id + status
```

---

## 10. Storage Layer

### 10.1 MySQL Schema

```sql
-- ============================================================
-- SPUR Service Database Schema
-- ============================================================

CREATE DATABASE IF NOT EXISTS spur
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE spur;

-- -----------------------------------------------------------
-- Conversations
-- -----------------------------------------------------------

CREATE TABLE spur_conversation (
    id              VARCHAR(36) PRIMARY KEY,          -- UUID
    company         VARCHAR(100) NOT NULL,
    source          VARCHAR(50)  NOT NULL DEFAULT 'manual',  -- slack, web, whatsapp, manual
    participant_user_id VARCHAR(100),
    participant_name    VARCHAR(200),
    label           ENUM('satisfied', 'dissatisfied') DEFAULT NULL,
    metadata        JSON DEFAULT NULL,
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_company (company),
    INDEX idx_label (label),
    INDEX idx_company_label (company, label),
    INDEX idx_created_at (created_at),
    INDEX idx_source (source)
) ENGINE=InnoDB;


CREATE TABLE spur_turn (
    id              VARCHAR(36) PRIMARY KEY,
    conversation_id VARCHAR(36) NOT NULL,
    role            ENUM('user', 'assistant', 'system') NOT NULL,
    content         TEXT NOT NULL,
    turn_index      INT NOT NULL,
    timestamp       DATETIME DEFAULT NULL,
    metadata        JSON DEFAULT NULL,

    INDEX idx_conversation (conversation_id),
    INDEX idx_conversation_order (conversation_id, turn_index),
    FULLTEXT INDEX ft_content (content),

    CONSTRAINT fk_turn_conversation
        FOREIGN KEY (conversation_id) REFERENCES spur_conversation(id)
        ON DELETE CASCADE
) ENGINE=InnoDB;


-- -----------------------------------------------------------
-- Rubrics
-- -----------------------------------------------------------

CREATE TABLE spur_rubric (
    id                  VARCHAR(36) PRIMARY KEY,
    name                VARCHAR(200) NOT NULL,
    domain              VARCHAR(100) NOT NULL,
    status              ENUM('learning', 'ready', 'failed') NOT NULL DEFAULT 'learning',
    conversation_count  INT NOT NULL DEFAULT 0,
    optimizer_artifact  VARCHAR(500) DEFAULT NULL,   -- path to saved DSPy program
    error_message       TEXT DEFAULT NULL,
    created_at          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_domain (domain),
    INDEX idx_status (status)
) ENGINE=InnoDB;


CREATE TABLE spur_rubric_item (
    id          VARCHAR(36) PRIMARY KEY,
    rubric_id   VARCHAR(36) NOT NULL,
    item_type   ENUM('satisfaction', 'dissatisfaction') NOT NULL,
    item_index  INT NOT NULL,                         -- 1-10
    name        VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,

    INDEX idx_rubric (rubric_id),
    UNIQUE INDEX idx_rubric_type_index (rubric_id, item_type, item_index),

    CONSTRAINT fk_item_rubric
        FOREIGN KEY (rubric_id) REFERENCES spur_rubric(id)
        ON DELETE CASCADE
) ENGINE=InnoDB;


-- -----------------------------------------------------------
-- Scores
-- -----------------------------------------------------------

CREATE TABLE spur_score_run (
    id              VARCHAR(36) PRIMARY KEY,
    conversation_id VARCHAR(36) NOT NULL,
    rubric_id       VARCHAR(36) NOT NULL,
    label           ENUM('satisfied', 'dissatisfied') NOT NULL,
    raw_score       INT NOT NULL,
    normalized_score DECIMAL(6,4) NOT NULL,            -- [-1.0000, 1.0000]
    scored_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_conversation (conversation_id),
    INDEX idx_rubric (rubric_id),
    INDEX idx_label (label),
    INDEX idx_scored_at (scored_at),

    CONSTRAINT fk_score_rubric
        FOREIGN KEY (rubric_id) REFERENCES spur_rubric(id)
        ON DELETE CASCADE
) ENGINE=InnoDB;


CREATE TABLE spur_score_item (
    id          VARCHAR(36) PRIMARY KEY,
    run_id      VARCHAR(36) NOT NULL,
    item_type   ENUM('satisfaction', 'dissatisfaction') NOT NULL,
    item_name   VARCHAR(100) NOT NULL,
    matched     BOOLEAN NOT NULL DEFAULT FALSE,
    impact      TINYINT UNSIGNED NOT NULL DEFAULT 0,   -- 0-10
    reasoning   TEXT,

    INDEX idx_run (run_id),

    CONSTRAINT fk_scoreitem_run
        FOREIGN KEY (run_id) REFERENCES spur_score_run(id)
        ON DELETE CASCADE
) ENGINE=InnoDB;


-- -----------------------------------------------------------
-- Optimization Runs
-- -----------------------------------------------------------

CREATE TABLE spur_optimization_run (
    id              VARCHAR(36) PRIMARY KEY,
    module          ENUM('extractor', 'summarizer', 'scorer') NOT NULL,
    optimizer       VARCHAR(50) NOT NULL,
    status          ENUM('pending', 'running', 'completed', 'failed') NOT NULL DEFAULT 'pending',
    config          JSON NOT NULL,
    metric_before   DECIMAL(6,4) DEFAULT NULL,
    metric_after    DECIMAL(6,4) DEFAULT NULL,
    artifact_path   VARCHAR(500) DEFAULT NULL,
    error_message   TEXT DEFAULT NULL,
    started_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at    DATETIME DEFAULT NULL,

    INDEX idx_module (module),
    INDEX idx_status (status)
) ENGINE=InnoDB;
```

### 10.2 Redis Cache Keys

| Key Pattern | Purpose | TTL |
|-------------|---------|-----|
| `spur:rubric:{rubric_id}` | Cached rubric with items (JSON) | 1 hour |
| `spur:score:{conversation_id}:{rubric_id}` | Cached score result | 24 hours |
| `spur:opt_state:{run_id}` | Optimization progress state | Until completion |
| `spur:rate_limit:{client_ip}` | API rate limiting | 1 minute |

### 10.3 Disk Artifacts

```
artifacts/
├── extractor/
│   ├── extractor_v1.json          # DSPy optimized program state
│   ├── extractor_v2.json
│   └── extractor_latest.json      # Symlink to current best
├── summarizer/
│   ├── summarizer_v1.json
│   └── summarizer_latest.json
└── scorer/
    ├── scorer_v1.json
    └── scorer_latest.json
```

---

## 11. Configuration Reference

### 11.1 Environment Variables

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| `SPUR_DB_HOST` | Yes | `localhost` | MySQL host |
| `SPUR_DB_PORT` | No | `3306` | MySQL port |
| `SPUR_DB_USER` | Yes | `spur` | MySQL username |
| `SPUR_DB_PASSWORD` | Yes | — | MySQL password |
| `SPUR_DB_NAME` | No | `spur` | MySQL database name |
| `SPUR_DB_POOL_MIN` | No | `2` | Minimum pool connections |
| `SPUR_DB_POOL_MAX` | No | `20` | Maximum pool connections |
| `SPUR_REDIS_URL` | No | `redis://localhost:6379/0` | Redis connection URL |
| `SPUR_LLM_PROVIDER` | No | `gemini` | DSPy LM provider: gemini, anthropic, openai |
| `SPUR_LLM_MODEL` | No | `gemini-2.5-pro` | Model identifier |
| `GEMINI_API_KEY` | Conditional | — | Required if provider=gemini |
| `ANTHROPIC_API_KEY` | Conditional | — | Required if provider=anthropic |
| `OPENAI_API_KEY` | Conditional | — | Required if provider=openai |
| `SPUR_ARTIFACT_DIR` | No | `./artifacts` | Directory for DSPy program artifacts |
| `SPUR_RUBRIC_SIZE` | No | `10` | Default rubric items per side |
| `SPUR_BATCH_SIZE` | No | `100` | Default pattern batch size |
| `SPUR_HOST` | No | `0.0.0.0` | FastAPI bind host |
| `SPUR_PORT` | No | `8100` | FastAPI bind port |
| `SPUR_LOG_LEVEL` | No | `INFO` | Logging level |
| `SPUR_CONVERSATION_SOURCE` | No | `spur` | Default data source: spur or luna |

### 11.2 Luna Adapter Variables (only needed if source=luna)

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| `LUNA_DB_HOST` | Yes | — | Luna MySQL host |
| `LUNA_DB_PORT` | No | `3306` | Luna MySQL port |
| `LUNA_DB_USER` | Yes | — | Luna MySQL username |
| `LUNA_DB_PASSWORD` | Yes | — | Luna MySQL password |
| `LUNA_DB_NAME` | No | `luna` | Luna database name |

### 11.3 DSPy LM Configuration

```python
import dspy

# Provider configuration mapping
LM_CONFIGS = {
    "gemini": "gemini/gemini-2.5-pro",
    "anthropic": "anthropic/claude-sonnet-4-6",
    "openai": "openai/gpt-4",
}

def configure_dspy(provider: str, model: str, api_key: str):
    lm = dspy.LM(
        model=f"{provider}/{model}" if "/" not in model else model,
        api_key=api_key,
        max_tokens=4096,
    )
    dspy.configure(lm=lm)
```

---

## 12. Module Layout

```
spur_service/
├── __init__.py
├── main.py                        # FastAPI app entry point, lifespan
├── config.py                      # Pydantic Settings, env vars
│
├── api/                           # REST API layer
│   ├── __init__.py
│   ├── conversations.py           # /api/conversations/* routes
│   ├── rubrics.py                 # /api/rubrics/* routes
│   ├── scoring.py                 # /api/score/* routes
│   ├── optimization.py            # /api/optimize/* routes
│   └── health.py                  # /api/health, /api/info routes
│
├── models/                        # Pydantic data models
│   ├── __init__.py
│   ├── conversation.py            # Turn, Conversation, ConversationSummary
│   ├── rubric.py                  # RubricItem, Rubric
│   ├── score.py                   # ItemScore, ConversationScore
│   ├── optimization.py            # OptimizationRun
│   └── requests.py                # API request/response models
│
├── pipeline/                      # DSPy modules (core SPUR logic)
│   ├── __init__.py
│   ├── signatures.py              # All DSPy Signatures
│   ├── extractor.py               # PatternExtractor module
│   ├── summarizer.py              # RubricSummarizer module
│   ├── scorer.py                  # SatisfactionScorer module
│   ├── pipeline.py                # SPURPipeline (orchestrator)
│   └── metrics.py                 # DSPy metric functions
│
├── data/                          # Data access layer
│   ├── __init__.py
│   ├── source.py                  # ConversationSource (abstract)
│   ├── spur_repo.py               # SPURConversationRepository
│   ├── luna_adapter.py            # LunaConversationAdapter
│   ├── rubric_repo.py             # RubricRepository
│   ├── score_repo.py              # ScoreRepository
│   ├── optimization_repo.py       # OptimizationRunRepository
│   ├── pool.py                    # Connection pool factory
│   └── factory.py                 # ConversationSourceFactory
│
├── migrations/
│   └── 001_initial_schema.sql     # Full schema from Section 10.1
│
├── artifacts/                     # DSPy optimized program state (gitignored)
│   ├── extractor/
│   ├── summarizer/
│   └── scorer/
│
└── tests/
    ├── __init__.py
    ├── test_extractor.py
    ├── test_summarizer.py
    ├── test_scorer.py
    ├── test_conversation_api.py
    ├── test_rubric_api.py
    ├── test_score_api.py
    └── conftest.py                # Fixtures, test DB setup
```

---

## 13. Mathematical Reference

### 13.1 SPUR Satisfaction Score

The overall satisfaction rubric score **R** is computed as:

```
R = SUM(i=1..n) r_sat_i  -  SUM(j=1..n) r_dsat_j
```

Where:
- `r_sat_i` = impact score for satisfaction item `i` (0 if not matched, 1-10 if matched)
- `r_dsat_j` = impact score for dissatisfaction item `j` (0 if not matched, 1-10 if matched)
- `n` = rubric size (default: 10)

**Score range**: `[-10*n, +10*n]` → `[-100, +100]` with n=10

### 13.2 Normalized Score

```
normalized = 2 * (R - min) / (max - min) - 1
```

Where `min = -10*n` and `max = +10*n`. Output range: `[-1.0, +1.0]`

### 13.3 Classification

```
label = "satisfied"     if R > 0
label = "dissatisfied"  if R <= 0
```

### 13.4 Per-Item Scoring Rule

```
For each rubric item:
  IF match == True:
    score = impact    (1-10, from LLM)
  ELSE:
    score = 0
```

### 13.5 Paper Results Summary

| Dataset | SPUR Accuracy | SPUR F1 | Best Baseline F1 | Training % |
|---------|--------------|---------|-------------------|------------|
| Bing Copilot | 78.4% | 77.4 | 74.1 (ZeroShot) | 0.8% |
| MWOZ | — | 63.2 | 56.9 (ASAP) | 5% |
| SGD | — | 75.2 | 66.4 (ASAP) | 5% |
| ReDial | — | 70.0 | 67.6 (ASAP) | 5% |

Key finding: SPUR achieves higher accuracy with **significantly less training data** than embedding-based methods, while providing full interpretability.

---

*This document describes the complete SPUR Service architecture as of 2026-03-04. Implementation will proceed through Change Requests managed by the team workflow.*
