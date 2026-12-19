# Security Policy — KHARIZENT AI

## Supported Release
| Version | Status |
| :--- | :--- |
| `0.3.x` | Feature-frozen academic release (current) |

## Security Controls Summary
Full implementation details are maintained in [docs/SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md). Key controls include:

- **Password Security:** Argon2id password hashing via `argon2-cffi`.
- **Session Management:** Short-lived HS256 JWT access tokens (`30` min) with single-use rotating refresh tokens stored only as SHA-256 hashes in MongoDB.
- **User Isolation:** Every user-owned query, mutation, and delete scopes strictly to the authenticated `current_user.id`.
- **Database TLS:** MongoDB Atlas `mongodb+srv://` connections enforce CA certificate verification via `certifi.where()`. TLS validation is never disabled.
- **Upload Safety:** ResumeLens validates `.pdf` and `.docx` signatures and size limits (`5 MB`); resume-derived skills remain unverified claims.
- **Code Execution Safety:** CodeArena is strictly **practice-only** (`execution_enabled: false`). Arbitrary user Python code is never executed on the FastAPI host.
- **AI Privacy & Consent:** Gemini API calls run exclusively server-side, isolate untrusted input in structured delimiters, and execute only when `ai_processing_consent` is enabled.
- **Evidence Integrity:** Manual API requests cannot create system-verified competency records; hypothetical simulations (`FutureLab`, `Career Decision Comparator`) never mutate ProofVault or competency snapshots.
- **Secret Management:** Real `.env` files, credentials, tokens, private keys, and archives are excluded via `.gitignore`. Only placeholder templates (`.env.example`) belong in version control.

## Reporting a Vulnerability
If you identify a security issue in this repository:
1. Do **not** open a public issue containing real credentials, tokens, personal data, or exploitable payloads.
2. Contact the repository maintainer (**Kharizma A**) privately via GitHub (`https://github.com/kharizma23/kharizent-ai`).
3. Include affected component, reproduction steps, and potential impact.
