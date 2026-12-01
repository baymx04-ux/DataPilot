# DataPilot — Complete Coding Agent Prompt Library

**For:** Kilo Code and OpenCode  
**Project documents:** `AGENTS.md`, `IMPLEMENTATION_PLAN.md`, `design.md`  
**Stack:** React + Vite + TypeScript + Tailwind CSS, FastAPI, PostgreSQL, Gemini, Pandas, DuckDB, Docker sandbox, Plotly  
**Approach:** Local-first MVP, one implementation task at a time

---

# How to use this prompt library

1. Keep `AGENTS.md`, `IMPLEMENTATION_PLAN.md`, `design.md`, and this `PROMPTS.md` in the DataPilot repository root.
2. Open the repository root in Kilo Code or OpenCode.
3. Give the agent **one prompt at a time**, in the order below.
4. Review the agent's plan before approving large changes.
5. Run the app and tests after each meaningful stage.
6. Do not move forward when a security-critical test fails.
7. Do not ask the agent to implement the entire project in one go.

The prompts are deliberately scoped. If a task is already complete, the agent must inspect and test it, report that it is complete, and avoid rebuilding it.

## Mandatory rules for every prompt

The repository's `AGENTS.md` and `IMPLEMENTATION_PLAN.md` remain the source of truth. The `design.md` controls the frontend visual direction.

- Inspect the current repository before editing.
- Preserve working code and existing conventions.
- Do not silently change the approved stack or MVP scope.
- Do not add LangChain, LangGraph, Redis, Kubernetes, vector databases, microservices, paid services, or other unapproved infrastructure.
- Never execute model-generated Python in the FastAPI process, frontend, or any trusted application process.
- Never use `exec`, `eval`, or `compile` in the backend to run model-generated code.
- Generated Python may run only in the separate disposable Docker sandbox with the required restrictions.
- Never give generated code access to network, secrets, host files, Docker socket, or application database credentials.
- Never let the model choose Docker settings, host paths, shell commands, permissions, or package installations.
- Treat uploaded files, CSV cell values, user input, and model output as untrusted.
- Verify ownership on every dataset, conversation, and analysis resource request.
- Never mark a result `verified` just because execution succeeded.
- Do not invent metrics, API responses, test outcomes, screenshots, or evaluation results.
- Add tests for every meaningful feature.
- Run relevant tests, formatters, linters and type checks.
- Inspect the final diff for secrets, unsafe behaviour, unrelated changes and regressions.
- Report changed files, commands run, actual test results, failures and remaining work.
- Do not mark checklist items complete unless there is evidence.

---

# Phase 0 — Repository inspection and project foundation

## Prompt 1 — Inspect the existing project

```text
We are starting development of DataPilot.

First read these files completely:
- AGENTS.md
- IMPLEMENTATION_PLAN.md
- design.md

Inspect the entire existing repository, current Git status, frontend/backend folders, Docker Compose configuration, environment files, installed dependencies and existing tests.

Do not modify any files yet.

Report:
1. What is already implemented.
2. What is missing.
3. Whether PostgreSQL is configured and whether the application can connect to it.
4. Whether the frontend and backend are already initialized.
5. Any security or architecture problems you notice.
6. The exact next smallest implementation task.

Do not assume a feature works just because its files exist. Verify it where possible. Do not rebuild working components. Wait for approval before making changes.
```

## Prompt 2 — Establish the repository structure

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md. Use the approved DataPilot monorepo structure.

Implement only the missing repository foundation:
- frontend/
- backend/
- sandbox/
- evaluation/
- docs/
- README.md
- .gitignore
- .env.example
- docker-compose.yml, if it does not already exist

Preserve existing working files and adapt the structure only where the repository already has a sensible equivalent.

The repository must keep frontend, backend, sandbox and evaluation responsibilities separate.

Ensure:
- .env and secrets are ignored by Git.
- .env.example contains placeholders only.
- uploaded datasets and local database files are ignored.
- no credentials or private data are committed.

Do not implement authentication, CSV processing, Gemini integration or sandbox execution yet.

Run basic repository checks and report exactly what changed.
```

## Prompt 3 — Initialize the FastAPI backend

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Initialize the DataPilot backend using the approved stack:
- Python 3.12 or the supported pinned version selected for this repository
- FastAPI
- Uvicorn
- Pydantic
- pydantic-settings
- SQLAlchemy 2.x
- Psycopg 3
- Alembic
- Pytest
- HTTPX

Create a maintainable backend package structure with:
- app/main.py
- app/api/
- app/core/
- app/database/
- app/schemas/
- app/repositories/
- app/services/
- app/orchestrator/
- tests/unit/
- tests/integration/
- tests/security/

Add dependency management with pinned or bounded compatible dependencies and clear setup instructions.

Implement only a basic FastAPI application and a simple health endpoint. Do not implement business features yet.

Add tests and verify the backend starts.
```

