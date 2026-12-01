# DataPilot — Master Implementation Plan
## Instructions for Kilo Code, OpenCode, and other AI coding agents

**Document type:** Source-of-truth implementation specification  
**Project:** DataPilot  
**Target:** Local-first, zero-cost MVP  
**Primary goal:** Build a reliable AI data-analyst agent that answers natural-language questions about CSV files by generating Python, executing it in a restricted Docker sandbox, independently verifying important results, and presenting explanations and interactive charts.

---

# 0. Instructions to the coding agent

You are an engineering agent working inside the DataPilot repository. Your job is to implement the project described in this document incrementally and safely.

## 0.1 Source of truth

1. Read this entire document before making architectural or implementation changes.
2. Treat this document as the project specification.
3. Do not silently replace the approved stack or introduce new infrastructure.
4. If an implementation detail is not specified, choose the simplest secure, maintainable option consistent with this document.
5. If a requirement is ambiguous and materially affects data correctness, security, or architecture, stop and ask the user rather than inventing a product rule.
6. Keep this document and the repository's `AGENTS.md` instructions in sync when the user approves a change.
7. Do not claim a feature is complete unless its acceptance criteria and tests pass.
8. Do not fabricate test results, accuracy figures, screenshots, deployment status, or successful API calls.

## 0.2 Required working method

For every task:

1. Inspect the existing repository before editing.
2. Read the relevant source files and tests.
3. Identify the smallest coherent implementation step.
4. State a short plan before a large change.
5. Implement the feature using existing conventions.
6. Add or update automated tests.
7. Run relevant formatters, linters, type checks, and tests.
8. Inspect the final diff for unrelated changes, secrets, unsafe behavior, and regressions.
9. Summarize files changed, commands run, test outcomes, and remaining limitations.
10. Update the project checklist only when the corresponding work is actually complete.

Do not rewrite working modules just to match personal preferences. Do not perform broad refactors during a feature task unless necessary and approved.

## 0.3 Do not

- Execute LLM-generated Python inside the FastAPI process.
- Use Python `exec`, `eval`, `compile`, or equivalent dynamic execution in the application backend for generated code.
- Give generated code access to the Docker socket, host filesystem, environment secrets, network, or application database credentials.
- Run generated code in the frontend or backend process.
- Trust a model's claim that a result is correct.
- Mark a result as verified merely because code ran successfully.
- Let the model choose arbitrary file paths, container settings, shell commands, package installations, or infrastructure operations.
- expose Gemini API keys or other secrets to the browser or sandbox.
- Store uploaded files using user-controlled paths.
- Trust a dataset ID without checking ownership on every request.
- use real sensitive personal, financial, medical, or confidential data with an API tier unless its data-handling terms have been reviewed and the user has authorized it.
- Add LangChain, LangGraph, Redis, Kubernetes, vector databases, microservices, or paid services to the MVP without explicit approval.
- commit `.env`, API keys, passwords, private datasets, generated secrets, or local database files.
- claim Docker is perfectly secure. Treat it as one layer of defense and document residual risks.

---

# 1. Product definition

## 1.1 One-sentence definition

DataPilot is an AI-powered data-analysis application that lets non-technical users upload a CSV file, ask questions in plain English, and receive data-backed explanations, tables, and interactive charts produced by Python code executed in a restricted Docker environment and independently checked where possible.

## 1.2 Product promise

**Upload your data. Ask questions. Get verified insights.**

DataPilot should make common data exploration and analysis accessible without requiring users to know Python, Pandas, SQL, or charting libraries.

## 1.3 Target users

- Small-business owners exploring sales, revenue, products, and customers.
- NGO staff analyzing surveys, donations, and programme data.
- Journalists exploring public datasets.
- Students and researchers inspecting datasets.
- Other non-technical users who need understandable analysis of tabular data.

## 1.4 MVP user journey

1. User opens DataPilot.
2. User uploads one CSV file.
3. Backend validates and profiles the file.
4. User sees dataset name, row count, column count, columns, inferred types, missing-value counts, and a preview.
5. User starts a conversation associated with that dataset.
6. User asks a natural-language question.
7. Agent inspects the schema and produces a structured analysis plan.
8. Backend validates the plan and generated code against application policy.
9. A dedicated sandbox runner executes approved code in a disposable restricted container.
10. The runner returns bounded structured output, errors, and execution metadata.
11. The verification service independently re-computes eligible important results using DuckDB or another suitable method.
12. The response composer uses actual execution results and verification status to explain the answer.
13. Frontend displays the answer, verification status, tables, and Plotly chart if applicable.
14. The user can inspect the generated code and revisit conversation history.

## 1.5 MVP scope

### Must have

- CSV upload and validation.
- One active dataset per conversation.
- Dataset preview and basic profiling.
- Natural-language questions.
- Gemini integration using structured responses.
- A controlled plan → generate → validate → execute → observe → verify → respond agent workflow.
- Python execution in a separate Docker sandbox.
- Network disabled in sandbox.
- Non-root sandbox user.
- Read-only dataset mount.
- CPU, memory, process, output, and time limits.
- Pandas analysis.
- DuckDB-based independent checks for eligible calculations.
- Plotly charts.
- PostgreSQL persistence for users, datasets metadata, conversations, messages, and analysis runs.
- Execution logs and verification status.
- Gemini-call caching where safe.
- Strict retry/attempt limit.
- Evaluation set with at least 30 questions with known answers.
- Tests and documentation.

### Explicitly out of MVP

Do not implement these unless the user asks:

- Excel, PDF, JSON, or database-source ingestion.
- Multiple datasets joined together.
- Cloud execution workers.
- Team collaboration and organization roles.
- Scheduled analysis.
- Autonomous multi-agent teams.
- LangChain or LangGraph.
- Vector search or RAG.
- Kubernetes.
- Billing and subscriptions.
- Public multi-tenant hosting.
- Notebook export and PDF report export.
- Advanced forecasting or machine-learning model training.

