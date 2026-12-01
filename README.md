# DataPilot

DataPilot is an AI-powered data-analysis application that lets non-technical users upload a CSV file, ask questions in plain English, and receive data-backed explanations, tables, and interactive charts produced by Python code executed in a restricted Docker sandbox and independently verified.

## Approved stack

- Frontend: React, Vite, TypeScript, Tailwind CSS, React Router, Plotly, Lucide icons
- Backend: Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic, Psycopg 3, google-genai
- Analysis: Pandas, DuckDB, NumPy
- Persistence: PostgreSQL (local, via Docker Compose)
- Execution: Docker sandbox (no network, non-root, read-only input, resource limits)
- Tests: Pytest, frontend test tooling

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

## Local development

### Backend

1. Copy `.env.example` to `.env` and fill in real values (never commit `.env`).
2. Create and activate the virtual environment:

   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Start FastAPI:

   ```bash
   cd backend
   source .venv/bin/activate
   uvicorn app.main:app --reload --port 8000
   ```

   The API is available at `http://localhost:8000`; OpenAPI docs at `http://localhost:8000/docs`.

4. Run backend tests:

   ```bash
   cd backend
   source .venv/bin/activate
   pytest
   ```

### Frontend

1. `cd frontend && npm install`
2. `npm run dev` — starts Vite dev server at `http://localhost:5173`
3. `npm run build` — production build
4. `npm run lint` — runs oxlint

### Database (PostgreSQL via Docker Compose)

1. `docker compose up -d db`
2. `docker compose logs db` — inspect logs
3. `docker compose down db` — stop
4. Connect with `psql`: `PGPASSWORD=datapilot_dev_password psql -h localhost -U datapilot -d datapilot`

See `IMPLEMENTATION_PLAN.md` for the full product specification and milestone plan.

## Security

- `.env` and secrets are ignored by Git.
- `.env.example` contains placeholders only.
- Never commit API keys, passwords, or private data.
