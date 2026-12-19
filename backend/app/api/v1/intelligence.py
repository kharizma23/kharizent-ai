from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel, Field
from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database

from app.ai.gemini_client import AI_TEMPORARY_UNAVAILABLE_MESSAGE, GeminiProvider
from app.algorithms.pathforge import generate_adaptive_roadmap
from app.algorithms.twin_engine import compute_live_twin
from app.repositories.evidence_repository import EvidenceRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.auth import UserPublic
from app.security.dependencies import get_current_user, get_db
from app.services.copilot_service import (
    build_deterministic_copilot_reply,
    detect_copilot_intents,
)
from app.services.history_service import list_competency_history
from app.services.report_pdf import _portfolio_status_label, build_twin_pdf_report

router = APIRouter(prefix="/intelligence", tags=["GrowthPulse, Readiness & Career Copilot"])

READINESS_WEIGHTS = {
    "technical_competency": 0.30,
    "problem_solving_coding": 0.25,
    "aptitude": 0.15,
    "interview_performance": 0.15,
    "resume_and_projects": 0.10,
    "learning_progress": 0.05,
}


class CopilotQuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1200)
    session_id: str = Field(default="default", min_length=1, max_length=64)


class CopilotStructuredReply(BaseModel):
    answer: str = Field(max_length=1400)
    referenced_metrics: List[str] = Field(default_factory=list, max_length=6)
    recommended_next_step: str = Field(max_length=300)


