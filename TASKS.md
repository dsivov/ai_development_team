# Task Board

<!-- LAST_UPDATED: 2026-03-08T21:00:00Z -->
<!-- NEXT_ID: TASK-013 -->

## Pending

### TASK-007: Scaffold SPUR service project structure and configuration
- **Status**: pending
- **Priority**: high
- **Assigned To**: developer
- **Project**: LunaLocalDev
- **CR**: CR-002
- **Phase**: A
- **Created**: 2026-03-08T21:00:00Z
- **Updated**: 2026-03-08T21:00:00Z
- **Created By**: architect
- **Description**: Create the `spur_service/` directory structure as defined in the design document (Section 12). Implement `config.py` using Pydantic `BaseSettings` with all environment variables from Section 11 (SPUR_DB_*, SPUR_REDIS_URL, SPUR_LLM_*, SPUR_PORT, SPUR_HOST, SPUR_LOG_LEVEL, SPUR_ARTIFACT_DIR, SPUR_RUBRIC_SIZE, SPUR_BATCH_SIZE, SPUR_CONVERSATION_SOURCE, LUNA_DB_*). Create `__init__.py` files for all packages. Create `main.py` with basic FastAPI app skeleton (empty lifespan, CORS middleware, API prefix `/api`). Include a `.env.example` with all variables documented.
- **Acceptance Criteria**:
  - Directory tree matches Section 12 layout (api/, models/, pipeline/, data/, migrations/, artifacts/, tests/)
  - `config.py` loads all 19 env vars with correct defaults and types
  - `main.py` creates FastAPI app with lifespan stub and CORS
  - `.env.example` documents all variables with comments
  - `python -c "from spur_service.config import Settings; s = Settings(); print(s.spur_port)"` prints 8100

### TASK-008: Implement MySQL connection pool and schema migration
- **Status**: pending
- **Priority**: high
- **Assigned To**: developer
- **Project**: LunaLocalDev
- **CR**: CR-002
- **Phase**: A
- **Depends On**: TASK-007
- **Created**: 2026-03-08T21:00:00Z
- **Updated**: 2026-03-08T21:00:00Z
- **Created By**: architect
- **Description**: Implement `data/pool.py` with async MySQL connection pool factory using aiomysql. The pool must accept Settings and create a pool with configurable min/max size (SPUR_DB_POOL_MIN/MAX). Write `migrations/001_initial_schema.sql` containing all 7 CREATE TABLE statements from Section 10 (spur_conversation, spur_turn, spur_rubric, spur_rubric_item, spur_score_run, spur_score_item, spur_optimization_run) with all indices, foreign keys, and CASCADE deletes. Create a migration runner utility that executes SQL files against the database. Wire pool creation and migration into FastAPI lifespan in `main.py`.
- **Acceptance Criteria**:
  - `pool.py` creates aiomysql pool with configurable min/max connections
  - `001_initial_schema.sql` creates all 7 tables with correct columns, types, indices, and foreign keys
  - Migration runner executes SQL and is idempotent (IF NOT EXISTS)
  - Pool initializes on app startup and closes on shutdown
  - Unit test with mocked aiomysql verifies pool creation parameters

### TASK-009: Implement core Pydantic data models
- **Status**: pending
- **Priority**: high
- **Assigned To**: developer
- **Project**: LunaLocalDev
- **CR**: CR-002
- **Phase**: A
- **Depends On**: TASK-007
- **Created**: 2026-03-08T21:00:00Z
- **Updated**: 2026-03-08T21:00:00Z
- **Created By**: architect
- **Description**: Implement all Pydantic 2.0+ models from Section 8 of the design document across `models/` subpackage. Core domain models: `conversation.py` (Turn, Conversation, ConversationSummary), `rubric.py` (RubricItem, Rubric with status enum: learning/ready/failed), `score.py` (ItemScore, ConversationScore with normalized_score in [-1,1]), `optimization.py` (OptimizationRun with status enum: pending/running/completed/failed). API models in `requests.py`: ImportConversationRequest, BatchImportRequest, TurnInput, SetLabelRequest, PaginatedResponse[T], LearnRubricRequest, LearnRubricResponse, ScoreRequest, BatchScoreRequest, BatchScoreResponse, OptimizeRequest. All models must use `model_config = ConfigDict(from_attributes=True)` for ORM compatibility.
- **Acceptance Criteria**:
  - All models defined with correct field types, defaults, and validators
  - Enums for label (satisfied/dissatisfied), rubric status, optimization status, item_type (sat/dsat), turn role (user/assistant/system)
  - PaginatedResponse is generic (PaginatedResponse[ConversationSummary], etc.)
  - All models importable from `spur_service.models`
  - Unit tests validate serialization, deserialization, and field validation for each model

