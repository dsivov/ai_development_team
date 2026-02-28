"""
validate_runtime.py — End-to-end runtime validation for ContextGraph SDK.

Exercises the full ContextGraph lifecycle against a local Ollama backend:
  1. Initialize ContextGraph with Ollama LLM + embeddings
  2. Insert a sample document with decision context
  3. Run aquery() in hybrid mode
  4. Run cgr3_query() for iterative reasoning
  5. Call emit_decision_trace() for real-time decision capture
  6. Call find_precedents() for semantic precedent search

Prints clear PASS/FAIL for each step.

Usage:
    conda activate lightrag
    cd /home/dsivov/Work/LightRAG
    python /home/dsivov/Work/ai_development_team/projects/context-graph/src/validate_runtime.py
"""

import asyncio
import os
import shutil
import sys
import traceback
from functools import partial

# Ensure the LightRAG source is importable
LIGHTRAG_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "LightRAG"))
if LIGHTRAG_ROOT not in sys.path:
    sys.path.insert(0, LIGHTRAG_ROOT)

from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(LIGHTRAG_ROOT, ".env"), override=False)

from lightrag import ContextGraph, QueryParam, RelationContext
from lightrag.llm.ollama import ollama_model_complete, ollama_embed
from lightrag.utils import EmbeddingFunc

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

WORKING_DIR = os.path.join(LIGHTRAG_ROOT, ".validate_runtime_cg")

