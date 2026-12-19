"""
Intent-aware deterministic Career Copilot intelligence grounded strictly in live
authenticated-user Twin, GrowthPulse, ProofVault, PathForge, Assessment, and InterviewLab data.
Supports exact requested item counts (e.g., top-3, top-five), multi-intent queries,
learning-plan generation with hours/prerequisites/checkpoints, and structured formatting.
Never fabricates metrics or guarantees employment.
"""

import re
from typing import Any, Dict, List, Optional

_WORD_TO_NUM = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}

_COUNT_PATTERNS = (
    re.compile(r"\btop[\s-]+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b", re.IGNORECASE),
    re.compile(r"\bfirst[\s-]+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b", re.IGNORECASE),
    re.compile(r"\bbest[\s-]+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b", re.IGNORECASE),
    re.compile(
        r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+"
        r"(?:top\s+|main\s+|priority\s+|recommended\s+|key\s+|best\s+)?"
        r"(?:roles?|career\s+paths?|jobs?|gaps?|skills?|steps?|actions?|moves?|milestones?|items?|recommendations?|priorities|topics?)\b",
        re.IGNORECASE,
    ),
)

_INTENT_RULES: List[tuple[str, tuple[str, ...]]] = [
    (
        "score_calculation",
        (
            "how is",
            "how are",
            "calculated",
            "calculate",
            "formula",
            "methodology",
            "weight",
            "weights",
            "calibration",
            "calibrated",
            "why is my score",
            "why is readiness",
            "explained",
        ),
    ),
    (
        "readiness",
        (
            "readiness",
            "ready",
            "coverage",
            "withheld",
            "pillar",
            "pillars",
            "growthpulse",
            "overall score",
        ),
    ),
    (
        "skill_gaps",
        (
            "gap",
            "gaps",
            "missing",
            "weak",
            "weakness",
            "lacking",
            "improve",
            "deficit",
            "focus",
        ),
    ),
    (
        "verified_skills",
        (
            "verified",
            "claimed",
            "demonstrated",
            "potential dna",
            "proficiency",
            "unverified",
            "skills",
            "skill",
        ),
    ),
    (
        "role_compatibility",
        (
            "role",
            "roles",
            "compatibility",
            "fit",
            "match",
            "career",
            "job",
            "jobs",
            "rolesync",
            "opportunity radar",
        ),
    ),
    (
        "learning_plan",
        (
            "learning plan",
            "study plan",
            "prep plan",
            "preparation plan",
            "weekly plan",
            "week plan",
            "7-day plan",
            "7 day plan",
            "14-day plan",
            "30-day plan",
            "study schedule",
            "how should i prepare",
            "how to prepare",
            "action plan",
            "schedule",
        ),
    ),
    (
        "learning_roadmap",
        (
            "roadmap",
            "pathforge",
            "next move",
            "nextmove",
            "learn next",
            "study",
            "plan",
            "prerequisite",
            "prerequisites",
            "action",
            "what should i do",
            "recommend",
            "recommendations",
            "steps",
        ),
    ),
    (
        "assessments",
        (
            "assessment",
            "assessments",
            "apticore",
            "aptitude",
            "technical test",
            "quiz",
            "mcq",
            "test",
            "tests",
            "accuracy",
        ),
    ),
    (
        "interview_performance",
        (
            "interview",
            "interviews",
            "interviewlab",
            "mock",
            "rubric",
            "behavioral",
        ),
    ),
    (
        "project_evidence",
        (
            "project",
            "projects",
            "proofvault",
            "portfolio",
            "certificate",
            "certification",
            "resume",
            "resumelens",
            "evidence",
        ),
    ),
]


def extract_requested_count(question: str, default: int = 3, maximum: int = 10) -> tuple[int, bool]:
    """
    Parse explicit item counts requested by the user (e.g., 'top 3', 'top five', '5 roles').
    Returns (count, was_explicitly_requested).
    """
    for pat in _COUNT_PATTERNS:
        m = pat.search(question)
        if m:
            raw = m.group(1).lower()
            val = int(raw) if raw.isdigit() else _WORD_TO_NUM.get(raw, default)
            return max(1, min(maximum, val)), True
    return default, False


