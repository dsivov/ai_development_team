# Change Requests — Context_Graph

<!-- LAST_UPDATED: 2026-03-01T08:10:00Z -->
<!-- NEXT_ID: CR-002 -->

## Open

### CR-001: Local Development Environment Setup with GPT-5
- **Status**: open
- **Priority**: high
- **Project**: Context_Graph
- **Scope**: small
- **Created**: 2026-03-01T08:10:00Z
- **Created By**: manager
- **Description**: Clone Context_Graph from GitHub (https://github.com/dsivov/Context_Graph) and get it running locally with GPT-5 as the LLM model. Covers Python environment setup, dependency installation, .env configuration with OpenAI credentials and GPT-5 model binding, storage backend setup, API server startup, and a smoke test to confirm end-to-end functionality.
- **Requirements**:
  - Clone https://github.com/dsivov/Context_Graph and set up Python 3.10+ environment using `uv`
  - Install all dependencies including API extras (`uv sync --extra api`)
  - Configure `.env` with OpenAI API key, `LLM_BINDING=openai`, `LLM_MODEL=gpt-5`, `USE_CONTEXT_GRAPH=true`
  - Configure embedding model (`EMBEDDING_BINDING=openai`, `EMBEDDING_MODEL=text-embedding-3-large`, `EMBEDDING_DIM=3072`)
  - Configure file-based storage backends for local dev (NetworkXStorage, NanoVectorDBStorage, JsonKVStorage)
  - Start the API server (`lightrag-server` or `uvicorn`) and verify `/health` endpoint responds
  - Run smoke test: ingest a sample document via `ainsert()` and execute a query via `aquery()` confirming GPT-5 is responding correctly

## In Progress

<!-- No change requests in progress -->

## Completed

<!-- No completed change requests -->

## Closed

<!-- No closed change requests -->