---

# 2. Approved technology stack

Do not change these choices without user approval.

## 2.1 Frontend

- React
- Vite
- JavaScript or TypeScript: use TypeScript for new application code unless the existing repository is already established in JavaScript.
- Tailwind CSS
- React Router
- Axios or the native Fetch API; choose one and use it consistently.
- Plotly.js with React integration.
- Lucide icons.

Responsibilities:

- Authentication screens.
- Dashboard and dataset list.
- CSV upload experience.
- Dataset preview and profile.
- Conversation interface.
- Analysis status and error states.
- Answer, table, and chart rendering.
- Code inspection panel.
- Conversation history.

The frontend must never receive the Gemini API key or execute generated Python.

## 2.2 Backend

- Python 3.12 (or another supported Python version selected and pinned during setup).
- FastAPI
- Uvicorn
- Pydantic
- SQLAlchemy 2.x
- Alembic
- Psycopg 3
- `google-genai` SDK
- Pandas
- DuckDB
- NumPy
- Plotly for chart specification generation if useful; the browser renders Plotly charts.
- `python-multipart` for uploads.
- `pydantic-settings` for configuration.
- Pytest and HTTPX for tests.

Responsibilities:

- Authentication and authorization.
- Upload validation and safe storage.
- Dataset profiling.
- Agent orchestration.
- Gemini requests.
- Code and plan validation.
- Sandbox job creation and result handling.
- Independent verification.
- Response composition.
- Database access and persistence.
- Rate limits, caching, and audit logs.

## 2.3 Database

- PostgreSQL, run locally with Docker Compose.
- SQLAlchemy for ORM/database access.
- Alembic for schema migrations.

Do not store CSV contents in PostgreSQL for the MVP. Store files in a private local data directory and store metadata and server-generated storage keys in PostgreSQL.

## 2.4 Data analysis

- Pandas for data manipulation and generated analysis.
- DuckDB for SQL analytics and independent verification.
- NumPy for numerical operations where needed.

DuckDB is an analytical engine, not a replacement for PostgreSQL. PostgreSQL stores application state; DuckDB analyses the selected dataset.

## 2.5 AI

- Gemini API through Google AI Studio.
- Model name must be configurable through environment variables.
- Use the current supported model identifier selected by the developer; do not hard-code an assumed model name throughout the codebase.
- Use structured output / JSON schema where supported.
- Keep prompts versioned in source control.
- Cache only when the cache key fully represents the relevant dataset, schema, question, analysis policy, and prompt/model version.
- Apply timeouts, bounded retries, and exponential backoff.
- Handle quota exhaustion and provider errors without pretending the analysis succeeded.

## 2.6 Sandbox

- Docker Engine / Docker Desktop.
- A dedicated sandbox image, separate from the FastAPI image.
- No network.
- Non-root user.
- Read-only root filesystem where practical.
- Read-only input data mount.
- Separate bounded writable temporary/output directory if required.
- CPU, memory, PID, file-size, execution-time, and output-size limits.
- Drop Linux capabilities.
- `no-new-privileges`.
- Seccomp profile and AppArmor/SELinux where available.
- No Docker socket mount.
- No host secrets or application credentials.
- Disposable container per execution.

Docker restrictions reduce risk but do not make arbitrary code execution risk-free. Keep the sandbox on a machine/environment that contains no sensitive host data.

## 2.7 Development tools

- VS Code or another editor.
- Git and GitHub.
- Docker Desktop.
- Postman or Bruno for API testing.
- DBeaver or pgAdmin for PostgreSQL inspection.
- Jupyter locally for exploring evaluation datasets (not as the production execution environment).
- GitHub Actions for CI, within free-tier limits.

---

# 3. High-level architecture

```text
┌───────────────────────────────────────────────────────────────┐
│                         React + Vite                          │
│ Dashboard | Upload | Dataset Preview | Chat | Results | Charts│
└──────────────────────────────┬────────────────────────────────┘
                               │ HTTPS / REST
                               ▼
┌───────────────────────────────────────────────────────────────┐
│                         FastAPI API                            │
│ Auth | Dataset API | Conversation API | Analysis API          │
│ Ownership checks | Validation | Rate limits | Persistence      │
└───────────────┬──────────────────────────────┬────────────────┘
                │                              │
                ▼                              ▼
┌──────────────────────────────┐   ┌────────────────────────────┐
│       PostgreSQL             │   │      Private file storage  │
│ Users, datasets metadata,    │   │ Uploaded CSV files         │
│ conversations, messages,    │   │ Not public / not web-root  │
│ runs, logs, verification     │   └────────────────────────────┘
└──────────────────────────────┘
                │
                ▼
┌───────────────────────────────────────────────────────────────┐
│                    Agent Orchestrator                          │
│ Inspect → Plan → Generate → Validate → Execute → Observe      │
│                    → Verify → Compose                           │
└───────────────┬──────────────────────────────┬────────────────┘
                │                              │
                ▼                              ▼
┌──────────────────────────────┐   ┌────────────────────────────┐
│        Gemini API            │   │       Sandbox Manager      │
│ Planning, code generation,   │   │ Creates bounded job       │
│ result explanation           │   │ and validates job result  │
└──────────────────────────────┘   └──────────────┬─────────────┘
                                                  │
                                                  ▼
                                   ┌────────────────────────────┐
                                   │ Disposable Docker sandbox │
                                   │ Python + Pandas + DuckDB   │
                                   │ No network; restricted FS  │
                                   │ Resource and time limits   │
                                   └──────────────┬─────────────┘
                                                  │
                                                  ▼
                                   ┌────────────────────────────┐
                                   │ Execution result           │
                                   │ Bounded JSON + table data  │
                                   │ Chart specification        │
                                   │ stdout/stderr/status       │
                                   └──────────────┬─────────────┘
                                                  │
                                                  ▼
                                   ┌────────────────────────────┐
                                   │ Verification service       │
                                   │ Independent DuckDB query   │
                                   │ Compare + classify status  │
                                   └────────────────────────────┘
```