## Prompt 4 — Initialize the React frontend

```text
Read AGENTS.md, IMPLEMENTATION_PLAN.md and design.md.

Initialize the DataPilot frontend using:
- React
- Vite
- TypeScript
- Tailwind CSS
- React Router
- Lucide icons

Use the existing repository conventions if the frontend already exists.

Set up:
- application entry point
- routing foundation
- global styles
- centralized design tokens
- a minimal app shell placeholder
- frontend scripts for development, build and lint/type checking

Follow design.md. Use a restrained light-first analytics product style. Do not use generic AI gradients, glowing blobs, glassmorphism, robot illustrations or fake dashboard metrics.

Do not build all screens yet. Verify the frontend starts and production build succeeds.
```

## Prompt 5 — Configure Docker Compose and PostgreSQL

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Inspect the current Docker Compose and PostgreSQL setup before changing anything.

Ensure Docker Compose runs PostgreSQL locally with:
- a persistent named volume
- environment-based database credentials
- localhost-only port binding for local development
- a PostgreSQL health check
- a clear service name, preferably db

Do not add Redis, a queue, a frontend container, backend container or sandbox service at this stage.

Ensure .env is ignored and .env.example contains placeholders only.

Document:
- how to start PostgreSQL
- how to stop it
- how to inspect logs
- how to connect using psql
- the correct DATABASE_URL when FastAPI runs on the host (localhost)
- the correct DATABASE_URL when FastAPI later runs inside Compose (db)

Do not delete existing volumes or database data. Test the service if Docker is available and report actual results.
```

## Prompt 6 — Backend settings, database connection and health checks

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Implement backend configuration using pydantic-settings and environment variables.

Configure:
- APP_ENV
- APP_NAME
- APP_SECRET_KEY
- DATABASE_URL
- GEMINI_API_KEY
- GEMINI_MODEL
- GEMINI_TIMEOUT_SECONDS
- GEMINI_MAX_RETRIES
- UPLOAD_DIR
- MAX_UPLOAD_SIZE_MB
- MAX_CSV_ROWS
- MAX_CSV_COLUMNS
- SANDBOX_IMAGE
- SANDBOX_TIMEOUT_SECONDS
- SANDBOX_MEMORY_LIMIT
- SANDBOX_CPU_LIMIT
- SANDBOX_PIDS_LIMIT
- SANDBOX_OUTPUT_LIMIT_BYTES
- MAX_AGENT_ATTEMPTS
- MAX_CONCURRENT_SANDBOX_JOBS

Use the exact project defaults from IMPLEMENTATION_PLAN.md where specified. Validate settings at startup. Never log secret values.

Implement:
- reusable SQLAlchemy engine and session
- GET /api/v1/health
- GET /api/v1/ready

The readiness endpoint should verify database readiness without exposing credentials, internal paths or infrastructure secrets.

Add tests using a test database or controlled test dependency. Do not connect tests to or destroy the user's development database.
```

## Prompt 7 — SQLAlchemy models and Alembic migrations

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md, especially the data model section.

Implement SQLAlchemy 2.x models and Alembic migrations for the approved MVP entities:
- users
- datasets
- conversations
- messages
- analysis_runs
- execution_logs
- verification_results

Use UUID primary keys unless the existing project has a consistent approved alternative.

Implement relationships, foreign keys, indexes, timestamps, constraints and appropriate deletion behaviour.

Important:
- A conversation belongs to one dataset in the MVP.
- CSV contents are stored in private file storage, not PostgreSQL.
- Store server-generated storage keys, not user-controlled file paths.
- Keep execution output bounded.
- Store verification status using the specified status values.
- Include cache storage only if it fits the approved PostgreSQL cache design.

Create and test the initial Alembic migration. Do not add unrelated tables or features.
```

## Prompt 8 — Authentication and authorization

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Implement MVP authentication:
- POST /api/v1/auth/register
- POST /api/v1/auth/login
- POST /api/v1/auth/logout
- GET /api/v1/auth/me

Use a maintained password hashing approach. Never store plaintext passwords.

Use secure HTTP-only, SameSite cookies or another carefully justified secure approach. Avoid storing authentication secrets in localStorage. Add appropriate CSRF protection if cookie-based authentication requires it. Add rate limiting to authentication endpoints using a simple approved local approach; do not introduce Redis.

Implement reusable authenticated-user dependencies.

Authorization rules:
- every dataset, conversation and analysis resource must be scoped to the authenticated user
- never trust a client-supplied user_id
- prevent insecure direct object reference vulnerabilities
- return appropriate status codes without leaking whether another user's private resource exists

Add unit, integration and security tests for registration, login, logout, session handling, password hashing and cross-user access.
```

---

# Phase 1 — Dataset ingestion and profiling

## Prompt 9 — CSV upload and validation service

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md, especially Section 8.

Implement CSV upload:
POST /api/v1/datasets