def _compute_growthpulse(
    user_id: str,
    db: Database,
    email: str = "",
    full_name: str = "",
) -> Dict[str, Any]:
    profile = ProfileRepository(db).ensure_initial_profile(
        user_id=user_id, email=email, full_name=full_name
    )
    evidence_docs = EvidenceRepository(db).list_for_user(user_id)
    twin = compute_live_twin(
        user_id=user_id,
        target_role_slug=profile.get("target_role_slug") or "backend-engineer",
        career_interests=profile.get("career_interests", []),
        self_reported_skills=profile.get("self_reported_skills", []),
        evidence_docs=evidence_docs,
    )

    attempts = list(
        db.assessment_attempts.find({"user_id": user_id}, {"_id": 0}).sort("created_at", DESCENDING)
    )
    interviews = list(
        db.interview_sessions.find({"user_id": user_id}, {"_id": 0}).sort("created_at", DESCENDING)
    )
    resumes = list(db.resumes.find({"user_id": user_id}, {"_id": 0}).sort("created_at", DESCENDING))

    tech_attempts = [a for a in attempts if a.get("track") == "technical"]
    apt_attempts = [a for a in attempts if a.get("track") == "apticore"]
    completed_interviews = [
        i
        for i in interviews
        if i.get("overall_score") is not None
    ]
    # Deduplicate unverified manual projects by normalized (title, skill_id) so repeated claims cannot inflate score
    raw_project_evidence = [
        e
        for e in evidence_docs
        if e.get("evidence_source") == "Project-supported"
        and e.get("audit_status") != "invalidated_by_interview_guard"
    ]
    unique_project_keys = {
        (
            " ".join(str(e.get("artifact_title") or "").lower().split()),
            str(e.get("skill_id") or "").lower(),
        )
        for e in raw_project_evidence
    }
    unique_projects_count = len(unique_project_keys)

    # Individual component scores (None when no evidence exists - never punish missing assessments as 0!)
    assessed_comps = [c.verified_level for c in twin.competencies if c.is_assessed]
    verified_comps = [c.verified_level for c in twin.competencies if c.verified_level > 0]
    technical_score = (
        round(sum(assessed_comps) / len(assessed_comps), 1)
        if assessed_comps
        else round(sum(a["accuracy_pct"] for a in tech_attempts) / len(tech_attempts), 1)
        if tech_attempts
        else None
    )

    dsa_comp = next((c for c in twin.competencies if c.skill_id == "dsa" and c.is_assessed), None)
    coding_score = float(dsa_comp.verified_level) if dsa_comp else None

    aptitude_score = (
        round(sum(a["accuracy_pct"] for a in apt_attempts) / len(apt_attempts), 1)
        if apt_attempts
        else None
    )
    apticore_domains: Dict[str, Dict[str, Any]] = {}
    if apt_attempts and isinstance(apt_attempts[0].get("domain_breakdown"), dict):
        apticore_domains = apt_attempts[0]["domain_breakdown"]
    interview_score = (
        round(sum(i["overall_score"] for i in completed_interviews) / len(completed_interviews), 1)
        if completed_interviews
        else None
    )

    resume_quality = (
        float(resumes[0]["analysis"]["internal_quality_estimate"]) if resumes else None
    )
    # Bounded, anti-inflation scoring: never invent a 50.0 default resume score, and cap
    # unique unverified manual projects at 25.0 pts (repeated identical projects add 0 pts).
    project_component = min(25.0, unique_projects_count * 8.0)
    if resume_quality is not None:
        resume_project_score: float | None = round(min(100.0, resume_quality * 0.65 + project_component), 1)
    elif unique_projects_count > 0:
        resume_project_score = round(project_component, 1)
    else:
        resume_project_score = None

    learning_progress_score = (
        round(
            (sum(1 for lvl in assessed_comps if lvl >= 65) / max(1, len(twin.competencies)))
            * 100.0,
            1,
        )
        if assessed_comps
        else None
    )

    role_benchmarks = twin.role_benchmarks or twin.gap_matrix
    skill_verif_cov = (
        round(
            (sum(1 for b in role_benchmarks if b.current_verified > 0) / len(role_benchmarks)) * 100.0,
            1,
        )
        if role_benchmarks
        else round((len(verified_comps) / max(1, len(twin.competencies))) * 100.0, 1)
        if twin.competencies
        else 0.0
    )

    components = [
        {"key": "technical_competency", "label": "Technical Competency", "weight_pct": 30, "score": technical_score},
        {"key": "problem_solving_coding", "label": "Problem Solving & Coding", "weight_pct": 25, "score": coding_score},
        {"key": "aptitude", "label": "Aptitude (AptiCore)", "weight_pct": 15, "score": aptitude_score},
        {"key": "interview_performance", "label": "InterviewLab", "weight_pct": 15, "score": interview_score},
        {"key": "resume_and_projects", "label": "Resume & Projects", "weight_pct": 10, "score": resume_project_score},
        {"key": "learning_progress", "label": "Learning Progress", "weight_pct": 5, "score": learning_progress_score},
    ]

    available_components = [c for c in components if c["score"] is not None]
    missing_categories = [c["label"] for c in components if c["score"] is None]
    coverage_pct = round(sum(c["weight_pct"] for c in available_components), 1)

    overall_readiness: float | None = None
    if len(available_components) >= 2 and coverage_pct > 0:
        weighted_sum = sum((c["score"] or 0.0) * (c["weight_pct"] / 100.0) for c in available_components)
        overall_readiness = round((weighted_sum / (coverage_pct / 100.0)), 1)

    return {
        "user_id": user_id,
        "target_role_title": twin.target_role_title,
        "overall_readiness_index": overall_readiness,
        "evidence_coverage_pct": coverage_pct,
        "skill_verification_coverage_pct": skill_verif_cov,
        "sufficient_for_overall_score": overall_readiness is not None,
        "missing_categories": missing_categories,
        "components": components,
        "pillar_notes": {
            "technical_competency": "Average of all system-assessed competencies (including measured 0% scores).",
            "problem_solving_coding": (
                "Derived from assessed DSA competency. Unavailable CodeArena execution is NOT "
                "classified as failed coding performance."
            ),
            "aptitude": "Average of AptiCore diagnostic attempts (separated from Technical Communication).",
            "interview_performance": "Average of evaluated InterviewLab sessions (non-responsive answers score 0%).",
            "resume_and_projects": (
                f"Resume structure quality (65% max) + up to 3 distinct unverified project claims "
                f"(8 pts each, max 25 pts; {unique_projects_count} unique of {len(raw_project_evidence)} submitted)."
            ),
            "learning_progress": "Share of Twin competencies currently verified >= 65%.",
        },
        "unique_verified_skills_count": len(verified_comps),
        "unique_project_claims_count": unique_projects_count,
        "raw_project_claims_count": len(raw_project_evidence),
        "apticore_domains": apticore_domains,
        "weights_assumption_note": (
            "Initial design weights (Technical 30%, Coding 25%, Aptitude 15%, Interview 15%, "
            "Resume/Projects 10%, Learning 5%). Missing categories are excluded from normalization "
            "rather than treated as poor performance. Internal preparation indicator, not a hiring probability."
        ),
        "assessment_trend": [
            {
                "label": f"{a['track'].title()} ({a['created_at'][:10]})",
                "score": a["accuracy_pct"],
            }
            for a in reversed(attempts[:10])
        ],
        "twin_snapshot": twin.model_dump(),
    }