## 3.1 Trust boundaries

There are four important trust zones:

1. **Browser:** user-controlled input; never trusted for authorization.
2. **Application backend:** trusted application code, but all uploaded files and model output remain untrusted data.
3. **Gemini provider:** external service; only send data the user has authorized and that is permitted by applicable provider terms.
4. **Sandbox:** hostile-code boundary; assume generated code may be malicious or defective.

The backend is the policy enforcement point. The model is not allowed to grant itself permissions.

---

# 4. Repository structure

Use a monorepo:

```text
datapilot/
├── AGENTS.md
├── IMPLEMENTATION_PLAN.md
├── README.md
├── .gitignore
├── .env.example
├── docker-compose.yml
│
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── app/
│       ├── assets/
│       ├── components/
│       │   ├── layout/
│       │   ├── common/
│       │   ├── datasets/
│       │   ├── chat/
│       │   ├── analysis/
│       │   └── charts/
│       ├── pages/
│       ├── hooks/
│       ├── services/
│       ├── types/
│       ├── utils/
│       └── main.tsx
│
├── backend/
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── dependencies.py
│   │   │   └── routes/
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   ├── logging.py
│   │   │   └── exceptions.py
│   │   ├── database/
│   │   │   ├── base.py
│   │   │   ├── session.py
│   │   │   └── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   │   ├── auth/
│   │   │   ├── datasets/
│   │   │   ├── analysis/
│   │   │   ├── ai/
│   │   │   ├── sandbox/
│   │   │   ├── verification/
│   │   │   └── charts/
│   │   ├── orchestrator/
│   │   └── utils/
│   └── tests/
│       ├── unit/
│       ├── integration/
│       └── security/
│
├── sandbox/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── runner.py
│   ├── input_contract.py
│   └── output_contract.py
│
├── evaluation/
│   ├── README.md
│   ├── datasets/
│   ├── cases/
│   ├── run_evaluation.py
│   └── results/
│
└── docs/
    ├── ARCHITECTURE.md
    ├── THREAT_MODEL.md
    ├── API.md
    ├── DATA_MODEL.md
    └── DEVELOPMENT.md
```

The agent may refine this structure if there is a concrete maintainability reason, but must preserve the separation between frontend, backend, sandbox, and evaluation.

---

# 5. Configuration and environment

Create `.env.example` with placeholders only:

```dotenv
APP_ENV=development
APP_NAME=DataPilot
APP_SECRET_KEY=replace-with-a-long-random-secret
DATABASE_URL=postgresql+psycopg://datapilot:datapilot_dev_password@localhost:5432/datapilot

GEMINI_API_KEY=
GEMINI_MODEL=
GEMINI_TIMEOUT_SECONDS=45
GEMINI_MAX_RETRIES=2

UPLOAD_DIR=./data/uploads
MAX_UPLOAD_SIZE_MB=25
MAX_CSV_ROWS=500000
MAX_CSV_COLUMNS=200

SANDBOX_IMAGE=datapilot-sandbox:latest
SANDBOX_TIMEOUT_SECONDS=20
SANDBOX_MEMORY_LIMIT=512m
SANDBOX_CPU_LIMIT=1.0
SANDBOX_PIDS_LIMIT=64
SANDBOX_OUTPUT_LIMIT_BYTES=1048576

MAX_AGENT_ATTEMPTS=3
MAX_CONCURRENT_SANDBOX_JOBS=1
```

These values are initial development defaults, not universal safe limits. Make them configurable and validate them at startup.

Rules:

- `.env` must be ignored by Git.
- `.env.example` must never contain real credentials.
- Fail fast with a clear configuration error when required settings are missing.
- Never log secret values.
- Use a generated strong secret outside source control.
- Do not expose sandbox configuration controls to the model.

---

# 6. Data model

Use SQLAlchemy models and Alembic migrations. Use UUID primary keys unless the existing project has a consistent alternative.

## 6.1 `users`

Fields:

- `id`
- `email` (unique, normalized)
- `password_hash`
- `is_active`
- `created_at`
- `updated_at`

Password requirements:

- Use a maintained password hashing library with an appropriate password hashing algorithm.
- Never store plaintext passwords.
- Use secure, HTTP-only, SameSite cookies or a carefully implemented token approach.
- Do not store authentication secrets in localStorage if avoidable.
- Add rate limiting to authentication endpoints.

## 6.2 `datasets`

Fields:

- `id`
- `user_id` foreign key
- `name`
- `storage_key` (server-generated; never a user-controlled path)
- `original_filename`
- `content_type`
- `file_size_bytes`
- `sha256`
- `row_count`
- `column_count`
- `schema_json`
- `profile_json`
- `status`
- `created_at`
- `deleted_at` nullable

The physical path must be resolved from a trusted storage root plus a generated storage key. Prevent path traversal and symlink attacks.

## 6.3 `conversations`

Fields:

- `id`
- `user_id`
- `dataset_id`
- `title`
- `created_at`
- `updated_at`

For MVP, a conversation belongs to one dataset.

## 6.4 `messages`

Fields:

- `id`
- `conversation_id`
- `role` (`user`, `assistant`, or approved internal role)
- `content`
- `metadata_json`
- `created_at`

Do not store secrets or full sensitive dataset contents in messages.

## 6.5 `analysis_runs`

Fields:

- `id`
- `conversation_id`
- `user_message_id`
- `status`
- `question`
- `plan_json`
- `attempt_count`
- `model_name`
- `prompt_version`
- `final_answer`
- `verification_status`
- `started_at`
- `completed_at`
- `duration_ms`
- `error_code`
- `error_message` (sanitized)

Suggested statuses:

- `queued`
- `planning`
- `generating`
- `validating`
- `executing`
- `verifying`
- `completed`
- `needs_clarification`
- `failed`
- `blocked`