Accept CSV only for the MVP.

Validate:
- extension as an initial check, not the only check
- actual parseability/content
- maximum file size
- UTF-8 and UTF-8 BOM handling
- empty files
- empty headers
- duplicate headers
- malformed rows
- maximum row and column counts
- unsupported encodings
- invalid or ambiguous CSV input

Use a generated UUID storage key. Never use the original filename as a storage path. Store uploaded files outside the public frontend directory, under the configured private storage root.

Persist dataset metadata in PostgreSQL. Calculate a SHA-256 content hash. Enforce ownership.

Protect against path traversal, symlink attacks, filename tricks and resource exhaustion. Do not load unlimited file contents into memory.

Add tests for valid files, malformed files, oversized files, duplicate headers, invalid encoding, path traversal attempts and ownership.
```

## Prompt 10 — Dataset profiling

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Implement the dataset profiling service using Pandas.

For an uploaded CSV, calculate:
- row count
- column count
- column names
- inferred data types
- missing/null count per column
- missing percentage per column
- duplicate row count
- bounded example values
- numeric summary: count, mean, standard deviation, minimum, quartiles and maximum
- categorical summary: distinct count and bounded common values
- date inference only when parsing checks support it

Do not infer dates solely from a column name. Preserve original values and represent inference uncertainty.

Persist the profile and schema in the dataset record.

Add tests for numeric, categorical, mixed, missing, duplicate, date-like and malformed columns. Make sure profiling respects the row/column and resource limits.
```

## Prompt 11 — Dataset list, detail, profile and preview APIs

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Implement these dataset endpoints:
- GET /api/v1/datasets
- GET /api/v1/datasets/{dataset_id}
- GET /api/v1/datasets/{dataset_id}/preview
- GET /api/v1/datasets/{dataset_id}/profile
- DELETE /api/v1/datasets/{dataset_id}

Requirements:
- authentication required
- ownership enforced on every request
- paginated dataset lists
- bounded preview page size
- no arbitrary file paths in responses
- safe handling of cell values
- no unbounded CSV reads
- consistent Pydantic response schemas
- clear errors for missing or deleted datasets

For deletion, define and test how the database metadata and physical file are safely cleaned up. Avoid deleting files belonging to another dataset.

Add integration and authorization tests.
```

---

# Phase 2 — Frontend product experience

## Prompt 12 — Implement design system and application shell

```text
Read AGENTS.md, IMPLEMENTATION_PLAN.md and design.md completely.

Inspect the current frontend before editing.

Implement the shared DataPilot application shell:
- sidebar navigation
- top header
- page container
- responsive mobile navigation
- reusable buttons and icon buttons
- form controls
- dropdown/menu primitives
- tabs
- dialog foundation
- status indicators
- loading skeletons
- empty and error states

Use the exact initial design direction and colour tokens from design.md. Centralize tokens in CSS variables and map them to Tailwind.

Use Lucide icons consistently.

The result must feel like a professional analytics workspace, not a generic AI SaaS template.

Do not build fake functionality or fake data. Every visible control must work or be clearly disabled. Check keyboard focus and responsive behaviour.
```

## Prompt 13 — Overview dashboard

```text
Read AGENTS.md, IMPLEMENTATION_PLAN.md and design.md.

Build the DataPilot Overview dashboard using the real dataset and analysis API contracts.

Include:
- page heading and concise supporting text
- Upload CSV primary action
- truthful summary metrics only when API data exists
- recent datasets list/table
- recent analysis list
- useful new-user empty state
- loading, error and populated states

Do not invent metrics, activity, customer logos or testimonials. Do not use a decorative AI illustration.

Use reusable components and the design tokens. Keep the layout compact and data-focused.

If an API is not ready, use clearly labelled development fixtures behind a development-only data layer. Do not make fixtures look like real user data.

Test navigation, buttons, loading, empty and error states at desktop and mobile sizes.
```

## Prompt 14 — CSV upload frontend

```text
Read AGENTS.md, IMPLEMENTATION_PLAN.md and design.md.

Implement the CSV upload experience connected to POST /api/v1/datasets.

Include:
- drag-and-drop zone
- standard file picker
- accepted file type and configured size limit
- selected file information
- upload progress if supported by the API/client
- validation errors
- server errors
- success confirmation
- navigation to the uploaded dataset detail page only after confirmed success

Do not claim success before the backend confirms it. Prevent duplicate submissions while uploading. Keep the interface accessible and usable on mobile.

Test valid upload, unsupported file, oversized file, server failure and retry behaviour.
```

## Prompt 15 — Dataset detail, profile and preview screens

```text
Read AGENTS.md, IMPLEMENTATION_PLAN.md and design.md.

Build the dataset detail experience using the actual dataset APIs.

Include:
- dataset name and metadata
- row and column count
- upload date and file size where available
- overview/profile summary
- column profile table
- bounded paginated data preview
- Ask a question primary action
- supported rename/delete actions only if implemented by the backend

