# Academic Demonstration Script — KHARIZENT AI v0.3

**Product:** KHARIZENT AI — *Your potential. Decoded.*  
**Core Innovation:** Personal Career Digital Twin (`Kharizent Twin`)  
**Developer:** Kharizma A

---

## 1. Pre-Demo Preparation
1. Ensure Windows service **MongoDB** is running (`Get-Service MongoDB`).
2. Start the application from the repository root:
   ```powershell
   .\start-local.ps1
   ```
3. Verify health endpoint (`http://127.0.0.1:8000/api/v1/health`) returns `status: "ok"` and MongoDB `connected` on `kharizent_ai`.
4. Open `http://localhost:5173` in Chrome or Edge.
5. *(Optional fictional demo account)* Seed locally if not already present (localhost only, preserves existing accounts):
   ```powershell
   cd backend
   $env:DATABASE_MODE="local"
   .\.venv\Scripts\python.exe scripts\seed_local_demo.py
   ```
   Fictional demo credentials: `demo.student@kharizent-demo.com` / `DemoPass#2026`.

---

## 2. Complete 25-Step Faculty Demonstration Walkthrough

| Step | Action | Expected Output / Talking Point |
| :--- | :--- | :--- |
| 1 | Verify MongoDB service | `MongoDB` service `Running` on `127.0.0.1:27017` |
| 2 | Run `.\start-local.ps1` | Backend (`127.0.0.1:8000`) & Frontend (`localhost:5173`) start cleanly with `20` MongoDB indexes |
| 3 | Check `/api/v1/health` | JSON showing `database_mode: "local"`, `mongodb` connected, and explicit Gemini status |
| 4 | Open `http://localhost:5173` | Standalone landing page with KHARIZENT AI branding, hero, Sample Twin Preview, and CTA buttons |
| 5 | Access Demo / Sign in | `/demo` shows labeled sample preview; sign in with fictional demo account or register a new student |
| 6 | Explain Landing Page | Emphasize evidence-driven Career Digital Twin vs. generic chatbots |
| 7 | Demonstrate Dashboard | Readiness Index, Pillar Coverage vs. Role Skill Coverage, Potential DNA radar, NextMove Career Decision Trace |
| 8 | Explain Career Digital Twin (`/my-twin`) | Claimed vs. verified competency separation, calibrated proficiency, and **Twin Evolution Replay** |
| 9 | Upload a synthetic resume (`ResumeLens`) | PDF/DOCX parsing, explicit vs. mapped skills, traceability snippets, review-before-sync; skills stay `Resume-mentioned` (unverified) |
| 10 | Explore Career Compatibility (`Career Explorer`) | Switch target roles; observe deterministic compatibility, stable role benchmarks, and Opportunity Radar |
| 11 | Compare a JD (`RoleSync`) | Required/Preferred priorities, `A or B` alternatives, outside-catalog tools, duplicate prevention, version history |
| 12 | Run FutureLab Simulation | Non-mutating what-if simulation showing baseline, simulated fit, signed delta, and remaining gaps |
| 13 | Demonstrate Career Decision Comparator | Compare 3 hypothetical skill scenarios ranked by compatibility pts per user-estimated hour + explainable reasoning |
| 14 | Explain `BUG-30` Zero-Hour & Prerequisite Handling | `0h` allowed (`N/A (0h)`, `Excluded (0h)` rank, no division by zero); all-`0h` shows positive-hours notice; ties share `#1, #1, #3`; decimals (`1.5h`) accepted; blank/negative rejected; missing prerequisites flagged |
| 15 | Open SkillGenome | Interactive prerequisite graph + accessible list view with critical/partial/verified indicators |
| 16 | Generate PathForge Roadmap | Topological prerequisite-ordered milestones, linked CodeArena practice chips, recalculation on weekly hours change |
| 17 | Complete a Technical / AptiCore Assessment | Server-side scoring, confidence calibration (single `1/1` MCQ does not imply 100% mastery), domain separation |
| 18 | Demonstrate Evidence Updates | Watch ProofVault, Potential DNA, Readiness Index, and Twin Evolution Replay update automatically |
| 19 | Open CodeArena | **102 original validated Python problems** across 17 topics (`34/34/34`), search/filters/pagination, drafts, bookmarks, revisions, progressive hints, reference solutions, **Practice-Only** notice (no host execution) |
| 20 | Demonstrate InterviewLab | Non-responsive answer guard (`"I don't know"` → `0%`, no verified evidence) vs. substantive 6-criterion rubric feedback |
| 21 | Explain GrowthPulse | 6 weighted readiness pillars, measured `0%` vs. missing evidence (`null`), anti-inflation deduplicated project scoring |
| 22 | Open ProofVault | Distinct categories (`Verified Proficiency`, `Authenticated 0% Attempt`, `Limited Coverage`, `Unverified Claim`) + `Print Portfolio View`; confirm zero mutation from FutureLab |
| 23 | Generate Career Report | Download 5-page vector-charted PDF (`kharizent_twin_report.pdf`) and Markdown report with all 10 sections & `Page X of N` footers |
| 24 | Explain Limitations & Future Scope | Practice-only CodeArena (isolated container judge as future scope), 102 problems + bulk importer toward 1,000+, optional Gemini free-tier transient `503` fallback |
| 25 | Stop Application Safely | Run `.\stop-local.ps1` to stop only KHARIZENT launcher processes |

---

## 3. Verification Checklist (Manual Browser)
- [ ] Desktop (`1440px`), Tablet (`768px`), and Mobile (`390px`) responsive layout with no horizontal overflow or clipped controls.
- [ ] Light and Dark theme contrast across Dashboard, CodeArena, Copilot, ProofVault, FutureLab Comparator, and Settings.
- [ ] Profile & preference persistence across page refresh and logout/re-login.
- [ ] Settings Gemini check distinguishes `Configured (Unverified)` from `Verified Live`.
- [ ] FutureLab & Career Decision Comparator never mutate ProofVault or `competency_snapshots`.
