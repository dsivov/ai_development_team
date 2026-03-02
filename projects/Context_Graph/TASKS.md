# Task Board — Context_Graph

<!-- LAST_UPDATED: 2026-03-01T08:22:00Z -->
<!-- NEXT_ID: TASK-003 -->

## Pending

### TASK-002: Smoke test Context_Graph: ainsert() + aquery() with GPT-5
- **Status**: pending
- **Priority**: medium
- **Assigned To**: developer
- **Project**: Context_Graph
- **CR**: CR-001
- **Created**: 2026-03-01T08:22:00Z
- **Created By**: architect
- **Depends On**: TASK-001
- **Description**: Depends on TASK-001 (DevOp env setup must be complete). Write a smoke test script at `projects/Context_Graph/src/smoke_test.py` that: (1) imports and initializes the ContextGraph/LightRAG client pointing at the running local server, (2) inserts a sample document via `ainsert()` — e.g. a 2-3 sentence paragraph about a fictional board decision, (3) executes `aquery()` with a relevant question, (4) asserts the response is non-empty and prints the GPT-5 output. Run the script and confirm GPT-5 is responding. Acceptance criteria: script runs without error, GPT-5 response is printed, no timeouts.

### TASK-001: Set up Context_Graph local dev environment with GPT-5
- **Status**: pending
- **Priority**: high
- **Assigned To**: devop
- **Project**: Context_Graph
- **CR**: CR-001
- **Created**: 2026-03-01T08:20:00Z
- **Created By**: architect
- **Description**: Clone https://github.com/dsivov/Context_Graph. Set up Python 3.10+ environment with `uv`. Run `uv sync --extra api`. Create `.env` with: `OPENAI_API_KEY=<key>`, `LLM_BINDING=openai`, `LLM_MODEL=gpt-5`, `USE_CONTEXT_GRAPH=true`, `EMBEDDING_BINDING=openai`, `EMBEDDING_MODEL=text-embedding-3-large`, `EMBEDDING_DIM=3072`. Configure storage backends: `KVStorage=JsonKVStorage`, `VectorStorage=NanoVectorDBStorage`, `GraphStorage=NetworkXStorage`. Start API server (`lightrag-server` or `uvicorn`) and verify `GET /health` returns 200. Acceptance criteria: server running, `/health` responds, `.env` configured.

## In Progress

<!-- No tasks in progress -->

## In Review

<!-- No tasks in review -->

## Testing

<!-- No tasks in testing -->

## Approved

<!-- No approved tasks -->

## Done

<!-- No completed tasks -->

## Blocked

<!-- No blocked tasks -->