@router.get("/growthpulse", summary="Get GrowthPulse analytics and Career Readiness Index")
def read_growthpulse(
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    data = _compute_growthpulse(
        current_user.id, db, email=current_user.email, full_name=current_user.full_name
    )

    if data["overall_readiness_index"] is not None:
        latest_list = list(
            db.readiness_snapshots.find({"user_id": current_user.id}, {"_id": 0})
            .sort("created_at", DESCENDING)
            .limit(1)
        )
        latest = latest_list[0] if latest_list else None
        same_as_latest = (
            isinstance(latest, dict)
            and latest.get("readiness_index") == data["overall_readiness_index"]
            and latest.get("coverage_pct") == data["evidence_coverage_pct"]
        )
        if not same_as_latest:
            db.readiness_snapshots.insert_one(
                {
                    "id": str(uuid4()),
                    "user_id": current_user.id,
                    "readiness_index": data["overall_readiness_index"],
                    "coverage_pct": data["evidence_coverage_pct"],
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
            )

    snapshots = list(
        db.readiness_snapshots.find({"user_id": current_user.id}, {"_id": 0})
        .sort("created_at", DESCENDING)
        .limit(12)
    )
    data["readiness_history"] = list(reversed(snapshots))
    data["competency_history"] = list_competency_history(db, current_user.id, limit=15)
    return data


@router.get("/copilot/history", summary="Retrieve persisted Career Copilot chat history")
def get_copilot_history(
    session_id: Optional[str] = Query(default=None, max_length=64),
    limit: int = Query(default=40, ge=1, le=100),
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    query: Dict[str, Any] = {"user_id": current_user.id}
    if session_id:
        query["session_id"] = session_id
    docs = list(
        db.ai_conversations.find(query, {"_id": 0})
        .sort("created_at", ASCENDING)
        .limit(limit)
    )
    return {"messages": docs, "count": len(docs)}


@router.delete("/copilot/history", summary="Clear user Career Copilot chat history for New Chat")
def clear_copilot_history(
    session_id: Optional[str] = Query(default=None, max_length=64),
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    query: Dict[str, Any] = {"user_id": current_user.id}
    if session_id:
        query["session_id"] = session_id
    res = db.ai_conversations.delete_many(query)
    return {"cleared": True, "deleted_count": int(getattr(res, "deleted_count", 0))}


@router.post("/copilot", summary="Ask context-aware Career Copilot grounded in Twin telemetry")
def ask_career_copilot(
    payload: CopilotQuestionRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    gp = _compute_growthpulse(
        current_user.id, db, email=current_user.email, full_name=current_user.full_name
    )
    twin = gp["twin_snapshot"]
    profile = ProfileRepository(db).ensure_initial_profile(
        user_id=current_user.id, email=current_user.email, full_name=current_user.full_name
    )
    evidence_docs = EvidenceRepository(db).list_for_user(current_user.id)
    attempts = list(
        db.assessment_attempts.find({"user_id": current_user.id}, {"_id": 0}).sort("created_at", DESCENDING)
    )
    interviews = list(
        db.interview_sessions.find({"user_id": current_user.id}, {"_id": 0}).sort("created_at", DESCENDING)
    )

    ai_consent = bool(profile.get("ai_processing_consent", False))
    weekly_hours = int(profile.get("weekly_learning_hours", 8))
    roadmap = generate_adaptive_roadmap(
        user_id=current_user.id,
        target_role_slug=profile.get("target_role_slug") or twin["target_role_slug"],
        career_interests=profile.get("career_interests", []),
        self_reported_skills=profile.get("self_reported_skills", []),
        evidence_docs=evidence_docs,
        weekly_learning_hours=weekly_hours,
        learning_preference=profile.get("learning_preference", "balanced"),
    )
    deterministic = build_deterministic_copilot_reply(
        question=payload.question,
        gp=gp,
        twin=twin,
        evidence_docs=evidence_docs,
        attempts=attempts,
        interviews=interviews,
        ai_consent=ai_consent,
        ai_status="consent_required" if not ai_consent else "not_requested",
        roadmap=roadmap,
        weekly_learning_hours=weekly_hours,
    )

    reply_payload: Dict[str, Any] | None = None
    mode = "deterministic_grounded"
    ai_status = "consent_required" if not ai_consent else "not_requested"
    ai_message: str | None = (
        "AI processing consent is disabled. Response generated using intent-aware deterministic Career Twin rules."
        if not ai_consent
        else None
    )

    if ai_consent:
        top_moves = twin["next_moves"][:3]
        top_gaps = [g["skill_name"] for g in twin["gap_matrix"][:4]]
        verified_skills = [
            f"{c['skill_name']} ({c['verified_level']}%)"
            for c in twin["competencies"]
            if c["verified_level"] > 0
        ]
        target_rec = next(
            (r for r in twin["role_recommendations"] if r["role_slug"] == twin["target_role_slug"]),
            twin["role_recommendations"][0] if twin["role_recommendations"] else None,
        )
        compat_pct = target_rec["compatibility_score"] if target_rec else None
        provider = GeminiProvider()
        context_summary = (
            f"Target Role: {twin['target_role_title']} (Compatibility {compat_pct}%)\n"
            f"Overall Readiness Index: {gp['overall_readiness_index']} "
            f"(Pillar Coverage {gp['evidence_coverage_pct']}%, Skill Verification Coverage {gp.get('skill_verification_coverage_pct', 0)}%)\n"
            f"Verified Skills: {', '.join(verified_skills) or 'None yet'}\n"
            f"Top Missing Gaps: {', '.join(top_gaps) or 'None'}\n"
            f"Top NextMove Action: {top_moves[0]['action_title'] if top_moves else 'Complete assessments'}\n"
            f"Missing Assessment Categories: {', '.join(gp['missing_categories']) or 'None'}\n"
            f"Deterministic Analysis for this Question:\n{deterministic['answer']}"
        )
        result = provider.generate_structured_detailed(
            prompt=(
                f"Twin Context (authoritative deterministic metrics — DO NOT alter or invent numbers):\n{context_summary}\n\n"
                f"User Question:\n{payload.question}\n\n"
                "Respond with structured headings (`### ...`), concise bullets, and actionable steps strictly "
                "using the numbers in Twin Context. Preserve the exact count requested by the user (e.g., top-3 or top-5). "
                "Distinguish Readiness Index, Pillar Coverage, Skill Verification Coverage, and Role Compatibility clearly. "
                "Never invent scores, evidence, hiring probabilities, or guaranteed outcomes."
            ),
            response_schema=CopilotStructuredReply,
            system_instruction=(
                "You are KHARIZENT AI Career Copilot. Be concise, honest, question-specific, and strictly grounded "
                "in the provided backend metrics. Never fabricate numbers or guarantee employment."
            ),
        )
        if result.parsed:
            reply_payload = result.parsed.model_dump()
            mode = "gemini_grounded"
            ai_status = "generated"
            ai_message = None
        else:
            ai_status = result.status
            ai_message = result.user_message or AI_TEMPORARY_UNAVAILABLE_MESSAGE

    if reply_payload is None:
        reply_payload = {
            "answer": deterministic["answer"],
            "referenced_metrics": deterministic["referenced_metrics"],
            "recommended_next_step": deterministic["recommended_next_step"],
        }

    detected_intents = deterministic.get("detected_intents") or detect_copilot_intents(payload.question)
    suggested_links = deterministic.get("suggested_links") or []
    created_at = datetime.now(timezone.utc).isoformat()
    msg_id = str(uuid4())

    db.ai_conversations.insert_one(
        {
            "id": msg_id,
            "user_id": current_user.id,
            "session_id": payload.session_id,
            "question": payload.question,
            "detected_intents": detected_intents,
            "requested_count": deterministic.get("requested_count"),
            "mode": mode,
            "ai_status": ai_status,
            "ai_message": ai_message,
            "reply": reply_payload,
            "suggested_links": suggested_links,
            "created_at": created_at,
        }
    )

    return {
        "id": msg_id,
        "session_id": payload.session_id,
        "mode": mode,
        "ai_status": ai_status,
        "ai_message": ai_message,
        "detected_intents": detected_intents,
        "requested_count": deterministic.get("requested_count"),
        "suggested_links": suggested_links,
        "created_at": created_at,
        **reply_payload,
    }


@router.get("/report", response_class=PlainTextResponse, summary="Download Markdown Twin intelligence report")
def download_twin_report(
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> PlainTextResponse:
    gp = _compute_growthpulse(
        current_user.id, db, email=current_user.email, full_name=current_user.full_name
    )
    twin = gp["twin_snapshot"]
    profile = ProfileRepository(db).ensure_initial_profile(
        user_id=current_user.id, email=current_user.email, full_name=current_user.full_name
    )
    attempts = list(
        db.assessment_attempts.find({"user_id": current_user.id}, {"_id": 0}).sort("created_at", DESCENDING)
    )
    interviews = list(
        db.interview_sessions.find({"user_id": current_user.id}, {"_id": 0}).sort("created_at", DESCENDING)
    )
    evidence_docs = EvidenceRepository(db).list_for_user(current_user.id)
    history = list_competency_history(db, current_user.id, limit=25)
    roadmap = generate_adaptive_roadmap(
        user_id=current_user.id,
        target_role_slug=profile.get("target_role_slug") or twin["target_role_slug"],
        career_interests=profile.get("career_interests", []),
        self_reported_skills=profile.get("self_reported_skills", []),
        evidence_docs=evidence_docs,
        weekly_learning_hours=int(profile.get("weekly_learning_hours", 8)),
        learning_preference=profile.get("learning_preference", "balanced"),
    )

    role_recs = twin.get("role_recommendations") or []
    target_rec = next(
        (r for r in role_recs if r.get("role_slug") == twin.get("target_role_slug")),
        role_recs[0] if role_recs else None,
    )
    target_compat = f"{target_rec['compatibility_score']}%" if target_rec else "N/A"
    readiness_str = (
        f"{gp['overall_readiness_index']}%"
        if gp["overall_readiness_index"] is not None
        else "Withheld (Insufficient Evidence)"
    )

    lines = [
        "# KHARIZENT AI — Personal Career Digital Twin Intelligence Report",
        f"**Candidate:** {current_user.full_name} ({current_user.email})",
        f"**Target Role:** {twin['target_role_title']}",
        f"**Generated (UTC):** {datetime.now(timezone.utc).isoformat()}",
        f"**Algorithm Version:** {twin['algorithm_version']}",
        "",
        "## 1. Executive Summary & Readiness Breakdown",
        f"- **Career Readiness Index:** {readiness_str}",
        f"- **GrowthPulse Pillar Coverage:** {gp['evidence_coverage_pct']}% (Missing pillars: {', '.join(gp['missing_categories']) or 'None'})",
        f"- **Target-Role Skill Verification Coverage:** {gp.get('skill_verification_coverage_pct', 0.0)}%",
        f"- **Target Role Compatibility ({twin['target_role_title']}):** {target_compat}",
        f"- **Methodology Note:** {gp['weights_assumption_note']}",
        "",
        "## 2. Potential DNA (Claimed vs. Verified)",
    ]
    for comp in twin["competencies"]:
        lines.append(
            f"- **{comp['skill_name']}** ({comp['category']}): Claimed {comp['claimed_level']}% | "
            f"Verified {comp['verified_level']}% | Confidence: {comp.get('confidence_label', 'N/A')} | Status: {comp['verification_status']}"
        )

    lines.extend(["", "## 3. Opportunity Radar — Career Compatibility"])
    for r in role_recs[:8]:
        gaps_preview = ", ".join(g["skill_name"] for g in r["missing_skills"][:3]) or "None"
        lines.append(
            f"- **{r['role_title']}:** {r['compatibility_score']}% (Verified Fit {r['verified_coverage_pct']}%, "
            f"Claimed Align. {r['claimed_alignment_pct']}%) — Top Gaps: {gaps_preview}"
        )

    lines.extend(["", f"## 4. GapMatrix — Skill Gaps ({twin['target_role_title']})"])
    for g in twin.get("gap_matrix") or []:
        lines.append(
            f"- **{g['skill_name']}:** Verified {g['current_verified']}% vs Benchmark {g['required_level']}% "
            f"(Gap: {g['gap_magnitude']} pts | {'Prerequisites Met' if g.get('prerequisites_met', True) else 'Prerequisites Unmet'})"
        )

    lines.extend(["", "## 5. PathForge & NextMove Prioritized Learning Roadmap"])
    for m in (roadmap.get("milestones") or [])[:8]:
        lines.append(
            f"{m['order']}. **{m['skill_name']}** ({m['target_weeks']}, ~{m['estimated_effort_hours']}h, "
            f"Priority {m['priority_score']}) — Status: {m['status']} | Practice: {m['practice_task']}"
        )

    lines.extend(["", "## 6. Assessment & InterviewLab Performance"])
    if attempts:
        for a in attempts[:8]:
            lines.append(
                f"- **Assessment ({a['track'].title()}, {a['created_at'][:10]}):** {a['correct_count']}/{a['total_questions']} ({a['accuracy_pct']}%)"
            )
    else:
        lines.append("- No completed assessments recorded yet.")
    if interviews:
        for iv in interviews[:6]:
            score_txt = f"{iv['overall_score']}%" if iv.get("overall_score") is not None else iv.get("status", "in_progress")
            lines.append(
                f"- **InterviewLab ({iv.get('target_role_title')} — {iv.get('interview_type', '').title()}, {iv['created_at'][:10]}):** {score_txt}"
            )
    else:
        lines.append("- No InterviewLab sessions recorded yet.")

    lines.extend(["", "## 7. Twin Evolution Replay"])
    if history:
        for idx, s in enumerate(history[-8:], start=max(1, len(history) - 7)):
            delta_txt = (
                "Role switched (delta withheld)"
                if s.get("role_changed_from_previous")
                else f"{'+' if (s.get('compatibility_delta') or 0) > 0 else ''}{s['compatibility_delta']}%"
                if isinstance(s.get("compatibility_delta"), (int, float))
                else "Baseline"
            )
            lines.append(
                f"- **#{idx} {s.get('event_summary') or s.get('trigger_event')}** ({s['created_at'][:10]}): "
                f"{s.get('target_role_title')} — {s.get('compatibility_score')}% ({delta_txt}), Verified skills: {s.get('verified_skills_count', 0)}"
            )
    else:
        lines.append("- No competency snapshots recorded yet.")

    verified_evs = [
        e for e in evidence_docs
        if e.get("is_verified_source") and e.get("applies_to_technical_competency", True) and int(e.get("proficiency_score") or 0) > 0
    ]
    zero_evs = [
        e for e in evidence_docs
        if e.get("is_verified_source") and e.get("applies_to_technical_competency", True) and int(e.get("proficiency_score") or 0) == 0
    ]
    unverified_evs = [e for e in evidence_docs if not e.get("is_verified_source")]
    lines.extend(["", "## 8. Career Proof Portfolio (Internal Verification Summary — Not Externally Accredited)"])
    lines.append(f"- **Demonstrated Verified Proof ({len(verified_evs)}):**")
    for ev in verified_evs[:12]:
        lines.append(f"  - {ev['skill_name']}: {ev['proficiency_score']}% ({ev['evidence_source']} — {ev['artifact_title']}) [{_portfolio_status_label(ev)}]")
    lines.append(f"- **Authenticated 0% Assessment Records — Needs Practice ({len(zero_evs)}):**")
    for ev in zero_evs[:12]:
        lines.append(f"  - {ev['skill_name']}: 0% Demonstrated ({ev['evidence_source']} — {ev['artifact_title']}) [{_portfolio_status_label(ev)}]")
    lines.append(f"- **Unverified Supporting Claims ({len(unverified_evs)}):**")
    for ev in unverified_evs[:12]:
        lines.append(f"  - {ev['skill_name']}: {ev['evidence_source']} — {ev['artifact_title']} (Unverified Claim)")

    report_md = "\n".join(lines)
    return PlainTextResponse(
        content=report_md,
        headers={
            "Content-Disposition": 'attachment; filename="kharizent_twin_report.md"'
        },
    )


@router.get("/report/pdf", summary="Download formatted PDF Twin intelligence report")
def download_twin_pdf_report(
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Response:
    gp = _compute_growthpulse(
        current_user.id, db, email=current_user.email, full_name=current_user.full_name
    )
    profile = ProfileRepository(db).ensure_initial_profile(
        user_id=current_user.id, email=current_user.email, full_name=current_user.full_name
    )
    twin = gp["twin_snapshot"]
    attempts = list(
        db.assessment_attempts.find({"user_id": current_user.id}, {"_id": 0}).sort(
            "created_at", DESCENDING
        )
    )
    interviews = list(
        db.interview_sessions.find({"user_id": current_user.id}, {"_id": 0}).sort(
            "created_at", DESCENDING
        )
    )
    evidence_docs = EvidenceRepository(db).list_for_user(current_user.id)
    history = list_competency_history(db, current_user.id, limit=25)
    roadmap = generate_adaptive_roadmap(
        user_id=current_user.id,
        target_role_slug=profile.get("target_role_slug") or twin["target_role_slug"],
        career_interests=profile.get("career_interests", []),
        self_reported_skills=profile.get("self_reported_skills", []),
        evidence_docs=evidence_docs,
        weekly_learning_hours=int(profile.get("weekly_learning_hours", 8)),
        learning_preference=profile.get("learning_preference", "balanced"),
    )
    pdf_bytes = build_twin_pdf_report(
        full_name=current_user.full_name,
        email=current_user.email,
        growthpulse=gp,
        attempts=attempts,
        evidence_docs=evidence_docs,
        interviews=interviews,
        history=history,
        roadmap=roadmap,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="kharizent_twin_report.pdf"'},
    )
