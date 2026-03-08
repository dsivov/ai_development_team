# Luna Local Development Setup Guide

> Verified on macOS (Darwin 25.3.0) — 2026-03-08

## Prerequisites

| Dependency | Version | Notes |
|------------|---------|-------|
| Docker Desktop | Any recent | For MySQL 8.0 and Redis containers |
| Conda (Miniconda/Anaconda) | Any | Python environment management |
| Node.js | v25+ | For Luna UI (Vite dev server) |
| npm | v11+ | Comes with Node.js |
| Git | Any | To clone repositories |

## Architecture Overview

```
Browser (:8080)  →  Vite Dev Server  →  /api proxy  →  FastAPI Backend (:2083)
                                                            ↓
                                                      MySQL (:3306)
                                                      Redis (:6379)
```

## Step 1: Clone Repositories

```bash
mkdir -p projects/LunaLocalDev/repo
cd projects/LunaLocalDev/repo
git clone https://github.com/aharonav/luna.git
git clone https://github.com/aharonav/luna_ui.git
```

## Step 2: Start Infrastructure (Docker)

Start MySQL 8.0 and Redis containers:

```bash
docker run -d \
  --name luna-mysql \
  -e MYSQL_ROOT_PASSWORD=luna_root_pass \
  -e MYSQL_DATABASE=luna \
  -e MYSQL_USER=luna_user \
  -e MYSQL_PASSWORD=luna_pass \
  -p 3306:3306 \
  --health-cmd="mysqladmin ping -h localhost" \
  --health-interval=10s \
  mysql:8.0

docker run -d \
  --name luna-redis \
  -p 6379:6379 \
  --health-cmd="redis-cli ping" \
  --health-interval=10s \
  redis:latest
```

Wait for healthy status:
```bash
docker ps  # Both should show "healthy"
```

### Load Database

If you have a SQL dump (e.g., `backup_2026-02-12.sql`):
```bash
docker exec -i luna-mysql mysql -u luna_user -pluna_pass luna < backup_2026-02-12.sql
```

Verify:
```bash
docker exec luna-mysql mysql -u luna_user -pluna_pass luna -e "SHOW TABLES;" | wc -l
# Expected: ~103 tables
```

## Step 3: Set Up Backend (Python)

### Create Conda Environment

```bash
conda create -n luna python=3.10 -y
conda activate luna
```

### Install Dependencies

```bash
cd projects/LunaLocalDev/repo/luna
pip install -r requirements.txt
pip install pytest pytest-asyncio  # For running tests
```

### Configure Environment

Create/edit `.env` in the `luna/` directory:

```env
# Database Configuration (Docker MySQL)
DB_HOST=127.0.0.1
DB_USER=luna_user
DB_PASSWORD=luna_pass
DB_DATABASE=luna
DB_PORT=3306

# Run mode
RUN_MODE=app_server
DEV_ENV=true

# Auth
SECRET_KEY="<your-secret-key>"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=18000

# Redis (Docker)
REDIS_URL=redis://localhost:6379

# CORS dev origins
DEV_SERVER=http://localhost:8080
LOCALHOST=http://localhost:3000

# AI API Keys (add as needed)
OPENAI_API_KEY=<your-key>
ANTHROPIC_API_KEY=<your-key>
```

### Start Backend Server

```bash
conda activate luna
cd projects/LunaLocalDev/repo/luna
uvicorn http_server:app --host 0.0.0.0 --port 2083 --reload
```

Verify:
```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:2083/docs
# Expected: 200
```

The FastAPI Swagger docs are available at: http://localhost:2083/docs

## Step 4: Set Up UI (Vue 3 / Vite)

### Install Dependencies

```bash
cd projects/LunaLocalDev/repo/luna_ui
npm install
```

### Start Dev Server

```bash
VUE_APP_API_URL=http://localhost:2083 npm run dev
```

The UI will be available at: http://localhost:8080

The Vite dev server proxies `/api/*` requests to the backend automatically.

## Step 5: Verify Connectivity

### Infrastructure
```bash
docker exec luna-redis redis-cli ping                    # → PONG
docker exec luna-mysql mysql -u luna_user -pluna_pass \
  luna -e "SELECT COUNT(*) FROM contact;"                # → row count
```

### Backend
```bash
curl http://localhost:2083/docs                          # → 200 (Swagger UI)
```

### UI
```bash
curl -s http://localhost:8080 | head -1                  # → <!DOCTYPE html>
```

## Step 6: Run Tests

### Backend Unit Tests (no server needed)

```bash
conda activate luna
cd projects/LunaLocalDev/repo/luna
PYTHONPATH=$(pwd):$PYTHONPATH python tests/run_all_tests.py
```

Expected: 9 test suites, ~140 tests, all passing.

### Test Runner Options

```bash
python tests/run_all_tests.py              # Unit tests only
python tests/run_all_tests.py --all        # Unit + integration + e2e
python tests/run_all_tests.py --db         # Unit + DB-backed tests
python tests/run_all_tests.py --e2e        # Unit + end-to-end (needs live server + Firebase token)
python tests/run_all_tests.py --integration # Unit + integration tests
```

### Frontend Tests

No test suite is currently configured for the Luna UI repository.

## Known Limitations (Local vs. AWS)

| Area | Local | AWS Production |
|------|-------|----------------|
| **Authentication** | Firebase tokens required; no local auth bypass. Tokens in `.env` may expire. | Full Firebase auth with Google SSO |
| **SSL/TLS** | HTTP only (no SSL certs locally) | HTTPS with valid certificates |
| **Google Cloud services** | Firebase credentials path points to `/home/ubuntu/...` (Ubuntu paths). Needs adjustment for macOS. | Native GCP integration |
| **S3 Storage** | Requires valid AWS credentials in `.env` | IAM role-based access |
| **Redshift** | Remote connection to AWS Redshift (requires network access) | Same-VPC access |
| **ARQ Workers** | Not started by default; need separate process | Managed by systemd |
| **OTel/Loki** | Sends to remote endpoints (may fail without VPN) | Same-network access |
| **Webhook endpoints** | Not reachable from external services (WhatsApp, Twilio, etc.) | Public-facing with valid SSL |
| **pytest** | Must be installed manually (`pip install pytest pytest-asyncio`) | Pre-installed in deployment |
| **PYTHONPATH** | Must include luna repo root for test imports | Handled by systemd service |
| **Log file path** | `.env` references `/home/ubuntu/luna/luna.log` — needs local path | Ubuntu filesystem |

## Quick Start Summary

```bash
# 1. Start infrastructure
docker start luna-mysql luna-redis

# 2. Start backend
conda activate luna
cd projects/LunaLocalDev/repo/luna
uvicorn http_server:app --host 0.0.0.0 --port 2083 --reload

# 3. Start UI (in another terminal)
cd projects/LunaLocalDev/repo/luna_ui
VUE_APP_API_URL=http://localhost:2083 npm run dev

# 4. Open browser
open http://localhost:8080
```

## Ports Reference

| Service | Port | Protocol |
|---------|------|----------|
| Luna Backend (FastAPI) | 2083 | HTTP |
| Luna UI (Vite) | 8080 | HTTP |
| MySQL | 3306 | TCP |
| Redis | 6379 | TCP |