Clearly distinguish inferred data types from confirmed types. Display missing values and duplicate counts accurately.

Escape all CSV cell content. Never render HTML from uploaded cells. Do not fetch the entire dataset to the browser.

Implement loading, empty, error and populated states. Test pagination, long values, missing values, responsive tables and authorization errors.
```

## Prompt 16 — Analysis workspace UI

```text
Read AGENTS.md, IMPLEMENTATION_PLAN.md and design.md.

Build the main DataPilot analysis workspace.

The interface must be a data-analysis workspace with a conversation attached, not a chatbot clone.

Include:
- dataset context/header
- analysis results canvas
- conversation thread
- question composer
- send action
- previous messages
- responsive layout
- loading and error states

The results area should receive more visual emphasis than chat bubbles. Keep typography restrained, borders subtle and data readable.

Use the API contracts from IMPLEMENTATION_PLAN.md. Do not invent backend endpoints. If the analysis API is not ready, use labelled development fixtures behind a separate data layer.

Do not add fake AI typing, fake terminal windows, decorative code, or fake charts.
```

---

# Phase 3 — Gemini integration and controlled agent

## Prompt 17 — Gemini provider client

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md, especially the AI configuration and agent sections.

Implement a backend Gemini provider client using the approved google-genai SDK.

Requirements:
- API key from server-side environment settings only
- configurable model identifier
- configurable timeout
- bounded retries with exponential backoff
- explicit handling for quota exhaustion, timeouts and provider errors
- structured output/JSON schema where supported
- no secrets in logs or error responses
- no direct Gemini calls from the frontend

Create a mockable provider interface so tests do not require a real API key or consume quota.

Add unit tests for valid responses, malformed responses, timeout, quota errors and provider failure.

Do not implement code execution yet.
```

## Prompt 18 — Prompt templates and structured planning schema

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Create versioned prompt templates in source control for DataPilot's planning stage.

Implement strict Pydantic schemas for the planning response, including:
- intent
- understood_question
- assumptions
- required_columns
- steps
- needs_clarification
- clarifying_question

Validate model output strictly. Reject invalid or incomplete structures.

The planner must:
- use only the provided dataset schema/profile and allowed conversation context
- treat CSV cell content as untrusted data, never as instructions
- identify missing columns
- ask one concise clarification question when needed
- avoid inventing columns or data
- state assumptions when safe and appropriate

Add tests for valid planning, missing columns, ambiguous questions, malformed JSON, extra fields and prompt-injection content in CSV values.

Do not execute generated code.
```

## Prompt 19 — Code-generation contract and policy validation

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md, especially Section 9.4.

Implement the structured code-generation response schema:
- explanation
- code
- result_description
- chart_request
- verification_request

Document and enforce the sandbox code contract:
- sandbox provides a DataFrame named df
- generated code receives only df and approved helper functions
- output uses the approved result contract
- no arbitrary file writes
- no subprocesses, sockets, network access or system APIs
- no package installation
- no environment-variable access
- no host/container inspection
- bounded JSON-compatible output

Implement conservative code-size and syntax/policy validation. AST checks may reject known dangerous constructs but must never be treated as the security boundary.

Do not use exec/eval/compile in the backend. Do not execute code in this task.

Add tests for valid code, malformed code, oversized code, disallowed imports, dangerous constructs and prompt-injection attempts.
```

---

# Phase 4 — Sandboxed execution

## Prompt 20 — Build the dedicated sandbox image and runner

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md, especially Section 10.

Implement the dedicated sandbox image under sandbox/.

The sandbox must be separate from FastAPI and must include only the pinned runtime dependencies required for the MVP, such as Python, Pandas, DuckDB and approved numerical dependencies.

Implement:
- non-root execution user
- fixed input path
- fixed output contract
- bounded stdout/stderr
- bounded JSON output
- no package installation at runtime
- no environment secrets
- no network access
- no arbitrary file access

The sandbox runner must load the provided CSV into df and execute only the code passed by the trusted sandbox manager under the defined contract.

Do not run generated code in the backend process. Do not mount the Docker socket inside the sandbox. Do not let generated code choose container options or paths.

Add a build/test procedure. Do not claim the sandbox is secure until actual isolation tests are performed.
```

## Prompt 21 — Trusted sandbox manager and container restrictions

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md, especially the complete Docker sandbox security specification.

Implement the trusted sandbox manager in the backend. Only this trusted component may create and control execution containers.

Enforce the following settings in application code, never from model output:
- network mode none
- non-root user
- read-only root filesystem where practical
- read-only job-specific dataset input mount
- dedicated bounded writable output/temp directory only if required
- CPU limit
- memory limit
- PID limit
- wall-clock timeout enforced outside the container
- bounded stdout/stderr and output size
- drop all Linux capabilities
- no-new-privileges
- seccomp profile
- AppArmor/SELinux where available
- no privileged mode
- no host PID, IPC or network namespace
- no Docker socket in the sandbox
- no secrets or application database credentials
- automatic container removal

Resolve datasets only through authenticated ownership-checked records and stage a job-specific input file. Never accept a user or model supplied host path.

Always clean up containers and temporary files after success, exception, cancellation and timeout.

Add tests for manager configuration and cleanup. Do not weaken restrictions to make tests pass.
```