## 6.6 `execution_logs`

Fields:

- `id`
- `analysis_run_id`
- `attempt_number`
- `code_hash`
- `generated_code`
- `stdout`
- `stderr`
- `exit_code`
- `execution_status`
- `duration_ms`
- `created_at`

Keep outputs bounded. Consider whether full generated code and output need retention; provide deletion/retention behavior.

## 6.7 `verification_results`

Fields:

- `id`
- `analysis_run_id`
- `metric_name`
- `primary_method`
- `independent_method`
- `primary_value_json`
- `independent_value_json`
- `comparison_status`
- `tolerance_json`
- `explanation`
- `created_at`

Possible statuses:

- `verified`
- `mismatch`
- `not_applicable`
- `unverified`
- `verification_error`

## 6.8 Cache

A cache may be implemented in PostgreSQL for MVP.

Cache key must include at least:

- User/dataset scope.
- Dataset content hash or immutable dataset version.
- Normalized question.
- Relevant conversation context if used.
- Schema/profile version.
- Prompt version.
- Model identifier.
- Analysis policy version.

Never return a cached result across different user or dataset scopes. Do not cache transient failures, unsafe-code decisions, or ambiguous requests as successful answers.

---

# 7. API design

Use `/api/v1` prefix. Keep route handlers thin; business logic belongs in services.

## 7.1 Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/auth/register` | Create account |
| POST | `/api/v1/auth/login` | Authenticate |
| POST | `/api/v1/auth/logout` | End session |
| GET | `/api/v1/auth/me` | Current user |

## 7.2 Datasets

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/datasets` | Upload CSV |
| GET | `/api/v1/datasets` | List current user's datasets |
| GET | `/api/v1/datasets/{dataset_id}` | Dataset details |
| GET | `/api/v1/datasets/{dataset_id}/preview` | Paginated preview |
| GET | `/api/v1/datasets/{dataset_id}/profile` | Dataset profile |
| DELETE | `/api/v1/datasets/{dataset_id}` | Delete owned dataset |

## 7.3 Conversations

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/conversations` | Create conversation |
| GET | `/api/v1/conversations` | List conversations |
| GET | `/api/v1/conversations/{conversation_id}` | Get conversation |
| DELETE | `/api/v1/conversations/{conversation_id}` | Delete conversation |