SAMPLE_DOCUMENT = """\
Project Titan Board Meeting — 2024-09-15

The executive committee met to discuss the Q4 budget allocation for Project Titan,
a next-generation data analytics platform. CFO Maria Chen presented the financial
overview, noting that the project had consumed 60% of its annual budget in the first
three quarters. She recommended a 15% budget increase for Q4 to cover additional
cloud infrastructure costs.

CTO James Rodriguez raised concerns about the timeline. The engineering team had
encountered significant technical debt in the legacy data pipeline, requiring a
four-week refactoring effort. He proposed splitting the remaining work into two
phases: Phase 1 would modernize the ETL pipeline (estimated at $450K), and Phase 2
would deploy the real-time analytics dashboard (estimated at $320K).

VP of Product Sarah Kim supported the phased approach but stressed that the
real-time dashboard was the key differentiator for the Q1 2025 product launch.
She recommended prioritizing Phase 2 if resources became constrained.

After deliberation, CEO David Park approved the 15% budget increase and endorsed
the two-phase plan. He directed James Rodriguez to begin Phase 1 immediately and
deliver a progress report by October 15th. The budget increase was approved
contingent on achieving the Phase 1 milestone on schedule.

Decision: The board approved a 15% Q4 budget increase ($115K additional) for
Project Titan, with a two-phase delivery plan. Phase 1 (ETL modernization) must
complete by October 15th as a gate for Phase 2 funding release.
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _header(title: str) -> None:
    width = 60
    print(f"\n{'=' * width}")
    print(f"  {title}")
    print(f"{'=' * width}")


_step_results: list[bool] = []


def _result(step: str, passed: bool, detail: str = "") -> None:
    _step_results.append(passed)
    tag = "PASS" if passed else "FAIL"
    print(f"  [{tag}] {step}")
    if detail:
        for line in detail.strip().splitlines():
            print(f"         {line}")


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------

async def step_initialize() -> ContextGraph:
    """Step 1: Initialize ContextGraph with Ollama."""
    _header("Step 1: Initialize ContextGraph")

    if os.path.exists(WORKING_DIR):
        shutil.rmtree(WORKING_DIR)
    os.makedirs(WORKING_DIR, exist_ok=True)

    cg = ContextGraph(
        working_dir=WORKING_DIR,
        llm_model_func=ollama_model_complete,
        llm_model_name=os.getenv("LLM_MODEL", "qwen2.5:7b"),
        summary_max_tokens=8192,
        llm_model_kwargs={
            "host": os.getenv("LLM_BINDING_HOST", "http://localhost:11434"),
            "options": {"num_ctx": 8192},
            "timeout": 300,
        },
        embedding_func=EmbeddingFunc(
            embedding_dim=int(os.getenv("EMBEDDING_DIM", "768")),
            max_token_size=int(os.getenv("OLLAMA_EMBEDDING_NUM_CTX", "8192")),
            func=partial(
                ollama_embed.func,
                embed_model=os.getenv("EMBEDDING_MODEL", "nomic-embed-text"),
                host=os.getenv("EMBEDDING_BINDING_HOST", "http://localhost:11434"),
            ),
        ),
    )
    await cg.initialize_storages()

    # Warm up the LLM so model loading doesn't eat into extraction timeout
    print("  Warming up LLM model (first call triggers model load)...")
    await cg.aquery("ping", param=QueryParam(mode="naive"))
    print("  Model warm-up complete.")

    _result("ContextGraph initialized", True, f"working_dir={WORKING_DIR}")
    return cg


async def step_insert(cg: ContextGraph) -> None:
    """Step 2: Insert a sample document."""
    _header("Step 2: Insert Sample Document")

    await cg.ainsert(SAMPLE_DOCUMENT)

    # Verify entities were extracted by inspecting the underlying NetworkX graph
    graph = await cg.chunk_entity_relation_graph._get_graph()
    node_count = graph.number_of_nodes()
    edge_count = graph.number_of_edges()

    passed = node_count > 0 and edge_count > 0
    _result(
        "Document ingestion",
        passed,
        f"Extracted {node_count} entities, {edge_count} relations",
    )
    if not passed:
        print("  WARNING: Ingestion failed (likely LLM timeout). Steps 3-4 will have no graph data.")


async def step_aquery(cg: ContextGraph) -> None:
    """Step 3: Run aquery() in hybrid mode."""
    _header("Step 3: aquery() — Hybrid Mode")

    result = await cg.aquery(
        "What budget decisions were made for Project Titan?",
        param=QueryParam(mode="hybrid"),
    )
    result_str = str(result).strip() if result else ""
    passed = len(result_str) > 20 and result_str.lower() != "none" and "[no-context]" not in result_str
    preview = result_str[:300] + ("..." if len(result_str) > 300 else "")
    _result("Hybrid query", passed, f"Response ({len(result_str)} chars):\n{preview}")


async def step_cgr3(cg: ContextGraph) -> None:
    """Step 4: Run cgr3_query() for iterative reasoning."""
    _header("Step 4: cgr3_query() — Iterative Reasoning")

    result = await cg.cgr3_query(
        query="Who approved the budget increase and what conditions were attached?",
        mode="hybrid",
        max_iterations=2,
        top_k=60,
    )
    result_str = str(result).strip() if result else ""
    passed = len(result_str) > 20 and "[no-context]" not in result_str
    preview = result_str[:300] + ("..." if len(result_str) > 300 else "")
    _result("CGR3 query", passed, f"Response ({len(result_str)} chars):\n{preview}")


async def step_emit_decision_trace(cg: ContextGraph) -> None:
    """Step 5: Call emit_decision_trace() to capture a runtime decision."""
    _header("Step 5: emit_decision_trace()")

    rc = RelationContext(
        supporting_sentences=[
            "CEO David Park approved the 15% budget increase and endorsed the two-phase plan."
        ],
        temporal_info="Q4 2024, Phase 1 deadline October 15 2024",
        quantitative_data="15% increase = $115K additional",
        decision_trace="Board approved Q4 budget increase for Project Titan contingent on Phase 1 milestone",
        provenance="Board meeting minutes 2024-09-15",
        approved_by="David Park",
        approved_via="in_person",
        valid_from="2024-09-15",
        valid_until="2024-12-31",
        policy_ref="AnnualBudgetPolicy_2024",
        confidence_score=0.95,
    )

    await cg.emit_decision_trace(
        src="David Park",
        tgt="Project Titan",
        relation_type="APPROVED_BUDGET_INCREASE",
        rc=rc,
        upsert=True,
    )

    # Verify the edge was created
    edge = await cg.chunk_entity_relation_graph.get_edge("David Park", "Project Titan")
    passed = edge is not None and "relation_context" in edge
    detail = ""
    if passed:
        stored_rc = RelationContext.from_json(edge["relation_context"])
        detail = (
            f"Edge created: David Park -> Project Titan\n"
            f"decision_trace: {stored_rc.decision_trace[:80]}...\n"
            f"confidence_score: {stored_rc.confidence_score}"
        )
    _result("Decision trace emitted", passed, detail)


async def step_find_precedents(cg: ContextGraph) -> None:
    """Step 6: Call find_precedents() for semantic precedent search."""
    _header("Step 6: find_precedents()")

    precedents = await cg.find_precedents(
        query_text="budget approval for a project with milestone conditions",
        top_k=5,
        min_confidence=0.0,
    )

    passed = len(precedents) > 0
    detail_lines = [f"Found {len(precedents)} precedent(s)"]
    for i, p in enumerate(precedents[:3]):
        rc = p["relation_context"]
        detail_lines.append(
            f"  [{i+1}] {p['src_id']} -> {p['tgt_id']}  "
            f"(confidence={rc.confidence_score})"
        )
        if rc.decision_trace:
            detail_lines.append(f"      trace: {rc.decision_trace[:80]}...")
    _result("Precedent search", passed, "\n".join(detail_lines))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

async def main() -> int:
    steps = [
        ("Initialize ContextGraph", step_initialize),
        ("Insert Sample Document", step_insert),
        ("aquery (hybrid)", step_aquery),
        ("cgr3_query (iterative)", step_cgr3),
        ("emit_decision_trace", step_emit_decision_trace),
        ("find_precedents", step_find_precedents),
    ]

    cg = None
    _step_results.clear()

    for name, step_fn in steps:
        try:
            if name == "Initialize ContextGraph":
                cg = await step_fn()
            else:
                await step_fn(cg)
        except Exception:
            _result(name, False, traceback.format_exc())
            if cg is None:
                print("\n  Aborting: ContextGraph initialization failed.")
                break

    # Cleanup
    if cg is not None:
        try:
            await cg.finalize_storages()
        except Exception:
            pass

    # Summary
    passed_count = sum(1 for r in _step_results if r)
    failed_count = sum(1 for r in _step_results if not r)
    total = len(_step_results)
    _header("Validation Summary")
    print(f"  Total steps: {total}")
    print(f"  Passed:      {passed_count}")
    print(f"  Failed:      {failed_count}")
    print()

    if failed_count == 0:
        print("  All steps PASSED.")
    else:
        print(f"  {failed_count} step(s) FAILED — see details above.")

    return 1 if failed_count else 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