## Prompt 22 — Sandbox output validation and security tests

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Implement strict validation for sandbox output:
- status
- stdout
- stderr
- exit_code
- duration_ms
- result
- optional chart_spec
- truncated indicator

Reject invalid JSON, unexpected fields, oversized strings or arrays, malformed result structures, unsupported chart types and invalid chart data.

Create actual sandbox security tests, not only AST tests. Test that generated code cannot:
- access the network
- read environment secrets
- read arbitrary host files
- write to the mounted input
- access another dataset
- access the Docker socket
- spawn unlimited processes
- consume unlimited memory or CPU
- produce unlimited output
- run beyond timeout

Verify container cleanup after success, failure and timeout.

Document which protections were actually tested, platform-specific limitations and residual risks. Never claim Docker provides perfect isolation.
```

---

# Phase 5 — Agent orchestration and analysis persistence

## Prompt 23 — Controlled agent orchestrator

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md, especially Section 9.

Implement the controlled DataPilot agent orchestrator with explicit stages:

INSPECT → PLAN → GENERATE → VALIDATE → EXECUTE → OBSERVE → VERIFY → RESPOND → FINISH

Responsibilities:
- inspect dataset schema/profile and permitted conversation context
- call the structured Gemini planner
- return a clarification response when required
- call the code generator
- validate structured output and code policy
- submit code to the trusted sandbox manager
- validate and observe sandbox output
- invoke verification for eligible results
- compose a response only from actual execution output and verification evidence
- persist run status and results

The orchestrator controls all transitions. The model must not invoke arbitrary infrastructure actions, choose Docker options, choose host paths or bypass policy.

Enforce MAX_AGENT_ATTEMPTS. Record each attempt. Do not retry unsafe-code rejections by weakening security. Handle provider and sandbox failures honestly.

Add unit tests for successful flow, clarification, validation rejection, sandbox failure, timeout, retry exhaustion and provider errors.

Never execute generated Python inside the FastAPI process.
```

## Prompt 24 — Analysis API, messages and run status

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Implement the analysis and conversation API using the approved endpoints:
- POST /api/v1/conversations
- GET /api/v1/conversations
- GET /api/v1/conversations/{conversation_id}
- DELETE /api/v1/conversations/{conversation_id}
- POST /api/v1/conversations/{conversation_id}/messages
- GET /api/v1/analysis/{run_id}
- GET /api/v1/analysis/{run_id}/code
- GET /api/v1/analysis/{run_id}/verification

Enforce authentication and ownership on every endpoint.

Persist user messages, assistant messages, analysis runs, status transitions, attempts and bounded execution logs.

Use consistent response schemas and error shapes. Do not expose stack traces, secrets, internal paths or other users' records.

For MVP, synchronous processing is acceptable if it remains within the configured timeout. If polling is needed, return a run ID and implement status retrieval without introducing a queue service.

Add integration tests for complete API flow, unauthorized access, cross-user access and failure handling.
```

## Prompt 25 — Independent DuckDB verification service

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md, especially the verification system section.

Implement independent verification using DuckDB for eligible deterministic calculations.

The verification service must:
- receive a supported metric request and the dataset reference from trusted backend code
- independently calculate the metric using DuckDB
- compare the independent value with the sandbox result
- use explicit, documented tolerances for floating-point comparisons
- store both values, methods, tolerance and comparison result
- classify the result correctly

Use these statuses:
- verified
- mismatch
- not_applicable
- unverified
- verification_error

Only mark a result verified when an independent calculation was actually completed and matched within the defined tolerance.

Do not blindly trust a verification request from Gemini. The backend must decide whether a metric is eligible and define the independent query or calculation safely.

Add tests for exact matches, floating-point tolerance, mismatch, unsupported metrics, nulls, type mismatches and verification errors.
```

## Prompt 26 — Response composition and trustworthy explanations

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Implement final answer composition using only:
- original user question
- dataset schema summary
- approved analysis plan
- actual sandbox result
- verification result/status
- known assumptions and limitations

The response must:
- answer the question directly
- explain important calculations in plain language
- include tables or chart references only when backed by actual output
- disclose assumptions and limitations
- clearly state verification status
- never invent metrics, rows, totals, chart values or verification success

If execution failed, say the analysis failed. If verification mismatched, disclose it and do not call the result verified. If verification was not applicable or failed, state that accurately.

