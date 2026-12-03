# Architecture

## Overview

DataPilot is a local-first, analytics-oriented application. A user uploads a CSV dataset, asks a question in natural language, and receives a verified answer, tables, and charts. Generated analysis code never runs in the FastAPI backend process — it runs only inside a restricted Docker sandbox whose restrictions are enforced by a trusted sandbox manager.

## Components

### Frontend (React + Vite)

- Single-page application at `http://localhost:5173` (dev)
- Pages: dashboard, datasets, dataset detail, analysis workspace, history
- Auth: access token stored in an HTTP-only cookie; CSRF token in a non-HTTP-only cookie validated via `X-CSRF-Token` header
- Charts rendered with Plotly; responsive layouts with Tailwind CSS

### Backend (FastAPI)

- REST API at `http://localhost:8000` (dev); OpenAPI docs at `/docs`
- Auth: register/login/logout/me with bcrypt password hashing and JWT access tokens
- API prefix: `/api/v1`
- Routes are thin; business logic lives in service modules under `app/services/`
- Database access via SQLAlchemy 2.x + Alembic migrations

### Orchestrator (controlled agent)

Runs the analysis pipeline in explicit stages:

`INSPECT → PLAN → GENERATE → VALIDATE → EXECUTE → OBSERVE → VERIFY → RESPOND → FINISH`

The orchestrator controls all transitions. The model (Gemini) only produces structured plans and code; it never chooses infrastructure, Docker options, or host paths.

### Sandbox (Docker)

- Image: `datapilot-sandbox:latest` (built from `sandbox/Dockerfile`)
- Runs as non-root user `datapilot`
- Network mode: none
- Read-only root filesystem; read-only input mount for the dataset CSV
- All Linux capabilities dropped; no-new-privileges
- Seccomp profile (fork/execve/clone denied)
- CPU, memory, PID, and wall-clock timeout limits
- Bounded stdout/stderr and result output
- Automatic container removal after execution
- No Docker socket mounted; no secrets or application credentials available

### Persistence (PostgreSQL)

- Service `db` on `localhost:5433` (localhost-only binding)
- Named volume `datapilot-db-data` for persistence
- Health check via `pg_isready`

## Trust boundaries

| Boundary | Enforced by |
|----------|-------------|
| User → Frontend | HTTPS/TLS in production; cookie auth with CSRF |
| Frontend → Backend | Authenticated HTTP-only cookie + CSRF header |
| Backend → AI provider (Gemini) | Server-side API key only; structured JSON output |
| Backend → Sandbox | Trusted sandbox manager; container restrictions |
| Sandbox → Host | Network none; no Docker socket; read-only fs; resource limits |
| Backend → Database | User-scoped queries; ownership enforcement |

## Data flow

1. User uploads CSV → backend validates → stores privately → returns dataset ID
2. User asks question → orchestrator inspects schema → planner produces plan
3. Orchestrator generates code → validates policy → sandbox executes
4. Sandbox output → orchestrator validates → verifies with DuckDB (eligible metrics)
5. Response composed only from actual execution output + verification evidence
6. Result and verification persisted to PostgreSQL

## Configuration

All configuration is via environment variables (see `.env.example`). Secrets are never logged. `APP_SECRET_KEY` is required at startup.