def detect_copilot_intents(question: str) -> List[str]:
    """Detect one or more Career Copilot domain intents deterministically from question text."""
    q = f" {question.strip().lower()} "
    hits: List[str] = []
    for intent, keywords in _INTENT_RULES:
        for kw in keywords:
            if " " in kw or "-" in kw:
                if kw in q:
                    hits.append(intent)
                    break
            elif re.search(rf"\b{re.escape(kw)}\b", q):
                hits.append(intent)
                break

    if not hits:
        return ["overview"]

    ordered: List[str] = []
    for h in hits:
        # Avoid duplicating generic learning_roadmap when explicit learning_plan already matched
        if h == "learning_roadmap" and "learning_plan" in ordered:
            continue
        if h not in ordered:
            ordered.append(h)
    return ordered[:4]


def build_deterministic_copilot_reply(
    *,
    question: str,
    gp: Dict[str, Any],
    twin: Dict[str, Any],
    evidence_docs: List[Dict[str, Any]],
    attempts: List[Dict[str, Any]],
    interviews: List[Dict[str, Any]],
    ai_consent: bool,
    ai_status: str,
    roadmap: Optional[Dict[str, Any]] = None,
    weekly_learning_hours: int = 8,
) -> Dict[str, Any]:
    """Generate an intent-aware, structured, evidence-traceable deterministic Copilot response."""
    intents = detect_copilot_intents(question)
    req_count, explicit_count = extract_requested_count(question, default=3, maximum=10)
    role_title = twin.get("target_role_title") or "Target Role"
    target_role_slug = twin.get("target_role_slug") or ""

    comps = twin.get("competencies") or []
    verified_comps = [c for c in comps if c.get("verified_level", 0) > 0]
    assessed_zero = [c for c in comps if c.get("verified_level", 0) == 0 and c.get("is_assessed")]
    unverified_only = [c for c in comps if c.get("verified_level", 0) == 0 and not c.get("is_assessed")]

    gaps = twin.get("gap_matrix") or []
    next_moves = twin.get("next_moves") or []
    role_recs = twin.get("role_recommendations") or []
    target_rec = next(
        (r for r in role_recs if r.get("role_slug") == target_role_slug),
        role_recs[0] if role_recs else None,
    )
    compat_pct = target_rec.get("compatibility_score") if target_rec else None

    readiness = gp.get("overall_readiness_index")
    readiness_str = f"{readiness}%" if readiness is not None else "Withheld (<2 readiness pillars assessed)"
    pillar_cov = gp.get("evidence_coverage_pct", 0.0)
    skill_cov = gp.get("skill_verification_coverage_pct", 0.0)
    missing_pillars = gp.get("missing_categories") or []

    verified_evs = [
        e
        for e in evidence_docs
        if e.get("is_verified_source")
        and e.get("applies_to_technical_competency", True)
        and int(e.get("proficiency_score") or 0) > 0
    ]
    zero_evs = [
        e
        for e in evidence_docs
        if e.get("is_verified_source")
        and e.get("applies_to_technical_competency", True)
        and int(e.get("proficiency_score") or 0) == 0
    ]
    project_evs = [e for e in evidence_docs if e.get("evidence_source") == "Project-supported"]
    cert_evs = [e for e in evidence_docs if e.get("evidence_source") == "Certification"]
    resume_evs = [e for e in evidence_docs if e.get("evidence_source") == "Resume-mentioned"]

    sections: List[str] = []
    trace_sources: List[str] = []
    links: List[Dict[str, str]] = []

    def _add_link(label: str, to: str) -> None:
        if all(item["to"] != to for item in links):
            links.append({"label": label, "to": to})

    for intent in intents:
        if intent == "score_calculation":
            pillar_lines: List[str] = []
            for c in gp.get("components") or []:
                score_txt = f"{c['score']}% (measured)" if c["score"] is not None else "Missing — excluded from normalization"
                pillar_lines.append(f"- **{c['label']} ({c['weight_pct']}%):** {score_txt}")
            pillar_bullets = "\n".join(pillar_lines)
            sections.append(
                f"### Scoring Calculation Breakdown ({role_title})\n"
                f"Your **Career Readiness Index** ({readiness_str}) normalizes only non-missing GrowthPulse pillars "
                f"across active Pillar Coverage ({pillar_cov}%):\n"
                f"{pillar_bullets}\n\n"
                f"- **Confidence Calibration:** MCQ accuracy is scaled by coverage factor `(0.35 + 0.65 × min(1, distinct_questions/4)) × difficulty`, so 0% stays 0%.\n"
                f"- **Role Compatibility ({role_title}: {compat_pct}%):** Combines 75% weighted verified coverage, 15% claimed alignment, and 10% interest alignment."
            )
            trace_sources.append(f"GrowthPulse Readiness: {readiness_str} (Pillar Coverage {pillar_cov}%)")
            trace_sources.append(f"Role Compatibility ({role_title}): {compat_pct}%")
            _add_link("View GrowthPulse Breakdown", "/intelligence?tab=growthpulse")
            _add_link("Inspect Potential DNA Matrix", "/twin-core?tab=explorer")

        elif intent == "readiness":
            sections.append(
                f"### Readiness & Coverage Summary ({role_title})\n"
                f"- **Career Readiness Index:** {readiness_str} (internal preparation indicator, not a hiring probability).\n"
                f"- **GrowthPulse Pillar Coverage:** {pillar_cov}% (missing pillars: {', '.join(missing_pillars) or 'None'}).\n"
                f"- **Target-Role Skill Verification Coverage:** {skill_cov}% ({len(verified_comps)} demonstrated verified skill(s)).\n"
                f"- **Target Role Compatibility ({role_title}):** {compat_pct if compat_pct is not None else 'N/A'}%.\n\n"
                "Missing assessment categories are withheld from readiness normalization rather than treated as zero."
            )
            trace_sources.append(f"Readiness Index: {readiness_str}")
            trace_sources.append(f"Pillar Coverage: {pillar_cov}% | Skill Coverage: {skill_cov}%")
            _add_link("Open GrowthPulse Analytics", "/intelligence?tab=growthpulse")
            _add_link("Take Technical Assessment", "/assessments?tab=technical")

        elif intent == "skill_gaps":
            k = req_count if explicit_count else min(4, len(gaps))
            chosen_gaps = gaps[:k]
            if chosen_gaps:
                gap_lines = "\n".join(
                    f"{i + 1}. **{g['skill_name']}** — Verified {g['current_verified']}% vs Benchmark {g['required_level']}% "
                    f"(Gap: -{g['gap_magnitude']} pts | Role Weight: {round(g['importance'] * 100)}% | "
                    f"{'Prerequisites met' if g.get('prerequisites_met', True) else 'Prerequisites unmet'})"
                    for i, g in enumerate(chosen_gaps)
                )
                note = (
                    f"Showing all {len(chosen_gaps)} available gap(s) (requested {req_count})."
                    if explicit_count and len(chosen_gaps) < req_count
                    else ""
                )
                sections.append(
                    f"### Priority Skill Gaps for {role_title} ({len(chosen_gaps)})\n"
                    f"{gap_lines}"
                    + (f"\n\n*{note}*" if note else "")
                )
                for g in chosen_gaps[:4]:
                    trace_sources.append(f"GapMatrix: {g['skill_name']} ({g['current_verified']}%/{g['required_level']}%)")
            else:
                sections.append(f"### Priority Skill Gaps\nNo open skill gaps remain below benchmark for {role_title}.")
            _add_link("View GapMatrix & Radar", "/twin-core?tab=explorer")
            _add_link("Open PathForge Roadmap", "/pathforge")

        elif intent == "verified_skills":
            k = req_count if explicit_count else 6
            shown_v = verified_comps[:k]
            v_str = "\n".join(
                f"- **{c['skill_name']}:** {c['verified_level']}% ({c.get('confidence_label', 'Assessed')})"
                for c in shown_v
            ) or "- None yet"
            z_str = ", ".join(f"{c['skill_name']} (0% raw)" for c in assessed_zero) or "None"
            u_str = ", ".join(f"{c['skill_name']} (claimed {c['claimed_level']}%)" for c in unverified_only[:6]) or "None"
            sections.append(
                f"### Skill Verification Ledger ({role_title})\n"
                f"**Demonstrated Verified Skills ({len(verified_comps)} total"
                + (f", showing {len(shown_v)}" if explicit_count else "")
                + "):**\n"
                f"{v_str}\n\n"
                f"- **Authenticated 0% Attempts — Needs Practice ({len(assessed_zero)}):** {z_str} (NOT verified proficiency).\n"
                f"- **Unverified Claims Only ({len(unverified_only)}):** {u_str}."
            )
            for ev in verified_evs[:3]:
                trace_sources.append(f"ProofVault Verified: {ev['skill_name']} ({ev['artifact_title']})")
            for ev in zero_evs[:2]:
                trace_sources.append(f"ProofVault Assessed 0%: {ev['skill_name']} ({ev['artifact_title']})")
            _add_link("Open ProofVault Ledger", "/twin-core?tab=proofvault")
            _add_link("Verify via Technical Assessment", "/assessments?tab=technical")

        elif intent == "role_compatibility":
            k = req_count if explicit_count else min(5, len(role_recs))
            shown_roles = role_recs[:k]
            role_lines = "\n".join(
                f"{i + 1}. **{r['role_title']}** — {r['compatibility_score']}% compatibility "
                f"(Verified Fit: {r['verified_coverage_pct']}%, Claimed Align: {r['claimed_alignment_pct']}%)"
                for i, r in enumerate(shown_roles)
            ) or "No curated roles loaded."
            sections.append(
                f"### Top {len(shown_roles)} Career Roles Aligned to Your Twin\n"
                f"Your active target role **{role_title}** stands at **{compat_pct if compat_pct is not None else 'N/A'}%** "
                f"(Skill Verification Coverage: {skill_cov}%).\n\n"
                f"{role_lines}\n\n"
                "Compatibility reflects curriculum benchmark alignment and ProofVault evidence — not hiring probabilities."
            )
            for r in shown_roles[:4]:
                trace_sources.append(f"Opportunity Radar: {r['role_title']} {r['compatibility_score']}%")
            _add_link("Explore All 15 Roles", "/twin-core?tab=explorer")
            _add_link("Compare Job Description (RoleSync)", "/career-prep?tab=rolesync")

        elif intent == "learning_plan":
            milestones = (roadmap or {}).get("milestones") or []
            hrs_per_wk = int((roadmap or {}).get("weekly_learning_hours") or weekly_learning_hours or 8)
            k = req_count if explicit_count else min(4, max(len(milestones), len(next_moves)))
            if milestones:
                shown = milestones[:k]
                total_plan_hrs = round(sum(float(m.get("estimated_effort_hours") or 0) for m in shown), 1)
                plan_weeks = round(total_plan_hrs / max(1, hrs_per_wk), 1)
                plan_lines = "\n".join(
                    f"{i + 1}. **{m['skill_name']}** ({m.get('target_weeks', 'TBD')}, ~{m['estimated_effort_hours']}h | Priority {m['priority_score']})\n"
                    f"   - *Prerequisites:* {'Met' if m.get('prerequisites_met', True) else 'Complete first: ' + ', '.join(m.get('missing_prerequisites') or [])}\n"
                    f"   - *Practice Task:* {m['practice_task']}\n"
                    f"   - *Verification Checkpoint:* {m['verification_checkpoint']}"
                    for i, m in enumerate(shown)
                )
                sections.append(
                    f"### Personalized Learning Plan — {role_title} ({hrs_per_wk}h/week)\n"
                    f"Estimated effort for these **{len(shown)} priority milestone(s)**: **~{total_plan_hrs}h (~{plan_weeks} weeks)**.\n\n"
                    f"{plan_lines}\n\n"
                    "Mastery requires passing verified Technical Assessments or substantive InterviewLab evaluations — not manual checkboxes."
                )
                for m in shown[:3]:
                    trace_sources.append(f"PathForge Plan: {m['skill_name']} (~{m['estimated_effort_hours']}h)")
            elif next_moves:
                shown_moves = next_moves[:k]
                total_h = round(sum(float(m.get("estimated_effort_hours") or 0) for m in shown_moves), 1)
                move_lines = "\n".join(
                    f"{i + 1}. **{m['skill_name']}** (~{m['estimated_effort_hours']}h | Priority {m['priority_score']}) — "
                    f"Prerequisites: {'Met' if m['prerequisites_met'] else ', '.join(m.get('missing_prerequisites') or [])}. "
                    f"Verify via Technical Assessment or InterviewLab."
                    for i, m in enumerate(shown_moves)
                )
                sections.append(
                    f"### Personalized Learning Plan — {role_title} ({hrs_per_wk}h/week, ~{total_h}h)\n{move_lines}"
                )
            else:
                sections.append(
                    f"### Personalized Learning Plan\nAll benchmark competencies for {role_title} currently meet target thresholds."
                )
            _add_link("Open PathForge Roadmap", "/pathforge")
            _add_link("Practice in CodeArena", "/assessments?tab=codearena")

        elif intent == "learning_roadmap":
            k = req_count if explicit_count else min(3, len(next_moves))
            if next_moves:
                shown_moves = next_moves[:k]
                moves_str = "\n".join(
                    f"{idx + 1}. **{m['action_title']}** (Priority {m['priority_score']}, ~{m['estimated_effort_hours']}h, "
                    f"{'prerequisites met' if m['prerequisites_met'] else 'blocked by ' + ', '.join(m.get('missing_prerequisites') or [])})"
                    for idx, m in enumerate(shown_moves)
                )
                sections.append(
                    f"### NextMove & PathForge Roadmap ({role_title})\n"
                    f"{moves_str}"
                )
                for m in shown_moves[:3]:
                    trace_sources.append(f"NextMove Priority {m['priority_score']}: {m['skill_name']}")
            else:
                sections.append(f"### NextMove Roadmap\nAll benchmark competencies for {role_title} currently meet target thresholds.")
            _add_link("Open PathForge Roadmap", "/pathforge")
            _add_link("Simulate Gains in FutureLab", "/futurelab?tab=simulator")

        elif intent == "assessments":
            tech_list = [a for a in attempts if a.get("track") == "technical"]
            apt_list = [a for a in attempts if a.get("track") == "apticore"]
            doms = gp.get("apticore_domains") or {}
            dom_str = ", ".join(
                f"{k.title()}: {v.get('accuracy_pct')}% ({v.get('correct')}/{v.get('total')})"
                for k, v in doms.items()
            )
            tech_summary = (
                f"{len(tech_list)} attempt(s), latest {tech_list[0]['accuracy_pct']}% ({tech_list[0]['correct_count']}/{tech_list[0]['total_questions']})"
                if tech_list
                else "No Technical Assessments completed yet"
            )
            apt_summary = (
                f"{len(apt_list)} attempt(s), latest {apt_list[0]['accuracy_pct']}% ({apt_list[0]['correct_count']}/{apt_list[0]['total_questions']})"
                + (f" [{dom_str}]" if dom_str else "")
                if apt_list
                else "No AptiCore diagnostics completed yet"
            )
            sections.append(
                "### Assessment Performance Summary\n"
                f"- **Technical Assessment:** {tech_summary}.\n"
                f"- **AptiCore Aptitude:** {apt_summary}.\n\n"
                "Zero-score topics remain marked as *Assessed — Needs Practice* rather than verified proficiency."
            )
            if tech_list:
                trace_sources.append(f"Technical Assessment: {tech_list[0]['correct_count']}/{tech_list[0]['total_questions']} ({tech_list[0]['accuracy_pct']}%)")
            if apt_list:
                trace_sources.append(f"AptiCore Diagnostic: {apt_list[0]['correct_count']}/{apt_list[0]['total_questions']} ({apt_list[0]['accuracy_pct']}%)")
            _add_link("Take Technical Assessment", "/assessments?tab=technical")
            _add_link("Take AptiCore Diagnostic", "/assessments?tab=apticore")

        elif intent == "interview_performance":
            scored = [i for i in interviews if i.get("overall_score") is not None]
            if scored:
                latest = scored[0]
                non_sub_cnt = sum(
                    1
                    for sess in scored
                    for r in (sess.get("responses") or [])
                    if r.get("evaluation", {}).get("is_substantive") is False
                )
                extra_note = (
                    f"\n- **Integrity Guard:** {non_sub_cnt} non-responsive/0% answer(s) were excluded from verified skill proof."
                    if non_sub_cnt > 0
                    else ""
                )
                sections.append(
                    "### InterviewLab Performance\n"
                    f"- **Evaluated Sessions:** {len(scored)}\n"
                    f"- **Latest Session:** {latest.get('target_role_title')} ({latest.get('interview_type')}) scored **{latest.get('overall_score')}%**.{extra_note}"
                )
                trace_sources.append(f"InterviewLab: {latest.get('target_role_title')} {latest.get('overall_score')}%")
            else:
                sections.append(
                    "### InterviewLab Performance\n"
                    "No evaluated interview responses recorded yet. Complete a Technical, Behavioral, or HR mock session "
                    "with substantive answers to evaluate rubric clarity and verify competency."
                )
            _add_link("Open InterviewLab", "/intelligence?tab=interview")

        elif intent == "project_evidence":
            sections.append(
                "### ProofVault & Resume Claims Summary\n"
                f"- **Manual Project Entries:** {len(project_evs)}\n"
                f"- **Certification Claims:** {len(cert_evs)}\n"
                f"- **Resume-Mentioned Claims:** {len(resume_evs)}\n\n"
                f"Per KHARIZENT AI evidence integrity rules, projects, certifications, and resumes remain **Unverified Claims** "
                f"and do NOT increase your {len(verified_comps)} demonstrated verified skill(s); complete Technical Assessments "
                "or substantive InterviewLab evaluations to verify competency."
            )
            trace_sources.append(f"ProofVault: {len(verified_evs)} Verified vs {len(project_evs) + len(cert_evs) + len(resume_evs)} Unverified Claims")
            _add_link("Manage ProofVault", "/twin-core?tab=proofvault")
            _add_link("Open ResumeLens", "/career-prep?tab=resumelens")

        else:
            top_gap_names = ", ".join(g["skill_name"] for g in gaps[:3]) or "none"
            sections.append(
                f"### Kharizent Twin Overview ({role_title})\n"
                f"- **Career Readiness Index:** {readiness_str} (Pillar Coverage: {pillar_cov}%)\n"
                f"- **Target Role Compatibility:** {compat_pct if compat_pct is not None else 'N/A'}% (Skill Verification Coverage: {skill_cov}%)\n"
                f"- **Verified Skills:** {len(verified_comps)} | **Priority Gaps:** {top_gap_names}\n\n"
                "Ask for your top-3/top-5 gaps or roles, a personalized learning plan, readiness calculation, assessments, interviews, or ProofVault evidence."
            )
            trace_sources.append(f"Readiness: {readiness_str} | Pillar Coverage: {pillar_cov}%")
            trace_sources.append(f"Role Compatibility ({role_title}): {compat_pct}%")
            _add_link("Open Dashboard", "/dashboard")
            _add_link("Open PathForge", "/pathforge")

    next_step = (
        next_moves[0]["action_title"]
        if next_moves
        else "Complete an AptiCore or Technical Assessment to expand verified evidence coverage."
    )

    _ = (ai_consent, ai_status)
    return {
        "answer": "\n\n".join(sections),
        "referenced_metrics": trace_sources[:6]
        or [
            f"Readiness: {readiness_str}",
            f"Pillar Coverage: {pillar_cov}%",
            f"Role Compatibility ({role_title}): {compat_pct}%",
        ],
        "recommended_next_step": next_step,
        "detected_intents": intents,
        "requested_count": req_count if explicit_count else None,
        "suggested_links": links[:4],
    }