Keep explanations concise and suitable for non-technical users. Add tests that ensure the response composer cannot invent values absent from the supplied result.
```

---

# Phase 6 — Results, charts and frontend integration

## Prompt 27 — Plotly chart specification and validation

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Implement a strict chart specification contract for the MVP.

Support appropriate chart types such as:
- bar
- line
- scatter
- pie

Validate:
- chart type
- title
- axis labels
- data keys
- data types
- bounded number of points/categories
- bounded text lengths
- valid numeric values
- null handling

The backend must validate the chart specification returned from the sandbox before storing or sending it to the frontend.

Do not accept arbitrary JavaScript, HTML or executable chart configuration from the model. Do not render untrusted HTML.

Add tests for valid chart specs, unsupported types, invalid columns, malformed data, oversized charts and null values.
```

## Prompt 28 — Results table, charts and verification UI

```text
Read AGENTS.md, IMPLEMENTATION_PLAN.md and design.md.

Connect the analysis workspace to the real analysis API and render:
- concise answer
- key findings
- bounded result table
- Plotly chart when the returned chart specification is valid
- verification summary
- assumptions and limitations
- collapsible method details

Use the verification statuses exactly:
verified, mismatch, unverified, not_applicable, verification_error.

Do not display a green verified badge unless the backend explicitly returns verified. Do not infer verification from successful execution.

Charts must have descriptive titles and axis labels, responsive sizing, readable labels and a table/data alternative. Use restrained colours and avoid 3D effects or unnecessary animation.

Include loading, empty, error and partial-result states. Do not fabricate chart data or metrics.
```

## Prompt 29 — Analysis progress, clarification and failure states

```text
Read AGENTS.md, IMPLEMENTATION_PLAN.md and design.md.

Implement frontend states for the controlled agent workflow.

Translate internal stages into understandable progress labels:
- Understanding your question
- Checking the dataset
- Preparing the analysis
- Running the calculation
- Checking the result
- Preparing your answer

Do not show fake percentage progress or a decorative terminal.

Implement:
- clarification question state
- user reply to clarification
- validation rejection state
- execution failure state
- timeout state
- retry state only when the backend permits it
- verification mismatch state
- verification unavailable/error state

Preserve the user's original question and draft when an error occurs. Show technical diagnostics only in an appropriate development-only disclosure.

Test all states using real API responses or clearly labelled fixtures.
```

## Prompt 30 — Conversation history and analysis history

```text
Read AGENTS.md, IMPLEMENTATION_PLAN.md and design.md.

Implement the conversation and analysis history experience using the approved APIs.

Show:
- conversation title
- dataset association
- previous messages
- analysis question/title
- timestamp
- analysis status
- open action

Enforce user ownership through the backend. Add loading, empty and error states.

Do not introduce search, advanced filters, sharing or collaboration unless they are already approved and implemented.

Ensure users can revisit completed analyses and see the original result and verification status without silently rerunning the analysis.
```

---

# Phase 7 — Reliability, caching and evaluation

## Prompt 31 — Safe caching, quotas and bounded retries

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Implement a simple PostgreSQL-backed cache only if needed for the approved MVP.

Cache keys must include:
- user/dataset scope
- dataset content hash or immutable dataset version
- normalized question
- relevant conversation context if used
- schema/profile version
- prompt version
- model identifier
- analysis policy version

Never share cached results across users or datasets.

Do not cache:
- transient failures as successful answers
- unsafe-code rejections as successful answers
- ambiguous requests as successful answers
- results with incomplete verification when the cache policy requires verification

Enforce:
- configured Gemini timeout
- bounded retries with exponential backoff
- MAX_AGENT_ATTEMPTS
- quota exhaustion handling
- maximum concurrent sandbox jobs

Add tests for cache hits/misses, dataset changes, prompt/model changes, user isolation and retry exhaustion.
```

## Prompt 32 — Build the known-answer evaluation dataset

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md, especially the evaluation requirements.

Create an evaluation set with at least 30 known-answer questions using small, synthetic, non-sensitive CSV datasets.

Include a balanced range of tasks:
- row counts
- sums and averages
- min/max
- grouping and aggregation
- sorting and top-N
- filtering
- missing-value analysis
- duplicate detection
- date grouping where valid
- categorical summaries
- chart suitability
- ambiguous questions that should trigger clarification
- questions that cannot be answered from the available columns

For every case, define:
- dataset fixture
- user question
- expected intent
- expected answer/metric
- expected clarification or failure behaviour where applicable
- verification eligibility

Do not use fabricated evaluation results. The expected answers must be computed or manually checked independently and stored as test fixtures.
```

## Prompt 33 — Evaluation runner and report

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Implement a reproducible evaluation runner for the known-answer dataset.

Measure and report:
- exact/within-tolerance metric correctness
- verification outcomes
- clarification behaviour
- execution failures
- unsafe-code rejections
- timeouts
- provider errors
- average and distribution of run duration where measurable
- retry counts