### TASK-010: Implement health and info API endpoints
- **Status**: pending
- **Priority**: medium
- **Assigned To**: developer
- **Project**: LunaLocalDev
- **CR**: CR-002
- **Phase**: A
- **Depends On**: TASK-008, TASK-009
- **Created**: 2026-03-08T21:00:00Z
- **Updated**: 2026-03-08T21:00:00Z
- **Created By**: architect
- **Description**: Implement `api/health.py` with two endpoints: `GET /api/health` (returns DB pool status, Redis connectivity, service uptime) and `GET /api/info` (returns service version, configured LLM provider/model, conversation source type, rubric size setting). Register the health router in `main.py`. The health check must actually ping MySQL (SELECT 1) and Redis (PING) to verify connectivity, returning degraded status if either is unreachable.
- **Acceptance Criteria**:
  - `GET /api/health` returns `{"status": "healthy|degraded", "database": "connected|error", "redis": "connected|error", "uptime_seconds": N}`
  - `GET /api/info` returns `{"version": "0.1.0", "llm_provider": "...", "llm_model": "...", "conversation_source": "...", "rubric_size": 10}`
  - Degraded status when DB or Redis is down (not 500, still 200 with status field)
  - Unit tests with mocked DB/Redis for both healthy and degraded scenarios

### TASK-011: Set up SPUR database in Docker and configure service environment
- **Status**: pending
- **Priority**: high
- **Assigned To**: devop
- **Project**: LunaLocalDev
- **CR**: CR-002
- **Phase**: A
- **Depends On**: TASK-007
- **Created**: 2026-03-08T21:00:00Z
- **Updated**: 2026-03-08T21:00:00Z
- **Created By**: architect
- **Description**: Add the `spur` database to the existing Docker MySQL instance (luna-mysql container). Create user `spur_user` with full privileges on the `spur` database. Verify Redis (luna-redis) is accessible for SPUR service. Create a `.env` file for the SPUR service with all required environment variables pointing to local Docker services. Ensure the existing Luna Docker setup (docker-compose.luna.yml) is updated or a separate compose file is created for SPUR-specific DB initialization.
- **Acceptance Criteria**:
  - `spur` database exists in luna-mysql container
  - `spur_user` can connect and has full DDL/DML privileges on `spur`
  - Redis accessible at localhost:6379 for SPUR
  - `.env` file created with correct connection strings
  - `mysql -u spur_user -p -h 127.0.0.1 spur -e "SELECT 1"` succeeds

### TASK-012: Phase A integration test — service boots and health check passes
- **Status**: pending
- **Priority**: medium
- **Assigned To**: integrator
- **Project**: LunaLocalDev
- **CR**: CR-002
- **Phase**: A
- **Depends On**: TASK-008, TASK-009, TASK-010, TASK-011
- **Created**: 2026-03-08T21:00:00Z
- **Updated**: 2026-03-08T21:00:00Z
- **Created By**: architect
- **Description**: Verify the complete Phase A deliverable works end-to-end. Start the SPUR service (`uvicorn spur_service.main:app --port 8100`), verify it boots without errors, runs schema migration, and passes health check. Run all unit tests. Write an integration test in `tests/test_integration_phase_a.py` that boots the app via TestClient, verifies `/api/health` returns healthy status with DB and Redis connected, verifies `/api/info` returns correct configuration, and verifies all 7 tables exist in the `spur` database.
- **Acceptance Criteria**:
  - Service starts on port 8100 without errors
  - Schema migration creates all 7 tables
  - `GET /api/health` returns `{"status": "healthy", ...}`
  - `GET /api/info` returns correct config values
  - All unit tests pass (models, pool, health endpoints)
  - Integration test passes with real Docker MySQL + Redis

## In Progress
<!-- No tasks in progress -->

## In Review
<!-- No tasks in review -->

## Testing
<!-- No tasks in testing -->

## Approved

