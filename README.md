# DataPilot

DataPilot is an AI-powered data-analysis application that lets non-technical users upload a CSV file, ask questions in plain English, and receive data-backed explanations, tables, and interactive charts produced by Python code executed in a restricted Docker sandbox and independently verified with DuckDB.

## MVP scope

- Upload CSV datasets (validation: size, encoding, headers, row/column limits)
- Profile datasets (column types, missing values, summaries)
- Ask natural-language questions about a dataset
- Structured planning and code generation via Gemini (server-side only)
- Sandboxed code execution (Docker: network none, non-root, read-only fs, no capabilities, resource limits, wall-clock timeout)
- Independent DuckDB verification of eligible metrics
- Trustworthy answer composition (verification status disclosed, no invented values)
- Analysis conversation and history

## Approved stack

- Frontend: React, Vite, TypeScript, Tailwind CSS, React Router, Plotly, Lucide icons
- Backend: Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic, Psycopg 3, google-genai
- Analysis: Pandas, DuckDB, NumPy
- Persistence: PostgreSQL (local, via Docker Compose)
- Execution: Docker sandbox (no network, non-root, read-only input, resource limits)
- Tests: Pytest, frontend lint/type check

## Repository structure

```
datapilot/
├── AGENTS.md
├── IMPLEMENTATION_PLAN.md
├── design.md
├── PROMPTS.md
├── README.md
├── .gitignore
├── .env.example
├── docker-compose.yml   # PostgreSQL only (db service)
│
├── frontend/            # React + Vite application
├── backend/             # FastAPI application
│   ├── app/
│   ├── alembic/
│   ├── tests/
│   └── requirements.txt
│
├── sandbox/             # Docker sandbox image and runner
├── evaluation/          # Known-answer evaluation dataset and runner
└── docs/                # Architecture, threat model, API, data model, development
```

## Prerequisites

- Python 3.12+
- Node.js (frontend)
- Docker and Docker Compose (PostgreSQL + sandbox image)

## Environment setup

1. Copy `.env.example` to `.env` and fill in real values. Never commit `.env`.
   - `APP_SECRET_KEY` is required (generate with `python -c 'import secrets; print(secrets.token_urlsafe(32))'`)
   - `GEMINI_API_KEY` is required for real AI analysis
   - `POSTGRES_*` credentials match `docker-compose.yml`

2. Start PostgreSQL:

   ```bash
   docker compose up -d db
   ```

3. Run database migrations:

   ```bash
   cd backend
   python -m alembic upgrade head
   ```

4. Backend:

   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```

   API at `http://localhost:8000`; OpenAPI docs at `http://localhost:8000/docs`.

5. Frontend:

   ```bash
   cd frontend
   npm install
   npm run dev        # http://localhost:5173
   npm run build      # production build
   npm run lint       # oxlint
   npx tsc --noEmit   # type check
   ```

6. Sandbox image:

   ```bash
   docker build -t datapilot-sandbox:latest -f sandbox/Dockerfile sandbox/
   ```

## Database

PostgreSQL runs on `localhost:5433` (localhost-only binding).

- Connect with psql:

  ```bash
  PGPASSWORD=datapilot_dev_password psql -h localhost -U datapilot -d datapilot
  ```

- Inspect logs:

  ```bash
  docker compose logs db
  ```

- Stop:

  ```bash
  docker compose down db
  ```

## Testing

Backend:

```bash
cd backend
source .venv/bin/activate
pytest
```

Frontend:

```bash
cd frontend
npm run lint
npx tsc --noEmit
```

Evaluation:

```bash
cd evaluation
python run_evaluation.py --mode mocked
```

## Security

- `.env` and secrets are ignored by Git.
- `.env.example` contains placeholders only.
- Never commit API keys, passwords, or private data.
- Generated analysis code never runs in the FastAPI process; it runs only in the restricted Docker sandbox.
- See `docs/THREAT_MODEL.md` for the threat model and residual risks.

## Documentation

- `docs/ARCHITECTURE.md` — architecture and trust boundaries
- `docs/THREAT_MODEL.md` — threat model and residual risks
- `docs/API.md` — API endpoints and response schemas
- `docs/DATA_MODEL.md` — database schema
- `docs/DEVELOPMENT.md` — development workflow
- `evaluation/README.md` — evaluation dataset and runner

## License

See LICENSE (not included in this repository snapshot).
