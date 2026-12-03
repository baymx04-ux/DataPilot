# Data model

DataPilot uses SQLAlchemy 2.x models with Alembic migrations. All tables use UUID primary keys. CSV contents are stored in private file storage, not PostgreSQL.

## `users`

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key |
| `email` | String | Unique, normalized |
| `password_hash` | String | bcrypt hash; never plaintext |
| `is_active` | Boolean | |
| `created_at` | DateTime | |
| `updated_at` | DateTime | |

Passwords are hashed with bcrypt. Authentication secrets are never stored in localStorage; access tokens use HTTP-only cookies.

## `datasets`

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key |
| `user_id` | UUID | FK → `users.id` |
| `name` | String | Dataset name |
| `storage_key` | String | Server-generated UUID; never a user-controlled path |
| `original_filename` | String | Original upload filename |
| `content_type` | String | MIME type |
| `file_size_bytes` | Integer | |
| `sha256` | String | Content hash |
| `row_count` | Integer | |
| `column_count` | Integer | |
| `schema_json` | JSON | Inferred column types |
| `profile_json` | JSON | Profile statistics |
| `status` | String | e.g. `uploaded` |
| `created_at` | DateTime | |
| `deleted_at` | DateTime | Nullable soft-delete |

The physical path is resolved from a trusted storage root plus the generated storage key. Path traversal and symlink attacks are prevented.

## `conversations`

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key |
| `user_id` | UUID | FK → `users.id` |
| `dataset_id` | UUID | FK → `datasets.id` |
| `title` | String | Nullable |
| `created_at` | DateTime | |
| `updated_at` | DateTime | |

For MVP, a conversation belongs to one dataset.

## `messages`

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key |
| `conversation_id` | UUID | FK → `conversations.id` |
| `role` | String | `user`, `assistant`, or approved internal role |
| `content` | String | |
| `metadata_json` | JSON | Nullable |
| `created_at` | DateTime | |

Secrets or full sensitive dataset contents are not stored in messages.

## `analysis_runs`

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key |
| `conversation_id` | UUID | FK → `conversations.id` |
| `user_message_id` | UUID | FK → `messages.id` |
| `status` | String | See statuses below |
| `question` | String | |
| `plan_json` | JSON | |
| `attempt_count` | Integer | |
| `model_name` | String | |
| `prompt_version` | String | |
| `final_answer` | String | Nullable |
| `verification_status` | String | Nullable |
| `started_at` | DateTime | |
| `completed_at` | DateTime | Nullable |
| `duration_ms` | Integer | Nullable |
| `error_code` | String | Nullable |
| `error_message` | String | Sanitized; nullable |

Statuses: `queued`, `planning`, `generating`, `validating`, `executing`, `verifying`, `completed`, `needs_clarification`, `failed`, `blocked`.

## `execution_logs`

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key |
| `analysis_run_id` | UUID | FK → `analysis_runs.id` |
| `attempt_number` | Integer | |
| `code_hash` | String | |
| `generated_code` | String | |
| `stdout` | String | Bounded |
| `stderr` | String | Bounded |
| `exit_code` | Integer | |
| `execution_status` | String | |
| `duration_ms` | Integer | |
| `created_at` | DateTime | |

Outputs are bounded. Generated code and output retention/deletion behavior should be considered.

## `verification_results`

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key |
| `analysis_run_id` | UUID | FK → `analysis_runs.id` |
| `metric_name` | String | |
| `primary_method` | String | e.g. `sandbox` |
| `independent_method` | String | e.g. `duckdb` |
| `primary_value_json` | JSON | |
| `independent_value_json` | JSON | |
| `comparison_status` | String | See statuses below |
| `tolerance_json` | JSON | |
| `explanation` | String | Nullable |
| `created_at` | DateTime | |

Statuses: `verified`, `mismatch`, `not_applicable`, `unverified`, `verification_error`.

## `cache_entries` (safe cache)

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key |
| `user_id` | UUID | FK → `users.id` |
| `dataset_id` | UUID | FK → `datasets.id` |
| `cache_key` | String(64) | Unique; SHA-256 of scoped components |
| `question_hash` | String(64) | |
| `dataset_version_hash` | String(64) | |
| `schema_version` | String | Nullable |
| `prompt_version` | String | |
| `model_id` | String | |
| `policy_version` | String | |
| `answer_json` | Text | Nullable |
| `verification_status` | String | Nullable |
| `hit_count` | Integer | |
| `created_at` | DateTime | |
| `expires_at` | DateTime | TTL |

Cache keys include user/dataset scope, dataset content hash, normalized question, schema/profile version, prompt version, model ID, and analysis policy version. Cache is never shared across users or datasets.
