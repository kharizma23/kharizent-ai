# Algorithms & Deterministic Intelligence — KHARIZENT AI

## 1. Guiding Principle
KHARIZENT AI separates **deterministic scoring** from **LLM-generated explanation**. No numerical readiness, compatibility, or priority score is ever fabricated by a language model.

## 2. Evidence Weighting & Assessment Calibration (`twin-compat-v0.3`)
Implemented in `backend/app/algorithms/twin_engine.py` & enforced in `backend/app/repositories/evidence_repository.py`:
- `Assessment-supported` (system-graded only, `verified_by_system=True`): weight `1.00`, calibrated by distinct question coverage and item difficulty:
  - Distinct question coverage factor ($N_{\text{target}} = 4$, deduplicated by `question_id` so repeating identical questions never increases confidence):
    $$c(N) = \min\left(1.0,\ \frac{N}{4}\right), \qquad f_{\text{cov}}(N) = 0.35 + 0.65 \cdot c(N)$$
  - Difficulty multiplier: average of `Beginner=0.90`, `Intermediate=1.00`, `Advanced=1.05`.
  - Calibrated proficiency: $\text{round}(\text{raw\_accuracy} \times f_{\text{cov}}(N) \times f_{\text{diff}})$ clamped to $[0, 100]$, with explicit zero preservation ($\text{raw\_accuracy} = 0 \implies 0$; no arbitrary floor).
  - *Assumption & Limitation:* This is a transparent coverage-shrinkage heuristic assuming 4 distinct items indicate full topic coverage; it is not a psychometrically validated Item Response Theory (IRT) model.
- `Interview-supported` (InterviewLab rubric-evaluated only, `verified_by_system=True`): weight `0.90`
- `Project-supported` (manual submission `verified_by_system=False`): unverified claim (`0.00` toward `verified_level`; counts toward `claimed_level` only unless verified through an evaluation pipeline)
- `Certification` (manual submission `verified_by_system=False`): unverified claim (`0.00` toward `verified_level`)
- `Resume-mentioned` (`60` internal baseline weight; proficiency not assessed) & `Self-reported` (`55` / user self-assessment): weight `0.00` (`claimed_level` only; never overwritten by assessment scores)
- **AptiCore Separation:** Quantitative, Logical, and Verbal AptiCore sub-domains feed the 15% Aptitude readiness pillar cleanly without generating fake `Technical Communication & Analysis` skill proficiency.
- **Stable Role Benchmarks:** `compute_live_twin()` exposes fixed canonical `role_benchmarks` for the selected target role across Potential DNA Radar, GapMatrix, and Opportunity Radar, keeping additional assessed skills separate.

## 3. Career Compatibility Formula
For each of the 15 curated career roles in `backend/app/services/catalog_data.py`:
$$\text{Compatibility} = 0.75 \cdot V_{\text{cov}} + 0.15 \cdot C_{\text{align}} + 0.10 \cdot I_{\text{match}}$$
Where $V_{\text{cov}}$ is importance-weighted verified requirement coverage, $C_{\text{align}}$ is secondary claimed skill alignment, and $I_{\text{match}}$ is career-interest alignment.

## 4. NextMove Engine (`nextmove-v0.1-preview`)
Implemented in `backend/app/services/preview_service.py`:
$$\text{Priority} = 100 \times g_{\text{prereq}} \times \left(0.35 \cdot I + 0.35 \cdot G + 0.15 \cdot (1 - E_s) + 0.15 \cdot \min\left(1.0, \frac{8.0}{H}\right)\right)$$
Where $g_{\text{prereq}} = 1.0$ if prerequisite skills have $\ge 50\%$ verified proficiency, else $0.55$.