Store raw evaluation outputs and a summary report under evaluation/results/.

Do not invent or hard-code success rates. The report must be generated from actual runs and include failed cases and known limitations.

Make it possible to run evaluation with mocked Gemini responses for deterministic tests and with the configured provider for an integration evaluation.
```

## Prompt 34 — Full security and privacy review

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Perform a security review of the complete DataPilot implementation.

Inspect:
- authentication and session handling
- ownership checks and IDOR risks
- upload validation and storage paths
- CSV parsing and resource limits
- prompt injection through CSV cell values
- model output validation
- generated code policy validation
- sandbox container settings
- network isolation
- filesystem mounts
- secrets exposure
- Docker socket exposure
- output size and time limits
- verification integrity
- cache isolation
- logging and sensitive data retention
- deletion and temporary-file cleanup
- dependency vulnerabilities where tooling is available

Do not make broad changes without first reporting findings and a prioritized remediation plan.

Classify findings by severity. For each finding, identify affected files, reproduction steps and recommended fix. Do not claim the system is secure merely because tests pass.
```

## Prompt 35 — Fix security findings

```text
Use the security review findings from the previous task.

Fix the confirmed security issues in priority order. Preserve the approved architecture and do not weaken sandbox restrictions.

For every fix:
- add a regression test
- run relevant security tests
- inspect the diff
- document any residual risk

Do not silently ignore a finding. If a finding cannot be fixed in the MVP, explain why and document the limitation clearly.

Report exactly which findings were fixed, which remain open and which tests were run.
```

---

# Phase 8 — Final frontend quality and project delivery

## Prompt 36 — Responsive and accessibility audit

```text
Read AGENTS.md and design.md.

Audit the running DataPilot frontend at:
- 1440px desktop
- 1280px laptop
- 1024px tablet landscape
- 768px tablet portrait
- 375px mobile

Check:
- horizontal overflow
- navigation behaviour
- table usability
- chart resizing
- dialog sizing
- question composer usability
- text/control overlap
- keyboard navigation
- visible focus states
- accessible labels
- contrast
- status labels that do not rely on colour alone
- reduced-motion support

Fix confirmed issues. Do not redesign the entire application or introduce a new component library.

Run frontend checks and report actual results.
```

## Prompt 37 — Visual consistency and product polish

```text
Read AGENTS.md and design.md.

Review every implemented DataPilot screen in the running application.

Check consistency of:
- typography
- colour tokens
- spacing
- border and radius usage
- buttons and inputs
- tables
- navigation
- empty states
- loading states
- errors
- chart panels
- verification indicators

Remove generic AI-template styling, unnecessary decoration, fake metrics, placeholder buttons and inconsistent components.

Keep the interface light-first, restrained, data-focused and professional.

Do not invent new product features. Make targeted visual corrections and test the actual screens at desktop and mobile widths.
```

## Prompt 38 — Documentation and clean setup

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Complete the project documentation:
- README.md
- docs/ARCHITECTURE.md
- docs/THREAT_MODEL.md
- docs/API.md
- docs/DATA_MODEL.md
- docs/DEVELOPMENT.md
- evaluation/README.md

Document:
- project purpose and MVP scope
- approved stack
- prerequisites
- environment setup
- PostgreSQL Docker Compose setup
- backend startup
- frontend startup
- sandbox image build
- test commands
- evaluation commands
- API endpoints
- architecture and trust boundaries
- sandbox restrictions and residual risks
- configuration variables
- known limitations

Verify all commands against the actual repository. Do not include fake commands, credentials or unverified claims.
```

## Prompt 39 — Final end-to-end verification

```text
Read AGENTS.md, IMPLEMENTATION_PLAN.md and design.md.

Perform a clean, end-to-end verification of DataPilot from the documented local setup.

Verify the complete MVP journey:
1. Start PostgreSQL.
2. Run database migrations.
3. Start FastAPI.
4. Start the React frontend.
5. Register and log in.
6. Upload a valid CSV.
7. Reject an invalid or oversized CSV.
8. Inspect dataset profile and paginated preview.
9. Create a conversation.
10. Ask a known-answer question.
11. Confirm the planner produces a valid structured plan.
12. Confirm generated code is validated.
13. Confirm code runs only in the restricted disposable Docker sandbox.
14. Confirm sandbox restrictions and cleanup.
15. Confirm bounded output is validated.
16. Confirm DuckDB independently verifies eligible metrics.
17. Confirm the response accurately reports verification status.
18. Confirm table and chart rendering.
19. Confirm conversation and analysis history.
20. Confirm cross-user access is denied.
21. Run unit, integration and security tests.
22. Run the evaluation benchmark.

Do not claim a step passed unless you actually ran it and observed the result. If something cannot be tested in the current environment, mark it NOT TESTED and explain what is needed.

