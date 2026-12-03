# Threat model

## Scope

This threat model covers the DataPilot MVP as implemented: React frontend, FastAPI backend, PostgreSQL database, and Docker sandbox for code execution. It does not cover production deployment hardening beyond the documented MVP.

## Trust assumptions

- The sandbox image (`sandbox/Dockerfile`) and runner (`sandbox/runner.py`) are trusted application code, built and reviewed by the project maintainers.
- The Gemini API key is a server-side secret; it is never sent to the frontend.
- PostgreSQL runs on localhost only (Docker Compose port binding `127.0.0.1:5433`).
- Docker is available to the backend process for sandbox container management; the Docker socket is NOT mounted inside sandbox containers.

## Threats and mitigations

| Threat | Severity | Mitigation |
|--------|----------|------------|
| JWT forgery via empty signing key | Critical | `APP_SECRET_KEY` is required at startup (Pydantic validator raises if empty) |
| Prompt injection through CSV cell values in LLM prompts | High | CSV cell values are truncated, escaped (newlines/tabs), and limited before inclusion in prompts |
| CSRF on cookie-based auth | High | Double-submit cookie: CSRF cookie + `X-CSRF-Token` header validated on POST/PUT/DELETE |
| JWT lifetime tied to Gemini timeout | High | Dedicated `ACCESS_TOKEN_EXPIRE_MINUTES` setting, decoupled from `GEMINI_TIMEOUT_SECONDS` |
| Auth cookie sniffed in dev (no `secure` flag) | Medium | `secure=True` only in production; documented limitation for local HTTP dev |
| IP-based rate limiter shared behind proxy | Medium | Documented single-process assumption; no shared rate-limit store |
| Sandbox `fork`/`execve`/`open` syscalls | Medium | Seccomp profile denies `fork`, `vfork`, `execve`, `execveat`; PID and memory limits |
| Sandbox file inspection via `open`/`openat` | Medium | Read-only rootfs; non-root user; no-new-privileges |
| Cache entries stored plaintext in DB | Medium | Application-level encryption not implemented; documented residual risk |
| Stale cache after dataset deletion | Medium | Cache invalidation called on dataset deletion |
| CSV Content-Type not validated | Medium | Upload endpoint validates `Content-Type: text/csv` |
| SameSite=lax instead of strict | Low | Documented; state-changing ops are POST so `lax` is acceptable |
| No progressive account lockout | Low | Rate limiting per IP (5/min); no account-level lockout |
| No security audit logging | Low | Not implemented for MVP; documented |
| Dataset files unencrypted at rest | Low | Stored as plaintext under `./data/uploads`; documented residual risk |
| Execution logs store generated code | Low | Logs may contain derived column names; retention policy not implemented |

## Sandbox residual risks

Docker provides defense-in-depth, not a guarantee against container escape. The following residual risks remain:

- Container escape vulnerabilities in the Docker runtime/kernel are not mitigated by application code.
- Seccomp profiles are Linux-specific; behavior may differ on non-Linux hosts.
- Resource exhaustion (e.g., many concurrent containers) is bounded by `MAX_CONCURRENT_SANDBOX_JOBS` but not eliminated.

## What is NOT a threat in scope

- Multi-tenant isolation beyond user-scoped ownership (MVP is single-organization)
- Production-grade DDoS protection
- Hardware-level side-channel attacks

## Residual risks accepted for MVP

- No application-level encryption of cache entries or uploaded files
- No progressive account lockout
- No security audit logging
- Sandbox relies on Docker container isolation; Docker escape risks remain
