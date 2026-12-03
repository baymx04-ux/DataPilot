# Development

## One-time setup

### 1. Clone and configure environment

```bash
cp .env.example .env
# Edit .env: set APP_SECRET_KEY and GEMINI_API_KEY
```

`APP_SECRET_KEY` is required at startup. Generate one:

```bash
python -c 'import secrets; print(secrets.token_urlsafe(32))'
```

### 2. Start PostgreSQL (Docker Compose)

```bash
docker compose up -d db
```

Verify it is ready:

```bash
docker compose logs db
```

Stop:

```bash
docker compose down db
```

Connect with psql:

```bash
PGPASSWORD=datapilot_dev_password psql -h localhost -U datapilot -d datapilot
```

### 3. Run database migrations

```bash
cd backend
python -m alembic upgrade head
```

## Backend

### Install dependencies

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Run the server

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

API at `http://localhost:8000`; OpenAPI docs at `http://localhost:8000/docs`.

### Run tests

```bash
cd backend
source .venv/bin/activate
APP_SECRET_KEY="dev-secret-key-for-testing-only" python -m pytest tests/unit/
```

Note: `APP_SECRET_KEY` must be set. One test (`test_no_api_key_raises_without_client`) is expected to fail when a real API key is present in `.env`.

### Run migrations (new model changes)

```bash
cd backend
source .venv/bin/activate
python -m alembic revision --autogenerate -m "describe change"
python -m alembic upgrade head
```

## Frontend

### Install dependencies

```bash
cd frontend
npm install
```

### Run dev server

```bash
cd frontend
npm run dev
```

App at `http://localhost:5173`.

### Type check

```bash
cd frontend
npx tsc --noEmit
```

### Lint

```bash
cd frontend
npm run lint
```

### Production build

```bash
cd frontend
npm run build
```

## Sandbox image

Build the Docker sandbox image (trusted runner code only):

```bash
docker build -t datapilot-sandbox:latest -f sandbox/Dockerfile sandbox/
```

This image contains only Python, pandas, duckdb, and numpy. Generated analysis code executes inside containers created by the trusted sandbox manager (not in the FastAPI process).

## Evaluation

Run the known-answer evaluation (mocked mode — no Gemini API key or Docker required):

```bash
cd evaluation
python run_evaluation.py --mode mocked
```

Results are written to `evaluation/results/summary.json` and per-case raw outputs to `evaluation/results/raw/`.

## Repository checks

Before committing:

1. Backend tests pass (`pytest` with `APP_SECRET_KEY` set)
2. Frontend type check passes (`npx tsc --noEmit`)
3. Frontend lint passes (`npm run lint`)
4. No secrets in `.env` or committed files (`.env` is gitignored)
5. No private datasets or local database files committed (`data/`, `uploads/` are gitignored)

## Configuration variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `APP_SECRET_KEY` | Yes | — | JWT signing key (required at startup) |
| `DATABASE_URL` | No | `""` | PostgreSQL connection string |
| `GEMINI_API_KEY` | No | `""` | Gemini API key |
| `GEMINI_MODEL` | No | `""` | Gemini model identifier |
| `GEMINI_TIMEOUT_SECONDS` | No | `45` | Gemini API timeout |
| `APP_ENV` | No | `development` | Environment (affects cookie `secure` flag) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `60` | Auth token lifetime in minutes |
| `CACHE_ENABLED` | No | `True` | Enable PostgreSQL-backed cache |
| `CACHE_TTL_SECONDS` | No | `86400` | Cache TTL in seconds |
| `ANALYSIS_POLICY_VERSION` | No | `v1` | Analysis policy version for cache keys |

## Residual risks (documented)

- No application-level encryption of cache entries or uploaded files
- No progressive account lockout
- No security audit logging
- Sandbox relies on Docker container isolation; Docker escape risks remain
- See `docs/THREAT_MODEL.md` for the full threat model