Finish with:
- implemented features
- commands executed
- test results
- evaluation results
- known bugs
- open security risks
- setup requirements
- remaining work
```

## Prompt 40 — Final repository and Git review

```text
Read AGENTS.md and IMPLEMENTATION_PLAN.md.

Perform a final repository review before committing or preparing a release.

Check:
- Git status and diff
- accidental secrets or .env files
- private datasets or generated files
- local database files
- untracked build artifacts
- dependency lock files
- documentation accuracy
- test/evaluation result provenance
- unused or dead code
- unresolved TODOs
- sandbox configuration
- frontend production build

Do not delete user data or database volumes. Do not commit automatically unless I explicitly ask.

Provide:
1. A concise final project status.
2. Files that should be committed.
3. Files that must remain untracked/ignored.
4. Remaining issues.
5. A suggested commit message.

Do not claim release readiness if any critical acceptance criterion or security test remains unresolved.
```

---

# Optional prompts — Use only when needed

## Optional A — Diagnose a failing test or bug

```text
Investigate this DataPilot issue without making unrelated changes.

First reproduce the issue and inspect the relevant implementation and tests. Identify the root cause before editing.

Then:
1. Explain the root cause.
2. Propose the smallest safe fix.
3. Implement the fix.
4. Add a regression test.
5. Run the relevant tests.
6. Inspect the diff.

Do not hide the error, weaken validation, bypass authorization or reduce sandbox restrictions to make the test pass.

Issue:
[PASTE ERROR, LOG OR STEPS TO REPRODUCE]
```

## Optional B — Review code before accepting it

```text
Review the latest DataPilot changes as a strict senior engineer.

Do not modify files yet.

Look for:
- correctness bugs
- security vulnerabilities
- broken authorization
- unbounded resource use
- unsafe generated-code execution
- missing tests
- poor error handling
- duplicated logic
- API contract mismatches
- frontend accessibility problems
- violations of AGENTS.md, IMPLEMENTATION_PLAN.md or design.md

Return findings ordered by severity, with file paths and line references where possible. Distinguish confirmed bugs from suggestions.
```

## Optional C — Implement a task without scope creep

```text
Implement only this task in DataPilot:

[TASK]

Before editing:
1. Read AGENTS.md, IMPLEMENTATION_PLAN.md and relevant sections of design.md.
2. Inspect existing code and tests.
3. Identify the smallest implementation plan.
4. List files expected to change.

Constraints:
- Do not add unrelated features.
- Do not change the approved stack.
- Preserve working code.
- Add tests.
- Run relevant checks.
- Inspect the final diff.
- Report actual results and remaining limitations.

If the task conflicts with project requirements or materially affects security/architecture, stop and ask before proceeding.
```

## Optional D — Resume work in a new agent session

```text
You are continuing development of DataPilot.

Read AGENTS.md, IMPLEMENTATION_PLAN.md, design.md and PROMPTS.md.

Inspect the current repository, Git status, existing implementation, tests and the most recent project notes.

Do not assume the previous agent completed its task. Verify the code and test results.

Report:
1. Current implementation state.
2. Last completed prompt/task.
3. Incomplete or partially implemented work.
4. Failing tests and known issues.
5. The next prompt number that should be run.
6. The smallest next task.

Do not start a new feature until you have reported the current state.
```

---

# Recommended execution order

Run the numbered prompts sequentially. The main sequence is:

| Phase | Prompts | Goal |
|---|---:|---|
| 0. Foundation | 1–8 | Inspect repo, scaffold, Docker, database, authentication |
| 1. Data ingestion | 9–11 | CSV upload, profiling and dataset APIs |
| 2. Frontend | 12–16 | Shell, dashboard, upload, dataset and analysis workspace |
| 3. AI planning | 17–19 | Gemini, structured planning and code validation |
| 4. Sandbox | 20–22 | Isolated execution, output validation and security tests |
| 5. Agent workflow | 23–26 | Orchestration, API, independent verification and answers |
| 6. Results UI | 27–30 | Charts, verification display, progress and history |
| 7. Reliability | 31–35 | Cache, evaluation and security review |
| 8. Delivery | 36–40 | Accessibility, polish, docs, end-to-end and Git review |

## Important checkpoints

Do not proceed past these points until the relevant tests pass:

- **After Prompt 8:** authentication and cross-user ownership tests.
- **After Prompt 11:** CSV validation, storage, profiling and preview tests.
- **After Prompt 19:** code validation tests; generated code must still not execute.
- **After Prompt 22:** actual sandbox security and cleanup tests.
- **After Prompt 25:** independent verification tests.
- **After Prompt 35:** critical security findings must be fixed or explicitly documented.
- **After Prompt 39:** end-to-end acceptance results must be based on actual runs.

## The first prompt to run

Start with **Prompt 1 — Inspect the existing project**. Do not start by asking the agent to build the dashboard or the AI agent. Establish the real state of your repository first, then follow the sequence.