## 5. ResumeLens Traceable Extraction & Quality Rubric (`resume_extractor.py`)
- **URL/Email/Degree Masking & Boundary Matching:** Strips `https?://`, `www.`, emails, and degree-branch phrases (e.g., *Electronics and Communication*) before applying boundary-aware patterns (`(?<![A-Za-z0-9_.+#-])`), isolating punctuation-sensitive tokens (`C`, `C++`, `C#`, `.NET`, `Node.js`, `Next.js`) and rejecting generic words (`cloud`, `network`, `security`, `rest`, `communication`).
- **Explicit vs. Mapped Separation:** Explicit tools outside the 27-skill Twin taxonomy (e.g., `Java`, `C#`, `MATLAB`, `GitHub`, `Figma`) are displayed as visible explicit skills without entering Twin competency scoring; inferred associations are advisory only and never auto-synced.
- **Internal Quality Estimate Breakdown (Non-ATS):** Weighted rule-based score over Section Completeness (`40%`), Skill Density (`25%`), Action Verbs (`20%`), and Quantified Outcomes (`15%`).

## 6. RoleSync JD Matching & Readiness Index
- **RoleSync (`resume_service.py`, `resume_extractor.py`):** $0.75 \times \text{SkillCoverage}$ (verified $=1.0$, claimed-only $=0.4$) $+ 0.25 \times \text{TF-IDF Cosine Similarity}$.
  - **JD Requirement Extraction & Priority Classification:** `extract_jd_requirements()` uses punctuation-safe word-boundary matching (`Java` vs `JavaScript`, `C`/`C++`/`C#`, `SQL` vs `NoSQL`, `Git` vs `GitHub`, URL/email masking) and tracks JD section headers (`Required`/`Must Have` vs `Preferred`/`Nice to Have` vs `Unspecified`) so requirements carry explicit priority tags and source traceability (`matched_text`, `section`, `priority`).
  - **Alternative (`A or B`) Requirement Handling:** Explicitly stated alternatives (`FastAPI or Flask`, `PostgreSQL or MySQL`, `AWS or Azure`, `Docker or Podman`) are evaluated as a single unit rather than penalizing multiple mandatory requirements. If an option lies outside the 27-skill Twin catalog (e.g., `Flask` or `PostgreSQL`), the evaluation limitation is explicitly surfaced.
  - **Outside-Catalog Preservation:** Legitimate JD requirements outside the 27-skill taxonomy (`Kubernetes`, `Terraform`, `Java`, `Flask`, `Jenkins`, `Ansible`, `PostgreSQL`, AWS-specific services) are preserved separately under `outside_catalog_skills` and excluded from normalized Twin compatibility scoring.
  - **ProofVault Evidence Integrity:** Only system-generated Assessment and InterviewLab records confer verified credit ($1.0$); manual ProofVault projects, certifications, self-reported skills, and reviewed resume claims remain unverified ($0.4$). Compatibility is an internal preparation metric, not an ATS score or hiring probability.
  - **Stable Job Identity & Evaluation Versioning (`rolesync_repository.py`, `resume_service.py`):** Each comparison is uniquely keyed per `(user_id, comparison_key)` where `comparison_key = sha256(normalized_title + "---" + sha256(normalized_jd))`. Line-ending and harmless whitespace differences normalize identically while preserving case and symbols (`C#`, `C++`, `.NET`, `Node.js`); JD-less legacy rows use `legacy::<id>` so they never merge by title alone. Every evaluation hashes canonical Twin competencies, latest resume excerpt, `competency_snapshot_id`, and `algorithm_version` (`rolesync-jd-extractor-v2.1+rolesync-weighted-coverage-v1.0`) into `evaluation_input_fingerprint`: unchanged inputs return the existing version idempotently, whereas changed evidence or algorithm versions append an immutable version snapshot while preserving prior scores and `score_delta_from_previous`.
- **GrowthPulse Readiness (`intelligence.py`):** Technical 30%, Problem-Solving/Coding 25%, Aptitude 15%, Interview 15%, Resume/Projects 10%, Learning Progress 5%. Missing categories are excluded from normalization and scores are withheld when $<2$ categories have evidence.
- **FutureLab (`twin_engine.py`):** Clones the competency map in memory and applies hypothetical scores without writing to MongoDB. Effort assumption: $0.4$ hours per simulated proficiency point gained.
