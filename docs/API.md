# API reference

Base path: `/api/v1`

All state-changing endpoints (POST/PUT/DELETE) require CSRF protection via the double-submit cookie pattern: a `csrf_token` cookie must be present and the `X-CSRF-Token` header must match its value. All data endpoints require authentication via the HTTP-only `access_token` cookie.

## Authentication

### POST /auth/register
Create a new account.
- Body: `{ email, password }`
- Response: `TokenResponse` (access token set as HTTP-only cookie)
- Status: 201 Created

### POST /auth/login
Authenticate and set session cookies.
- Body: `{ email, password }`
- Response: `TokenResponse`
- Status: 200 OK
- Rate limited: 5 attempts per minute per IP

### POST /auth/logout
Clear session cookies.
- Status: 204 No Content

### GET /auth/me
Get the current authenticated user.
- Response: `UserRead`
- Status: 200 OK

## Datasets

### POST /datasets
Upload and validate a CSV file.
- Body: `multipart/form-data` with `file` field
- Validates: extension, Content-Type (`text/csv`), parseability, size, UTF-8/BOM, empty files, empty/duplicate headers, malformed rows, row/column limits
- Response: `DatasetUploadResponse`
- Status: 201 Created

### GET /datasets
List the current user's datasets (paginated).
- Query: `page`, `page_size`
- Response: `DatasetListResponse`
- Status: 200 OK

### GET /datasets/{dataset_id}
Get dataset details (ownership enforced).
- Response: `DatasetDetail`
- Status: 200 OK; 404 if not found or not owned

### GET /datasets/{dataset_id}/preview
Get a bounded, paginated preview of dataset rows.
- Query: `page`, `page_size`
- Response: `DatasetPreviewResponse`
- Status: 200 OK

### GET /datasets/{dataset_id}/profile
Get dataset profile (column types, missing values, summaries).
- Response: `DatasetProfileResponse`
- Status: 200 OK

### DELETE /datasets/{dataset_id}
Delete an owned dataset (metadata + physical file + cache invalidation).
- Status: 204 No Content; 404 if not found or not owned

## Conversations

### POST /conversations
Create a conversation for a dataset.
- Body: `{ dataset_id, title? }`
- Response: `ConversationRead`
- Status: 201 Created

### GET /conversations
List the current user's conversations.

### GET /conversations/{conversation_id}
Get a conversation (ownership enforced).
- Response: `ConversationRead`
- Status: 200 OK; 404 if not found or not owned

### DELETE /conversations/{conversation_id}
Delete a conversation (ownership enforced).
- Status: 204 No Content

### POST /conversations/{conversation_id}/messages
Add a message to a conversation.
- Body: `{ role, content }`
- Response: `MessageRead`
- Status: 201 Created

### POST /conversations/{conversation_id}/analyze
Ask a question: runs the full analysis pipeline (plan → generate → validate → execute → verify → respond → finish).
- Body: `{ role, content }` (the user's question)
- Response: `{ run_id, status, answer, verification_status, error_message, attempt_count, conversation_id, assistant_message_id }`
- Status: 200 OK

### GET /conversations/history
List conversations with enriched history: dataset name, latest message preview, latest analysis status and question.
- Response: `ConversationHistoryItem[]`
- Status: 200 OK

## Analysis

### GET /analysis/{run_id}
Get analysis run status and result.
- Response: `{ run_id, status, answer, verification_status, error_message, attempt_count, ... }`
- Status: 200 OK

### GET /analysis/{run_id}/code
Get the permitted generated code for a run (ownership enforced).
- Response: `{ run_id, attempt_number, generated_code, ... }`
- Status: 200 OK

### GET /analysis/{run_id}/verification
Get verification detail for a run.
- Response: `{ run_id, metric_name, primary_method, independent_method, primary_value_json, independent_value_json, comparison_status, tolerance_json, explanation, ... }`
- Status: 200 OK

## Health

### GET /health
Application health check.
- Status: 200 OK

### GET /ready
Database/config readiness check (no credentials exposed).
- Status: 200 OK

## Verification status values

| Value | Meaning |
|-------|---------|
| `verified` | Independent DuckDB calculation matched sandbox result within tolerance |
| `mismatch` | Independent calculation did not match sandbox result |
| `not_applicable` | No independent check available for this metric type |
| `unverified` | Result was not independently confirmed |
| `verification_error` | Independent check could not be completed |

## Error handling

Errors return a consistent shape without exposing stack traces, secrets, internal paths, or other users' records. Authentication failures return generic messages ("Invalid email or password") to avoid user enumeration.
