# Application Showcase — KHARIZENT AI v0.3

Authentic screenshots and architecture diagrams captured directly from the running **KHARIZENT AI v0.3** application using the fictional local demonstration account (`demo.student@kharizent-demo.com`).

> **Capture Methodology:** UI screenshots were collected via an isolated headless Google Chrome session (`playwright-core`, desktop `1920 × 1080`, mobile `390 × 844` at `2x` DPR). Screenshot collection verifies rendered visual presentation and is **not** represented as comprehensive automated browser regression testing. No personal user records, credentials, or tokens appear in any image.

---

## Core Experience & Dashboards

### Public Landing Page
Standalone product landing page with original branding, interactive preview tabs, and clear call-to-action flows.

![KHARIZENT AI Public Landing Page](assets/screenshots/landing-page.png)

### Personalized Career Intelligence Dashboard
Unified overview of Career Readiness Index, Pillar Coverage vs. Role Skill Coverage, Unique Verified Skills, Target Role Compatibility, Potential DNA Radar, Skill Gap Heatmap, Opportunity Radar, and NextMove Recommendations.

![Personalized Career Intelligence Dashboard](assets/screenshots/dashboard.png)

### My Career Twin
Profile-level Digital Twin summary distinguishing claimed skills from evidence-backed competencies, including chronological Twin Evolution Replay.

![My Career Twin Overview](assets/screenshots/my-career-twin.png)

---

## Career Intelligence & Gap Analysis

### Career Explorer
Multi-role compatibility evaluation with stable target-role benchmarks, Potential DNA radar, and prioritized GapMatrix.

![Career Explorer and Role Compatibility](assets/screenshots/career-explorer.png)

### Skill Gap Matrix
Tabular Potential DNA Matrix view contrasting claimed levels, verified proficiency, target role requirements, and additional assessed competencies kept outside the active role benchmark.

![Skill Gap Matrix View](assets/screenshots/skill-gap-matrix.png)

### ResumeLens
Punctuation-safe PDF/DOCX extraction separating explicit skills outside the catalog from mapped Twin competencies, with traceability snippets and review-before-sync controls.

![ResumeLens Extraction and Traceability](assets/screenshots/resumelens.png)

### RoleSync Job Description Analysis
Grouped, deduplicated JD compatibility evaluation showing `Required` vs. `Preferred` requirements, `A or B` alternatives, outside-catalog tools, score breakdown, and version history.

![RoleSync Job Description Comparison](assets/screenshots/rolesync.png)

---

## Simulation, Practice & Evidence Integrity

### FutureLab — Career Decision Comparator
Non-mutating comparison of up to three hypothetical skill-improvement scenarios ranked by compatibility points per user-estimated hour, demonstrating decimal input (`FastAPI`, `1.5h`, `+3.5 pts`, `2.333 pts/h`), prerequisite detection (`Missing: REST API Design`), comparative bar chart, explainable reasoning, and SkillGenome graph.

![Career Decision Comparator](assets/screenshots/career-decision-comparator.png)

### ProofVault & Career Proof Portfolio
Evidence ledger enforcing strict separation between verified proficiency (`14` records / `10` unique skills), limited coverage (`12`), assessed-at-zero (`3`), invalidated historical interview evidence, and unverified claims (`16`).

![ProofVault Evidence Integrity Ledger](assets/screenshots/proofvault.png)

### CodeArena Practice Workspace
Editable practice-only Python workspace (`str-01` Alphanumeric Palindrome Check) within the **102-problem** original catalog across 17 CS topics. Host-side execution is disabled by design.

![CodeArena Practice Workspace](assets/screenshots/codearena-workspace.png)

### GrowthPulse Readiness Analytics
Six weighted readiness pillars (`30% / 25% / 15% / 15% / 10% / 5%`), explicit pillar coverage notes, deduplicated anti-inflation project scoring, and longitudinal progression views.

![GrowthPulse Readiness Analytics](assets/screenshots/growthpulse.png)

---

## Theme & Responsive Layouts

### Dark Theme Dashboard
Consistent navy/indigo dark theme tokens across cards, charts, radar axes, and badges (`1920 × 1080`).

![Dark Theme Dashboard](assets/screenshots/dark-dashboard.png)

### Responsive Mobile Interface (`390 × 844`)
Collapsed mobile navigation, readable typography, and stacked KPI cards with no horizontal overflow.

<p align="center">
  <img src="assets/screenshots/responsive-mobile.png" alt="Responsive Mobile Dashboard" width="340" />
</p>

---

## Technical Architecture & Workflow Diagrams

- [Overall Client–Server Architecture](assets/diagrams/client-server-architecture.svg)
- [Eight-Stage Career Digital Twin Feedback Loop](assets/diagrams/digital-twin-feedback-loop.svg)
- [Evidence-to-Competency Scoring Workflow](assets/diagrams/evidence-to-competency-workflow.svg)
- [Career Compatibility & Recommendation Workflow](assets/diagrams/career-compatibility-workflow.svg)
- [FutureLab & Career Decision Comparator Non-Mutating Workflow](assets/diagrams/futurelab-non-mutating-workflow.svg)
- [MongoDB Collection Relationship Diagram](assets/diagrams/mongodb-collection-relationships.svg)
