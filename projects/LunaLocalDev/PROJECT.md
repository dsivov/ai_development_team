# Project: LunaLocalDev

## Overview
Local development of Luna project, orginaly runs on ubuntu server on AWS instance. 
It has 3 main parts:
1) Backend server
    Git: https://github.com/aharonav/luna
2) WEb UI server
    Git: https://github.com/aharonav/luna_ui
3) Databases setup
    We will work mainly on Backend server, but we need UI server up and running for tests and as reference
 
## Status
- **State**: active
- **Created**: 2026-03-02
- **Last Updated**: 2026-03-08
- **Current Phase**: feature development (CR-001 complete)

## Team Assignments
- **Manager**: responsible for overall coordination
- **Architect**: responsible for design
- **Developer**: implementing features
- **Integrator**: managing integration and tests
- **DevOp**: infrastructure support
- **Production Engineer**: release management

## Branches
- Feature branches: `feature/CR-XXX-*`
- Development: `development`
- Production: `main`

## Technology Stack

### Backend (Luna)
- **Language**: Python 3.10+
- **Framework**: FastAPI + Uvicorn (port 2083)
- **WebSocket**: Socket.IO / FastAPI (port 8443)
- **Background Jobs**: ARQ (async Redis queue)
- **Database**: MySQL 8.0 (via aiomysql async pool)
- **Cache**: Redis 7 (via aioredis + fastapi_cache)
- **Test Framework**: pytest + pytest-asyncio
- **Linting**: Ruff
- **Environment**: Conda `luna` (Python 3.10.19)

### Frontend (Luna UI / "Sellence")
- **Language**: JavaScript
- **Framework**: Vue 3.4+
- **Build Tool**: Vite 7
- **State Management**: Vuex 4
- **Router**: Vue Router 4
- **UI**: Bootstrap 5
- **HTTP Client**: Axios
- **WebSocket**: Socket.IO client
- **i18n**: vue-i18n
- **Dev Server**: Vite (port 8080, API proxy to backend)

### Infrastructure (Local)
- **MySQL**: Docker container `luna-mysql` (mysql:8.0, port 3306)
- **Redis**: Docker container `luna-redis` (redis:7-alpine, port 6379)
- **Database**: `luna` (67 tables)

## Local Setup
- See: `docs/local_setup_guide.md` (248 lines, full setup instructions)

## Key Files
- Architecture: `ARCHITECTURE.md`
- Tasks: `TASKS.md`
- Change Requests: `CHANGEREQUESTS.md`
- Changelog: `CHANGELOG.md`
- Setup Guide: `docs/local_setup_guide.md`
- SPUR Design: `docs/design_spur_service.md`
