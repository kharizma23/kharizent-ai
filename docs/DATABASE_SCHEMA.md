# Database Schema — KHARIZENT AI

**Database:** MongoDB Atlas (`kharizent_ai`, cluster `kharizent-cluster`)  
**Connection & Index Initialization:** `backend/app/database/mongodb.py` (`MongoDBManager.ensure_indexes`, `ensure_collection_index`)

## Active Collections & Verified Indexes

| Collection | Purpose | Indexes Created |
| :--- | :--- | :--- |
| `users` | Account credentials (Argon2id hash), role, active & onboarding flags | `uq_users_email` (unique on `email`) |
| `refresh_sessions` | SHA-256 hashed refresh tokens & revocation status | `uq_refresh_token_hash` (unique), `ttl_refresh_expires` (TTL), `idx_refresh_user` |
| `student_profiles` | Academic background, target role, career interests, baseline skills, AI consent | `uq_profile_user` (unique on `user_id`) |
| `skill_evidence` | ProofVault records distinguishing claimed vs. verified sources | `idx_evidence_user_skill` (`user_id`, `skill_id`) |
| `career_recommendations` | Stored role-compatibility evaluations | `idx_recommendations_user_time` (`user_id`, `created_at` desc) |
| `resumes` | Uploaded resume text preview & structured diagnostics | `idx_resumes_user_time` (`user_id`, `created_at` desc) |
| `resume_analyses` | ResumeLens section, skill, and writing analysis snapshots | Scoped by `user_id` |
| `job_match_results` | RoleSync compatibility & TF-IDF match history | `idx_job_matches_user_time` (`user_id`, `created_at` desc) |
| `learning_roadmaps` | PathForge prerequisite-ordered learning milestones | `idx_roadmaps_user_role_slug` (`user_id`, `target_role_slug`) |
| `assessment_attempts` | AptiCore & Technical assessment attempts and accuracy | `idx_assessments_user_time` (`user_id`, `created_at` desc) |
| `interview_sessions` | InterviewLab questions, transcripts, and 6-criteria rubric scores | `idx_interviews_user_time` (`user_id`, `created_at` desc) |
| `readiness_snapshots` | GrowthPulse Career Readiness Index historical trend | `idx_readiness_user_time` (`user_id`, `created_at` desc) |
| `competency_snapshots` | Chronological Twin evolution triggered on evidence/assessment events | `idx_competency_user_time` (`user_id`, `created_at` desc) |
| `ai_conversations` | Grounded Career Copilot Q&A audit trail | Scoped by `user_id` |

## Index Migration & Conflict-Safety Policy
- **Canonical Roadmap Field:** `target_role_slug` is used uniformly across `student_profiles`, `learning_roadmaps`, `interview_sessions`, and `competency_snapshots`.
- **Legacy Atlas Index Preservation (`learning_roadmaps.idx_roadmaps_user_role`):** An earlier Phase 2 index named `idx_roadmaps_user_role` (`user_id: 1, target_role_id: 1`) existed on Atlas. Rather than dropping it destructively, `MongoDBManager.ensure_indexes()` creates the canonical replacement index `idx_roadmaps_user_role_slug` (`user_id: 1, target_role_slug: 1`) and `ensure_collection_index()` automatically falls back to `{name}_v2` for any future key-spec mismatch without deleting existing indexes or user data.
- **Non-Retryable Schema Errors:** `OperationFailure` (e.g., code 86 `IndexKeySpecsConflict`) is explicitly excluded from `TRANSIENT_MONGO_ERRORS` so permanent schema mismatches fail fast and are never retried as network outages.
