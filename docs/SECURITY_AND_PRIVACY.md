# Security & Privacy Controls — KHARIZENT AI

## 1. Authentication & Credential Hygiene
- **Password Hashing:** Argon2id via `argon2-cffi` (`time_cost=2, memory_cost=65536, parallelism=2`).
- **JWT & Session Rotation:** Signed HS256 JWT access tokens (`30` minutes) paired with cryptographically random refresh tokens stored strictly as SHA-256 hashes in `refresh_sessions` with TTL expiration and single-use rotation. Frontend `apiClient.ts` automatically rotates expired access tokens once via single-flight refresh retry.
- **Secrets Isolation:** `backend/.env` is excluded by `.gitignore` (verified via `git check-ignore -v backend/.env`).
- **TLS Integrity:** MongoDB Atlas `mongodb+srv://` connections enforce CA certificate verification via `certifi.where()`. Certificate validation is never disabled.

## 2. User Data Isolation & Authorization
- Every user-owned query and delete filters strictly by authenticated `current_user.id`.
- Server-side RBAC dependency (`require_roles`) protects role-restricted endpoints.

## 3. Upload, Execution & AI Guardrails
- **ResumeLens:** Verifies `.pdf` (`%PDF` header) and `.docx` (`PK` archive signature) up to `5 MB`; extracted skills are recorded only as `Resume-mentioned`.
- **CodeArena:** Arbitrary user Python execution on the FastAPI server is disabled by design (`execution_enabled: false`).
- **Prompt Injection & Consent:** Untrusted text is isolated inside `<resume_data>` / `<answer>` delimiters; Gemini calls execute only when `ai_processing_consent == True`, with deterministic fallback if unavailable.