### TASK-001: Clone and analyze Luna backend repository
- **Status**: approved
- **Priority**: high
- **Assigned To**: devop
- **Project**: LunaLocalDev
- **CR**: CR-001
- **Created**: 2026-03-08T10:00:00Z
- **Updated**: 2026-03-08T18:30:00Z
- **Approved**: 2026-03-08T18:30:00Z
- **Approved By**: manager
- **Description**: Clone https://github.com/aharonav/luna into projects/LunaLocalDev/repo/luna. Analyze the codebase to identify: Python version requirements, dependency management (pip/conda/poetry), database configuration (MySQL connection details, migrations), environment variables needed, and how the application server starts. Document findings in a brief report back to Manager.

### TASK-002: Clone and analyze Luna UI repository
- **Status**: approved
- **Priority**: high
- **Assigned To**: devop
- **Project**: LunaLocalDev
- **CR**: CR-001
- **Created**: 2026-03-08T10:00:00Z
- **Updated**: 2026-03-08T18:30:00Z
- **Approved**: 2026-03-08T18:30:00Z
- **Approved By**: manager
- **Description**: Clone https://github.com/aharonav/luna_ui into projects/LunaLocalDev/repo/luna_ui. Analyze the codebase to identify: framework (React/Vue/Angular), Node.js version requirements, package manager (npm/yarn/pnpm), build/dev scripts, environment variables, and API endpoint configuration pointing to the backend. Document findings in a brief report back to Manager.

### TASK-003: Set up MySQL database access for local development
- **Status**: approved
- **Priority**: high
- **Assigned To**: devop
- **Project**: LunaLocalDev
- **CR**: CR-001
- **Created**: 2026-03-08T10:00:00Z
- **Updated**: 2026-03-08T18:30:00Z
- **Approved**: 2026-03-08T18:30:00Z
- **Approved By**: manager
- **Depends On**: TASK-001
- **Description**: Based on TASK-001 analysis, configure local MySQL database access for Luna. This includes: verifying MySQL is running locally (or installing it), creating the required database(s), running any schema migrations or seed scripts found in the Luna repo, and configuring connection credentials. Verify the database is accessible and populated.

### TASK-004: Get Luna backend server running locally
- **Status**: approved
- **Priority**: high
- **Assigned To**: devop
- **Project**: LunaLocalDev
- **CR**: CR-001
- **Created**: 2026-03-08T10:00:00Z
- **Updated**: 2026-03-08T20:00:00Z
- **Approved**: 2026-03-08T20:00:00Z
- **Approved By**: manager
- **Depends On**: TASK-001, TASK-003
- **Description**: Set up the Python environment (conda/venv), install all backend dependencies, configure environment variables (database connection, API keys, etc.), and start the Luna backend server locally. Verify it responds to API requests. Document the exact startup steps and any macOS-specific adjustments needed (Luna originally runs on Ubuntu).

### TASK-006: Verify end-to-end connectivity and document setup
- **Status**: approved
- **Priority**: medium
- **Assigned To**: integrator
- **Project**: LunaLocalDev
- **CR**: CR-001
- **Created**: 2026-03-08T10:00:00Z
- **Updated**: 2026-03-08T20:30:00Z
- **Approved**: 2026-03-08T20:30:00Z
- **Approved By**: manager
- **Depends On**: TASK-004, TASK-005
- **Description**: Verify the full stack works end-to-end: UI → Backend → Database. Test key user flows through the UI. Run any existing test suites in both repos. Create a docs/local_setup_guide.md documenting the complete setup process for team reference. Report any issues or limitations of the local environment compared to the AWS deployment.

### TASK-005: Get Luna UI server running locally
- **Status**: approved
- **Priority**: high
- **Assigned To**: devop
- **Project**: LunaLocalDev
- **CR**: CR-001
- **Created**: 2026-03-08T10:00:00Z
- **Updated**: 2026-03-08T18:30:00Z
- **Approved**: 2026-03-08T18:30:00Z
- **Approved By**: manager
- **Depends On**: TASK-002, TASK-004
- **Description**: Install Node.js dependencies, configure the UI to point to the local backend server, and start the development server. Verify the UI loads in a browser and can communicate with the backend. Document startup steps and any macOS-specific adjustments.

## Done
<!-- No completed tasks -->

## Blocked
<!-- No blocked tasks -->