## 7.4 Analysis

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/conversations/{conversation_id}/messages` | Ask a question |
| GET | `/api/v1/analysis/{run_id}` | Get run status/result |
| GET | `/api/v1/analysis/{run_id}/code` | Get permitted generated code |
| GET | `/api/v1/analysis/{run_id}/verification` | Get verification detail |

The first implementation may process a request synchronously for simplicity. If analysis duration makes that unsuitable, return a run ID and use polling. Do not add a queue service unless necessary for the local MVP.

## 7.5 Health

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Application health |
| GET | `/api/v1/ready` | Database/config readiness |

Health endpoints must not disclose secrets, file paths, or internal infrastructure details.

## 7.6 API rules

- Validate all request bodies with Pydantic.
- Return consistent error response shapes.
- Use appropriate HTTP status codes.
- Enforce authentication and ownership checks server-side.
- Paginate list and preview endpoints.
- Limit upload size and request body size.
- Do not return raw stack traces to users.
- Add request IDs for tracing.
- Document endpoints with FastAPI OpenAPI.
- Do not expose arbitrary file paths in API responses.

---

# 8. CSV upload and dataset profiling

Implement this before the AI agent.

## 8.1 Upload validation

Accept CSV only for MVP.

Check:

- File extension as an initial check, not the sole check.
- File content and parseability.
- Maximum byte size.
- Encoding (support UTF-8; handle UTF-8 BOM; return a clear error for unsupported encoding).
- Delimiter detection only if reliable; otherwise require standard comma-separated CSV.
- Maximum row and column limits.
- Empty file.
- Empty header names.
- Duplicate header names.
- Malformed rows.
- Unsupported or ambiguous data.
- CSV formula injection risk when later exporting; sanitize exports if added.

Do not trust the original filename. Generate an internal UUID storage key. Keep uploaded files outside the web-served frontend directory.

## 8.2 Profiling

Use Pandas to produce:

- Row count.
- Column count.
- Column names.
- Inferred data types.
- Null/missing count per column.
- Missing percentage per column.
- Duplicate row count.
- Example values (bounded and sanitized).
- Basic numeric summary: count, mean, std, min, quartiles, max.
- Basic categorical summary: distinct count and common values, bounded.
- Date inference only when reasonably confident.

Do not assume a column called `date` is a valid date without parsing checks. Preserve the original data and report inference uncertainty.

## 8.3 Preview

- Return a bounded page of rows.
- Never load an unlimited dataset into the browser.
- Escape displayed cell content.
- Do not render untrusted HTML from CSV cells.
- Support pagination or a bounded first-page preview.

## 8.4 Acceptance criteria

- Valid CSV uploads successfully.
- Invalid and oversized files fail with understandable messages.
- Uploaded file gets a server-generated storage key.
- Dataset metadata and profile are persisted.
- Preview is paginated and bounded.
- One user cannot read or delete another user's dataset.
- Unit and API tests cover validation and ownership.

---

# 9. AI agent design

This is the central feature. Build a controlled orchestrator, not an unrestricted autonomous agent.

## 9.1 Agent stages

1. `INSPECT`: obtain the dataset schema/profile and conversation context.
2. `PLAN`: ask Gemini for a structured analysis plan.
3. `GENERATE`: ask Gemini to produce code conforming to a strict contract.
4. `VALIDATE`: validate request, plan, code size, permitted libraries, and policy.
5. `EXECUTE`: submit a job to the sandbox manager.
6. `OBSERVE`: parse bounded structured output and execution status.
7. `VERIFY`: independently recompute eligible important metrics.
8. `RESPOND`: compose an answer based only on actual output and verification evidence.
9. `FINISH`: persist results and return them to the frontend.

The orchestrator controls transitions. The model may propose analysis but cannot invoke arbitrary infrastructure actions.

## 9.2 Structured model output

Use Pydantic models to validate Gemini responses.

Example planning response:

```json
{
  "intent": "aggregate",
  "understood_question": "Find the five products with the highest total revenue",
  "assumptions": [],
  "required_columns": ["product", "revenue"],
  "steps": [
    "Group rows by product",
    "Sum revenue for each product",
    "Sort totals descending",
    "Return the first five"
  ],
  "needs_clarification": false,
  "clarifying_question": null
}
```

Example code-generation response:

```json
{
  "explanation": "Aggregate revenue by product and return the five largest totals.",
  "code": "result = ...",
  "result_description": "A table with product and total_revenue columns",
  "chart_request": {
    "requested": true,
    "chart_type": "bar",
    "x_column": "product",
    "y_column": "total_revenue",
    "title": "Top five products by revenue"
  },
  "verification_request": {
    "requested": true,
    "metrics": ["total_revenue_by_product"]
  }
}
```

The examples are illustrative. Implement strict schemas and reject missing, extra, or invalid fields according to the chosen schema policy.

## 9.3 Clarification

Ask one concise clarification question when the user request cannot be interpreted safely or correctly.

Examples:

- “Do you mean total revenue or average revenue?”
- “Which date column should I use?”
- “Should cancelled transactions be included?”

Do not ask for clarification if the intent is clear enough and assumptions can be safely stated.

For MVP, clarification can be a structured `needs_clarification` result. Persist it and allow the user to reply.

## 9.4 Code contract

The generated code must follow a documented execution contract.

Initial contract:

- The sandbox runner loads the dataset into a DataFrame named `df`.
- Generated code receives only the DataFrame and approved helper functions.
- Generated code must place its final result in an approved result variable or call an approved output helper.
- Generated code must not write arbitrary files.
- Generated code must not use subprocesses, sockets, network libraries, or system APIs.
- Generated code must not install packages.
- Generated code must not access environment variables.
- Generated code must not inspect host/container internals.
- Output must be JSON-compatible and bounded.

Do not rely only on searching source text for banned words. AST checks can reject known dangerous constructs, but AST validation is not a security boundary. The real security boundary is the restricted container and its runtime policy.

For stronger control, prefer a small approved set of operations/helpers or a restricted analysis DSL over arbitrary Python as the system matures. The MVP may execute generated Python only inside the disposable sandbox with the restrictions defined in Section 10.

## 9.5 Attempt limits

- Maximum attempts per user question: configurable, initial default 3.
- A retry may be used for a correctable execution error.
- Do not retry an unsafe-code rejection by weakening security.
- Do not retry indefinitely.
- Record each attempt.
- Stop and report failure when the limit is reached.
- Apply API quota and request timeouts.

## 9.6 Response composition

The final response must be grounded in execution output.

The response composer should receive:

- Original question.
- Dataset schema summary.
- Approved plan.
- Actual sandbox result.
- Verification result and status.
- Any limitations or assumptions.

The model must not invent missing values, totals, rows, chart data, or verification success.

If execution failed, say analysis failed. If verification mismatched, disclose the mismatch and do not present the result as verified. If verification was not applicable, say so.

---

# 10. Docker sandbox security specification

This is a critical security area. Implement and test it before enabling Gemini-generated code execution.

## 10.1 Separation

- FastAPI runs in the application container/process.
- Sandbox runner is a separate service/module that creates disposable execution containers.
- Generated code never runs in the API process.
- The sandbox image is separate from the backend image.
- Do not mount the Docker daemon socket into the sandbox.
- Only the trusted sandbox manager may communicate with Docker.

## 10.2 Container configuration

At minimum, enforce:

- Network mode: `none`.
- Non-root user.
- Read-only root filesystem.
- Read-only dataset input mount.
- Dedicated bounded writable temp/output mount if needed.
- Memory limit.
- CPU quota/limit.
- PID limit.
- Wall-clock timeout enforced by the host-side manager.
- Bounded stdout/stderr.
- Bounded output files.
- Drop all Linux capabilities, adding none unless required and reviewed.
- `no-new-privileges`.
- Seccomp profile.
- AppArmor/SELinux profile when available.
- No privileged mode.
- No host PID, IPC, or network namespace.
- No host directory mounts other than the specific input/output directories.
- No environment secrets.
- No package installation or runtime package download.
- Automatic container removal after completion or failure.

Use Docker SDK or a carefully controlled Docker CLI wrapper from the trusted sandbox manager. Never let the model supply Docker options.

## 10.3 Dataset mount

- Resolve the dataset from the authenticated user's owned dataset record.
- Copy or stage the selected file into a job-specific input directory.
- Mount that exact file/directory read-only.
- Give the sandbox a fixed path such as `/input/data.csv`.
- Do not expose the original host storage root.
- Do not use a user-supplied path.

## 10.4 Output contract

The sandbox should return a bounded JSON document containing:

- `status`
- `stdout`
- `stderr`
- `exit_code`
- `duration_ms`
- `result`
- `chart_spec` (optional)
- `truncated` indicator

Validate the returned JSON in the trusted backend. Reject invalid JSON, unexpected keys, oversized fields, unsupported chart types, or malformed data.

## 10.5 Timeout and cleanup

- Enforce a wall-clock timeout outside the container.
- Kill timed-out containers.
- Always remove the container in a `finally`-style cleanup path.
- Clean temporary files after execution.
- Record sanitized failure details.
- Ensure cleanup occurs after success, exception, cancellation, and timeout.

## 10.6 Security tests

Test that sandbox code cannot:

- Access the network.
- Read environment secrets.
- Read arbitrary host files.
- Write to the mounted input.
- Access another dataset.
- Access Docker socket.
- Spawn unlimited processes.
- Consume unlimited memory/CPU.
- Produce unlimited output.
- Run beyond timeout.

Test both policy rejection and actual container restrictions. A test that only checks an AST rule is not sufficient.

Document residual risks: container escape vulnerabilities, host kernel risk, Docker daemon trust, denial of service, malicious data files, and dependency vulnerabilities. For higher assurance, use a dedicated VM or stronger sandbox technology in a later version.

---

# 11. Verification system

Verification is a first-class product feature, not a cosmetic badge.

## 11.1 Verification principle

The primary calculation and verification calculation should be independently expressed where possible. Two identical copies of the same buggy logic are not independent verification.

## 11.2 Initial supported verification

Implement verification for common deterministic operations:

- Sum.
- Count.
- Mean.
- Minimum and maximum.
- Grouped sums/counts/means.
- Top-N after a defined aggregation.
- Null counts.
- Duplicate row counts.

Use DuckDB SQL to independently compute these from the same immutable dataset.

## 11.3 Comparison

- Define numeric tolerance rules.
- Handle floating-point values explicitly.
- Handle nulls and NaN consistently.
- Normalize ordering before comparing tables.
- Compare schema and column names.
- Record both methods and their results.
- Do not compare rounded display strings; compare underlying values.

## 11.4 Verification states

- `verified`: eligible independent result matches within declared tolerance.
- `mismatch`: independent result differs.
- `unverified`: eligible verification could not be completed.
- `not_applicable`: operation does not have a supported independent check.
- `verification_error`: verification process itself failed.

Never turn `unverified`, `mismatch`, or `verification_error` into `verified`.

## 11.5 User display

Use plain language:

- “Verified: the independent calculation matched.”
- “Not verified: an independent calculation was unavailable.”
- “Results differ: the two calculation methods returned different values. This answer has not been verified.”

Do not use “100% accurate” or “guaranteed correct”.

---

# 12. Visualization system

Use Plotly in the frontend.

## 12.1 Supported MVP chart types

- Bar.
- Line.
- Scatter.
- Histogram.
- Pie (only when appropriate).
- Box plot if straightforward.

## 12.2 Chart generation

The sandbox should return data and a constrained chart specification, not arbitrary JavaScript or HTML.

Example:

```json
{
  "type": "bar",
  "title": "Revenue by product",
  "x": ["Product A", "Product B"],
  "y": [1200, 950],
  "x_label": "Product",
  "y_label": "Revenue"
}
```

Validate chart type, data lengths, point count, labels, and output size before sending to the frontend.

Frontend constructs a Plotly figure from approved fields. Never execute model-generated HTML or JavaScript.

## 12.3 Chart behavior

- Responsive sizing.
- Clear title and axis labels.
- Tooltips.
- Legend when needed.
- Empty-state handling.
- Error state when chart data is invalid.
- Bounded point count for browser performance.
- Do not create a chart if the data/question does not justify one.

---

# 13. Frontend requirements

Build a clean, professional, responsive SaaS interface. Prioritize usability and clarity over decorative effects.

## 13.1 Main screens

1. Login / registration.
2. Dashboard.
3. Upload dataset.
4. Dataset details / preview.
5. Analysis workspace.
6. Conversation history.
7. Settings / account (minimal MVP).

## 13.2 Dashboard

Display:

- Welcome/header area.
- Upload CSV primary action.
- Recent datasets.
- Dataset row/column counts.
- Recent analysis sessions.
- Helpful empty state for first-time users.

## 13.3 Upload experience

- Drag-and-drop and file picker.
- Accepted format and size guidance.
- Upload progress.
- Validation errors.
- Success state.
- Dataset profile summary after upload.

## 13.4 Analysis workspace

Suggested layout:

- Dataset name and profile summary.
- Main conversation panel.
- User and assistant messages.
- Analysis progress state.
- Result cards/tables.
- Plotly visualization.
- Expandable generated-code panel.
- Verification status.
- Error and retry states.

## 13.5 Chat states

Support:

- Idle.
- Sending.
- Planning.
- Executing.
- Verifying.
- Completed.
- Needs clarification.
- Failed.
- Blocked.

Do not show a successful answer while a run is still executing.

## 13.6 Accessibility and usability

- Keyboard-accessible controls.
- Visible focus states.
- Proper labels.
- Responsive layouts.
- Readable table overflow behavior.
- Clear error text.
- No color-only communication of verification status.

---

# 14. Security, privacy, and reliability

Implement the following safeguards:

## 14.1 Authentication and authorization

- Password hashing.
- Session/token security.
- Authentication on protected routes.
- Ownership check for every dataset, conversation, and analysis resource.
- Rate limits on login, upload, and AI analysis.
- Avoid user enumeration in authentication errors.

## 14.2 File safety

- File size limits.
- CSV-only MVP.
- Server-generated storage keys.
- Safe path resolution.
- Private storage outside static web roots.
- Do not parse uploaded files in a privileged process if avoidable.
- Do not trust CSV cell values as HTML.
- Delete file data when dataset is deleted, subject to documented cleanup behavior.

## 14.3 Prompt injection and untrusted data

CSV cells can contain text that looks like instructions. Treat all dataset contents as data, never as system instructions.

- Clearly delimit user question, schema, and sample values in prompts.
- Do not include unnecessary full dataset rows in model prompts.
- Do not allow dataset content to override system policy.
- Do not allow the model to choose tools or permissions beyond the fixed orchestrator contract.
- Treat model output as untrusted and validate it.

## 14.4 Logging

- Use structured logs.
- Include request/run IDs.
- Do not log API keys, passwords, session cookies, or unnecessary raw dataset values.
- Sanitize exception messages.
- Set retention rules for execution logs.

## 14.5 API provider considerations

- Check the current Gemini free-tier quotas and terms before development and again before demonstration.
- Free-tier quotas can change.
- Handle 429/quota errors gracefully.
- Do not promise unlimited free usage.
- Do not submit sensitive data without explicit authorization and appropriate provider terms.

---

# 15. Evaluation benchmark

The MVP must include at least 30 questions with known expected results. Target 30–50 cases.

## 15.1 Dataset choice

Use public, synthetic, or developer-owned datasets with clear licensing and known expected answers.

Include multiple data types:

- Numeric.
- Categorical.
- Date/time.
- Missing values.
- Duplicate rows.
- Mixed formats.
- Small and moderately sized CSVs.

## 15.2 Question categories

- Basic aggregation.
- Filtering.
- Sorting and top-N.
- Grouped calculations.
- Date grouping.
- Missing-value analysis.
- Duplicate detection.
- Descriptive statistics.
- Visualization request.
- Ambiguous request.
- Invalid column.
- Unsupported analysis.

## 15.3 Evaluation case format

Use a versioned JSON or JSONL format:

```json
{
  "case_id": "sales_001",
  "dataset": "sales_sample.csv",
  "question": "What is the total revenue?",
  "expected": {
    "metric": "total_revenue",
    "value": 125430.0
  },
  "tolerance": {
    "absolute": 0.0001,
    "relative": 0.000001
  },
  "category": "aggregation"
}
```

Values above are illustrative. Calculate real expected values from the committed test dataset and independently validate them.

## 15.4 Metrics

Report:

- Total cases.
- Correct answers.
- Incorrect answers.
- Unanswered/failed cases.
- Answer accuracy.
- Execution success rate.
- Verification coverage.
- Verification mismatch rate.
- Unsafe test attempts blocked.
- Average and median execution time.
- Average Gemini calls per question.
- Quota failures.

Define each metric precisely. For example, answer accuracy denominator should be documented and failed cases should not be silently removed.

## 15.5 Unsafe-code evaluation

Create a separate security test suite with harmless test payloads representing prohibited behavior:

- Attempt network access.
- Attempt reading environment variables.
- Attempt reading host files.
- Attempt writing to input.
- Attempt subprocess/process abuse.
- Attempt excessive output.
- Attempt long-running computation.
- Attempt excessive memory allocation.

Use a disposable local environment. Do not create destructive tests against the host machine.

---

# 16. Testing strategy

## 16.1 Backend unit tests

Test:

- CSV validation.
- Schema inference.
- Dataset profiling.
- Ownership policies.
- Pydantic model validation.
- Prompt construction and response parsing.
- Code policy checks.
- Verification comparisons.
- Chart specification validation.
- Cache key isolation.

## 16.2 Backend integration tests

Test:

- Registration/login.
- Upload and dataset persistence.
- Dataset preview.
- Conversation creation.
- Analysis lifecycle with mocked Gemini.
- Sandbox manager with controlled test runner.
- Verification persistence.
- Dataset deletion and cleanup.

## 16.3 Sandbox security tests

Run actual containers and verify network, filesystem, privilege, resource, timeout, and cleanup restrictions. Do not rely solely on mocks for security tests.

## 16.4 Frontend tests

Test:

- Upload validation feedback.
- Dataset preview rendering.
- Chat send and loading states.
- Clarification state.
- Analysis result rendering.
- Verification badges/status text.
- Chart rendering and invalid chart fallback.
- API error states.

## 16.5 CI

GitHub Actions should run:

- Backend formatting/linting.
- Backend unit tests.
- Frontend lint/build/tests.
- Type checking if TypeScript is used.
- Dependency/security checks where practical.

Sandbox integration tests may need a Docker-enabled CI runner; if not available in the free environment, document and run them locally rather than pretending they ran in CI.

---

# 17. Development milestones and order

The target plan is three weeks, December 1–21, 2026. Treat dates as targets, not permission to skip security or correctness requirements. If delayed, cut optional UI polish or advanced features before cutting sandbox isolation, verification, or evaluation.

## Milestone 0 — Repository and project setup

Tasks:

- Inspect repository and machine environment.
- Initialize Git repository if needed.
- Create frontend and backend applications.
- Add `.gitignore`, `.env.example`, README.
- Add Docker Compose for PostgreSQL.
- Configure local development commands.
- Add basic CI.

Acceptance:

- Frontend starts.
- FastAPI starts.
- PostgreSQL starts.
- Backend can connect to PostgreSQL.
- No secrets are committed.
- Setup instructions work on a clean checkout.

## Milestone 1 — Database and CSV upload

Tasks:

- Configure SQLAlchemy and Alembic.
- Implement user and dataset models.
- Implement authentication baseline.
- Implement CSV upload validation.
- Implement private file storage.
- Implement profiling and preview endpoints.
- Add ownership checks.

Acceptance:

- Valid CSV can be uploaded and profiled.
- Invalid files are rejected.
- Dataset metadata persists.
- User A cannot access User B's dataset.
- Tests pass.

## Milestone 2 — Frontend foundation

Tasks:

- Build application shell and navigation.
- Build login/register screens.
- Build dashboard.
- Build upload UI.
- Build dataset preview.
- Connect API services.
- Add loading, error, and empty states.

Acceptance:

- User can log in.
- User can upload a CSV.
- User can view profile and preview.
- UI handles errors and loading states.

## Milestone 3 — Gemini integration and agent planning

Tasks:

- Add Gemini configuration.
- Add provider client abstraction.
- Add versioned system prompts.
- Add structured Pydantic response schemas.
- Implement schema-aware planning.
- Implement clarification state.
- Add provider timeout, quota handling, and retry limits.
- Add mocked tests.

Acceptance:

- A question produces a validated plan.
- Invalid model output is rejected safely.
- Ambiguous questions can request clarification.
- API keys remain backend-only.
- Provider errors are surfaced honestly.

## Milestone 4 — Sandbox runner

Tasks:

- Build separate sandbox Docker image.
- Pin required dependencies.
- Implement trusted sandbox manager.
- Implement fixed input/output contract.
- Apply restrictions from Section 10.
- Implement timeout and cleanup.
- Add actual security tests.

Acceptance:

- Generated code runs only inside the isolated container.
- Network is unavailable.
- Input data is read-only.
- No application secrets are exposed.
- Resource and output limits are enforced.
- Containers are cleaned up on all paths.
- Security tests pass.

Do not integrate unrestricted model-generated code before this milestone is complete.

## Milestone 5 — Agent execution loop

Tasks:

- Implement code generation stage.
- Validate structured response.
- Apply code policy checks.
- Submit sandbox job.
- Parse bounded output.
- Record execution logs.
- Implement maximum attempt count.
- Handle timeout, error, blocked, and success states.

Acceptance:

- A supported analysis question executes end-to-end.
- Execution failures do not become successful answers.
- Retries are bounded.
- Each attempt is recorded.
- No generated code runs in FastAPI.

## Milestone 6 — Verification and charting

Tasks:

- Implement supported DuckDB verification operations.
- Implement numeric/table comparison.
- Persist verification result.
- Implement verification status in API.
- Implement chart-spec validation.
- Render Plotly charts in React.
- Add code inspection panel.

Acceptance:

- Supported calculation is independently recomputed.
- Matching values receive `verified`.
- Mismatches are disclosed.
- Unsupported checks are `not_applicable` or `unverified`.
- Charts use validated actual result data.

## Milestone 7 — Evaluation and hardening

Tasks:

- Build 30–50 known-answer questions.
- Build evaluation runner.
- Add unsafe execution tests.
- Measure metrics.
- Fix correctness and security issues.
- Add caching.
- Test cleanup and deletion.
- Review logs for sensitive data.

Acceptance:

- Evaluation can be reproduced.
- Report includes failures.
- Security suite results are documented.
- Cache does not leak across users/datasets.
- Known limitations are documented.

## Milestone 8 — Final delivery

Tasks:

- Complete README.
- Complete architecture diagram.
- Complete threat model.
- Complete API documentation.
- Add screenshots.
- Record demo.
- Verify setup from clean checkout.
- Review Git history and repository secrets.

Acceptance:

- A new developer can run the project using README instructions.
- Demo shows upload, question, generated code, sandbox execution, verification, and chart.
- Evaluation report contains real results.
- No secrets or private datasets are committed.

---

# 18. Definition of done

A feature is complete only when:

1. Implementation is present and integrated.
2. Relevant unit/integration tests exist.
3. Tests pass locally or failures are explicitly documented.
4. Inputs are validated.
5. Authorization and ownership are enforced where relevant.
6. Errors are handled without leaking secrets or stack traces.
7. No unrelated files are changed.
8. Documentation is updated.
9. The feature works with the documented local setup.

The MVP is complete only when all must-have scope in Section 1.5 is implemented and the final delivery acceptance criteria in Milestone 8 are met.

---

# 19. Recommended implementation task sequence

The coding agent should work in small tasks in this order:

1. Inspect repository and report current state.
2. Propose exact initial file structure.
3. Initialize backend project and dependency management.
4. Initialize frontend project and dependency management.
5. Add PostgreSQL Compose service.
6. Add backend settings and health endpoints.
7. Add SQLAlchemy session and Alembic.
8. Add user/dataset models and migrations.
9. Add authentication and tests.
10. Add CSV upload, validation, and storage.
11. Add profiling and preview.
12. Build dashboard/upload/preview frontend.
13. Add Gemini provider client and mockable interface.
14. Add structured planning schema and tests.
15. Add sandbox image and isolated runner.
16. Complete sandbox security tests.
17. Add code generation and policy validation.
18. Add bounded agent orchestrator.
19. Add execution logs and analysis persistence.
20. Add DuckDB verification.
21. Add response composition.
22. Add Plotly chart contracts and frontend.
23. Add conversation history.
24. Add cache and quota handling.
25. Build benchmark and evaluation report.
26. Complete documentation and demo.

Do not attempt all 26 tasks in one coding-agent prompt. Complete one coherent task or milestone at a time.

---

# 20. Agent handoff prompt

Use this prompt when starting a new Kilo Code or OpenCode session:

> You are working on DataPilot. First read `AGENTS.md` and `IMPLEMENTATION_PLAN.md` completely. Inspect the current repository and identify the current milestone and incomplete tasks. Do not start coding until you have summarized the existing state and proposed the smallest next implementation task. Follow the approved architecture and security requirements. Do not change the stack or add out-of-scope infrastructure without asking. Implement one coherent task at a time, add tests, run relevant checks, inspect your diff, and report exactly what passed and what remains. Never execute generated Python in the FastAPI process. Never weaken sandbox restrictions to make a test pass. Do not claim completion without evidence.

---

# 21. First task prompt

The first prompt should establish the project foundation only:

> Read `AGENTS.md` and `IMPLEMENTATION_PLAN.md`. Inspect the current repository and local development environment. Implement Milestone 0 only: repository structure, React + Vite frontend scaffold, FastAPI backend scaffold, PostgreSQL Docker Compose service, environment configuration, health/readiness endpoints, Git ignore rules, and basic CI configuration. Do not implement authentication, CSV upload, Gemini integration, or sandbox execution yet. Use maintainable project conventions, pin dependencies appropriately, add setup documentation, and test that the frontend, backend, and database start and communicate successfully. Before finishing, report the files created, commands run, actual test results, and any setup steps requiring my action.

---

# 22. Final engineering principles

Keep these principles throughout development:

1. Correctness before impressive demos.
2. Security before enabling generated-code execution.
3. Actual execution results before AI explanations.
4. Independent verification before verified status.
5. Small, testable changes before large rewrites.
6. Clear errors before silent fallbacks.
7. Measured evaluation before accuracy claims.
8. Simple architecture before premature infrastructure.
9. User privacy before convenience.
10. Documented limitations before exaggerated product claims.

**Final product identity:** DataPilot is not simply a chatbot for CSV files. It is a controlled AI data-analysis system that combines natural-language interaction, generated Python, isolated execution, independent verification, and explainable visual results.
