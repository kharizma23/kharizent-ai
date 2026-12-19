"""
Deterministic Personal Career Digital Twin Intelligence Engine (twin-compat-v0.3).
All scoring is reproducible, transparent, and independent of external LLM providers.
"""

import math
import re
from typing import Any, Dict, List, Optional

from app.schemas.twin_core import (
    CareerDecisionCompareResponse,
    DecisionExplainableReasoning,
    DecisionScenarioResult,
    DecisionTraceItem,
    DynamicGenomeEdge,
    DynamicGenomeNode,
    FutureLabResponse,
    LiveTwinResponse,
    RankedLearningMove,
    RoleCompatibilityItem,
    RoleSkillGapItem,
    SkillCompetencyState,
)
from app.services.catalog_data import (
    CAREER_ROLE_BY_SLUG,
    CAREER_ROLES,
    SKILL_BY_ID,
    canonicalize_skill_reference,
    normalize_skill_name,
)
from app.services.preview_service import calculate_next_move_priority

ALGORITHM_VERSION = "twin-compat-v0.3"
VERIFIED_SOURCES = {"Assessment-supported", "Project-supported", "Interview-supported"}
SOURCE_WEIGHTS = {
    "Assessment-supported": 1.0,
    "Interview-supported": 0.9,
    "Project-supported": 0.85,
    "Resume-mentioned": 0.0,
    "Self-reported": 0.0,
}
DIFFICULTY_WEIGHTS = {
    "Beginner": 0.90,
    "Intermediate": 1.00,
    "Advanced": 1.05,
}
TARGET_ASSESSMENT_QUESTIONS_FOR_FULL_CONFIDENCE = 4
_FRACTION_RE = re.compile(r"\b(\d+)\s*/\s*(\d+)\b")


def compute_assessment_calibration(
    *,
    raw_accuracy_pct: float,
    distinct_questions_count: int,
    difficulties: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Deterministic confidence-aware assessment calibration heuristic (NOT a validated psychometric IRT model).

    - Preserves `raw_accuracy_pct` cleanly (0% stays 0% with zero arbitrary floor).
    - Scales confidence in `[0.0, 1.0]` by distinct question count against a 4-question benchmark,
      so repeating the exact same question does not increase confidence or mastery.
    - Prevents 1/1 (100% raw accuracy) from inflating to 100% verified skill mastery.
    """
    n_q = max(0, distinct_questions_count)
    if n_q == 0:
        return {
            "raw_accuracy_pct": round(raw_accuracy_pct, 1),
            "calibrated_proficiency": 0,
            "evidence_confidence": 0.0,
            "confidence_label": "Not Assessed",
            "distinct_questions_count": 0,
        }

    confidence = round(min(1.0, n_q / TARGET_ASSESSMENT_QUESTIONS_FOR_FULL_CONFIDENCE), 2)
    if confidence >= 0.95:
        conf_label = "Strong Coverage"
    elif confidence >= 0.50:
        conf_label = "Moderate Coverage"
    else:
        conf_label = "Limited Coverage"

    coverage_factor = 0.35 + 0.65 * confidence
    diff_vals = [DIFFICULTY_WEIGHTS.get(d, 1.0) for d in (difficulties or []) if d]
    difficulty_factor = (sum(diff_vals) / len(diff_vals)) if diff_vals else 1.0
    calibrated = max(0, min(100, round(raw_accuracy_pct * coverage_factor * difficulty_factor)))
    if raw_accuracy_pct <= 0.0:
        calibrated = 0

    return {
        "raw_accuracy_pct": round(raw_accuracy_pct, 1),
        "calibrated_proficiency": calibrated,
        "evidence_confidence": confidence,
        "confidence_label": conf_label,
        "distinct_questions_count": n_q,
    }


def _aggregate_assessment_docs(docs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate one skill's Assessment-supported docs without double-counting repeated questions."""
    if not docs:
        return {
            "calibrated": 0,
            "raw_accuracy": None,
            "confidence": 0.0,
            "confidence_label": "Not Assessed",
            "distinct_questions": 0,
            "assessed": False,
        }

    per_question: Dict[str, tuple[bool, str]] = {}
    fallback_counts: List[tuple[int, int, float]] = []
    direct_scores: List[float] = []

    for doc in docs:
        meta = doc.get("source_metadata") or {}
        q_outcomes = meta.get("question_outcomes")
        if isinstance(q_outcomes, dict) and q_outcomes:
            for qid, outcome in q_outcomes.items():
                if isinstance(outcome, dict):
                    per_question[str(qid)] = (
                        bool(outcome.get("is_correct", outcome.get("correct", False))),
                        str(outcome.get("difficulty") or "Intermediate"),
                    )
            continue

        if "correct_count" in meta and "total_questions" in meta and int(meta["total_questions"]) > 0:
            c = int(meta["correct_count"])
            t = int(meta["total_questions"])
            raw = float(meta.get("raw_accuracy_pct", (c / t) * 100.0))
            fallback_counts.append((c, t, raw))
            continue

        title = str(doc.get("artifact_title") or "")
        frac = _FRACTION_RE.search(title)
        if frac:
            c = int(frac.group(1))
            t = max(1, int(frac.group(2)))
            fallback_counts.append((c, t, (c / t) * 100.0))
            continue

        direct_scores.append(float(doc.get("proficiency_score") or 0))

    if per_question:
        total_q = len(per_question)
        correct_q = sum(1 for is_ok, _ in per_question.values() if is_ok)
        raw_acc = (correct_q / total_q) * 100.0
        cal = compute_assessment_calibration(
            raw_accuracy_pct=raw_acc,
            distinct_questions_count=total_q,
            difficulties=[diff for _, diff in per_question.values()],
        )
        return {
            "calibrated": cal["calibrated_proficiency"],
            "raw_accuracy": cal["raw_accuracy_pct"],
            "confidence": cal["evidence_confidence"],
            "confidence_label": cal["confidence_label"],
            "distinct_questions": cal["distinct_questions_count"],
            "assessed": True,
        }

    if fallback_counts:
        # Use best / latest single non-stacked MCQ count when distinct question_ids are unavailable
        best_c, best_t, best_raw = max(fallback_counts, key=lambda item: (item[1], item[2]))
        cal = compute_assessment_calibration(
            raw_accuracy_pct=best_raw,
            distinct_questions_count=best_t,
            difficulties=["Intermediate"],
        )
        return {
            "calibrated": cal["calibrated_proficiency"],
            "raw_accuracy": cal["raw_accuracy_pct"],
            "confidence": cal["evidence_confidence"],
            "confidence_label": cal["confidence_label"],
            "distinct_questions": best_t,
            "assessed": True,
        }

    # Pre-calibrated direct test fixture without MCQ counts
    best_direct = round(max(direct_scores)) if direct_scores else 0
    return {
        "calibrated": max(0, min(100, best_direct)),
        "raw_accuracy": float(best_direct),
        "confidence": 1.0 if best_direct > 0 else 0.0,
        "confidence_label": "Direct Evaluation" if best_direct > 0 else "Assessed — Needs Practice",
        "distinct_questions": 0,
        "assessed": True,
    }


def build_competency_map(
    self_reported_skills: List[str],
    evidence_docs: List[Dict[str, Any]],
    *,
    quarantined_out: Optional[List[str]] = None,
) -> Dict[str, SkillCompetencyState]:
    """
    Aggregate self-reported claims and ProofVault evidence into canonical normalized skill states.
    Never overwrites self-reported/resume `claimed_level` with assessment scores, and rejects/quarantines
    non-canonical unknown skill references instead of fabricating duplicate competencies.
    """
    grouped: Dict[str, Dict[str, Any]] = {}

    def _ensure(sid: str) -> Dict[str, Any]:
        if sid not in grouped:
            meta = SKILL_BY_ID[sid]
            grouped[sid] = {
                "skill_id": sid,
                "skill_name": meta["name"],
                "category": meta["category"],
                "claimed_scores": [],
                "assessment_docs": [],
                "other_verified_weighted": [],
                "sources": set(),
                "verified_count": 0,
                "unverified_count": 0,
            }
        return grouped[sid]

    for raw in self_reported_skills:
        sid, _, is_known = canonicalize_skill_reference(raw)
        if not is_known or sid not in SKILL_BY_ID:
            if quarantined_out is not None and raw.strip():
                quarantined_out.append(raw.strip())
            continue
        entry = _ensure(sid)
        entry["claimed_scores"].append(55)
        entry["sources"].add("Self-reported")

    for doc in evidence_docs:
        meta_doc = doc.get("source_metadata") or {}
        is_apticore_doc = meta_doc.get("track") == "apticore" or str(
            doc.get("artifact_title") or ""
        ).startswith("AptiCore Diagnostic")
        if doc.get("applies_to_technical_competency") is False or is_apticore_doc:
            continue
        raw_ref = str(doc.get("skill_id") or doc.get("skill_name") or "")
        sid, _, is_known = canonicalize_skill_reference(raw_ref)
        if not is_known and doc.get("skill_name"):
            sid, _, is_known = canonicalize_skill_reference(str(doc["skill_name"]))
        if not is_known or sid not in SKILL_BY_ID:
            label = str(doc.get("skill_name") or raw_ref).strip()
            if quarantined_out is not None and label:
                quarantined_out.append(label)
            continue

        entry = _ensure(sid)
        source = str(doc.get("evidence_source") or "Self-reported")
        score = int(doc.get("proficiency_score") or 0)
        entry["sources"].add(source)
        is_verified_record = (source in VERIFIED_SOURCES) and (
            doc.get("is_verified_source", True) is not False
        )
        if is_verified_record:
            entry["verified_count"] += 1
            if source == "Assessment-supported":
                entry["assessment_docs"].append(doc)
            else:
                weight = SOURCE_WEIGHTS.get(source, 0.85)
                entry["other_verified_weighted"].append(round(score * weight))
        else:
            entry["unverified_count"] += 1
            # Never let verified system evidence overwrite self/resume claimed values!
            entry["claimed_scores"].append(score)

    competency_map: Dict[str, SkillCompetencyState] = {}
    for sid, entry in grouped.items():
        ass_agg = _aggregate_assessment_docs(entry["assessment_docs"])
        verified_candidates = list(entry["other_verified_weighted"])
        if ass_agg["assessed"]:
            verified_candidates.append(int(ass_agg["calibrated"]))
        verified = max(verified_candidates) if verified_candidates else 0
        # Claimed reflects ONLY unverified claims (self-report / resume / manual project/cert)
        claimed = max(entry["claimed_scores"]) if entry["claimed_scores"] else 0

        is_assessed = bool(ass_agg["assessed"] or entry["other_verified_weighted"])
        if verified >= 65:
            status = "Verified"
        elif verified > 0:
            status = "Partially Verified"
        elif is_assessed:
            status = "Assessed — Needs Practice"
        else:
            status = "Unverified Claim"

        confidence = float(ass_agg["confidence"])
        conf_label = str(ass_agg["confidence_label"])
        if not ass_agg["assessed"] and entry["other_verified_weighted"]:
            confidence = 0.75
            conf_label = "Interview / Evaluated Evidence"

        competency_map[sid] = SkillCompetencyState(
            skill_id=sid,
            skill_name=entry["skill_name"],
            category=entry["category"],
            claimed_level=min(100, claimed),
            verified_level=min(100, verified),
            verification_status=status,
            evidence_count=entry["verified_count"] + entry["unverified_count"],
            verified_evidence_count=entry["verified_count"],
            unverified_evidence_count=entry["unverified_count"],
            evidence_confidence=confidence,
            confidence_label=conf_label,
            raw_assessment_accuracy=ass_agg["raw_accuracy"],
            distinct_questions_count=ass_agg["distinct_questions"],
            is_assessed=is_assessed,
            sources=sorted(entry["sources"]),
        )
    return competency_map


def evaluate_role_compatibility(
    role: Dict[str, Any],
    competency_map: Dict[str, SkillCompetencyState],
    career_interests: List[str],
) -> RoleCompatibilityItem:
    """Compute explainable deterministic compatibility between Twin competencies and a role."""
    requirements = role["requirements"]
    total_importance = sum(req["importance"] for req in requirements) or 1.0

    verified_weighted_sum = 0.0
    claimed_weighted_sum = 0.0
    matched_skills: List[str] = []
    missing_skills: List[RoleSkillGapItem] = []
    supporting_evidence_count = 0

    for req in requirements:
        sid = req["skill_id"]
        req_level = req["required_level"]
        imp = req["importance"]
        comp = competency_map.get(sid)
        verified = comp.verified_level if comp else 0
        claimed = comp.claimed_level if comp else 0
        if comp:
            supporting_evidence_count += comp.evidence_count

        verified_ratio = min(1.0, verified / max(req_level, 1))
        claimed_ratio = min(1.0, claimed / max(req_level, 1))
        verified_weighted_sum += imp * verified_ratio
        claimed_weighted_sum += imp * claimed_ratio

        skill_meta = SKILL_BY_ID.get(sid)
        skill_name = skill_meta["name"] if skill_meta else sid
        skill_cat = skill_meta["category"] if skill_meta else "General"
        prereqs = skill_meta["prerequisites"] if skill_meta else []
        prereqs_met = all(
            (competency_map.get(p) and competency_map[p].verified_level >= 50) for p in prereqs
        )

        if verified >= req_level * 0.75:
            matched_skills.append(skill_name)
        else:
            gap = max(0, req_level - verified)
            missing_skills.append(
                RoleSkillGapItem(
                    skill_id=sid,
                    skill_name=skill_name,
                    category=skill_cat,
                    current_verified=verified,
                    current_claimed=claimed,
                    required_level=req_level,
                    gap_magnitude=gap,
                    importance=imp,
                    prerequisites=prereqs,
                    prerequisites_met=prereqs_met,
                )
            )

    verified_pct = round((verified_weighted_sum / total_importance) * 100.0, 1)
    claimed_pct = round((claimed_weighted_sum / total_importance) * 100.0, 1)

    interests_lower = " ".join(career_interests).lower()
    interest_match = (
        100.0
        if (
            role["title"].lower() in interests_lower
            or role["category"].lower().split("&")[0].strip() in interests_lower
            or any(token in interests_lower for token in role["slug"].split("-"))
        )
        else 35.0
        if career_interests
        else 0.0
    )

    score = round(0.75 * verified_pct + 0.15 * claimed_pct + 0.10 * interest_match, 1)

    missing_skills.sort(key=lambda item: (item.importance * item.gap_magnitude), reverse=True)

    if verified_pct == 0 and claimed_pct > 0:
        explanation = (
            f"Claimed skills align {claimed_pct}% with {role['title']}, but verified evidence is "
            "0%. Complete AptiCore, Technical Assessments, or InterviewLab evaluations to establish "
            "verified compatibility (manual ProofVault projects remain unverified claims)."
        )
    else:
        top_gaps = ", ".join(g.skill_name for g in missing_skills[:2]) or "none"
        explanation = (
            f"{verified_pct}% verified requirement coverage across {len(requirements)} weighted "
            f"competencies (claimed alignment {claimed_pct}%). Priority gaps: {top_gaps}."
        )

    return RoleCompatibilityItem(
        role_slug=role["slug"],
        role_title=role["title"],
        category=role["category"],
        compatibility_score=score,
        verified_coverage_pct=verified_pct,
        claimed_alignment_pct=claimed_pct,
        interest_alignment_pct=round(interest_match, 1),
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        supporting_evidence_count=supporting_evidence_count,
        explanation=explanation,
        dataset_source=role["dataset_source"],
    )


def rank_next_moves(
    gaps: List[RoleSkillGapItem],
    competency_map: Dict[str, SkillCompetencyState],
    target_role_title: str = "Target Role",
) -> List[RankedLearningMove]:
    """Rank NextMove learning actions deterministically with Career Decision Trace explainability."""
    moves: List[RankedLearningMove] = []
    for gap in gaps:
        if gap.gap_magnitude <= 0:
            continue
        comp = competency_map.get(gap.skill_id)
        evidence_strength = min(1.0, (comp.evidence_count / 3.0)) if comp else 0.0
        if comp and comp.verified_level == 0 and comp.claimed_level > 0:
            evidence_strength = 0.15

        missing_prereqs = [
            SKILL_BY_ID[p]["name"] if p in SKILL_BY_ID else p
            for p in gap.prerequisites
            if not (competency_map.get(p) and competency_map[p].verified_level >= 50)
        ]
        estimated_hours = round(max(2.0, gap.gap_magnitude * 0.25), 1)
        priority = calculate_next_move_priority(
            importance=gap.importance,
            competency_gap=min(1.0, gap.gap_magnitude / 100.0),
            prerequisites_met=len(missing_prereqs) == 0,
            evidence_strength=evidence_strength,
            estimated_effort_hours=estimated_hours,
        )
        action_title = (
            f"Verify & elevate {gap.skill_name} ({gap.current_verified}% -> {gap.required_level}%)"
        )
        rationale = (
            f"Blocked by prerequisites ({', '.join(missing_prereqs)})."
            if missing_prereqs
            else f"Prerequisites satisfied; closes a {gap.gap_magnitude}-pt gap with "
            f"{round(gap.importance * 100)}% role weight."
        )
        if comp and comp.sources:
            supp_evidence = [
                f"{src} (Claimed {comp.claimed_level}% / Verified {comp.verified_level}%)"
                for src in comp.sources
            ]
        else:
            supp_evidence = ["No claimed or verified ProofVault evidence yet."]
        trace = DecisionTraceItem(
            why_recommended=rationale,
            skill_gap_addressed=(
                f"{gap.skill_name}: {gap.current_verified}% verified vs {gap.required_level}% benchmark "
                f"(-{gap.gap_magnitude} pts, {round(gap.importance * 100)}% importance)"
            ),
            target_role=target_role_title,
            supporting_evidence=supp_evidence,
            expected_direction=(
                f"Closing this {gap.gap_magnitude}-pt gap tends to increase {target_role_title} "
                f"verified coverage (~{estimated_hours}h est. effort); exact gains depend on demonstrated assessment performance."
            ),
            how_to_verify=(
                f"Complete verified questions for {gap.skill_name} in Technical Assessments "
                "or practice targeted scenarios in InterviewLab (manual projects remain unverified)."
            ),
        )
        moves.append(
            RankedLearningMove(
                skill_id=gap.skill_id,
                skill_name=gap.skill_name,
                action_title=action_title,
                importance=gap.importance,
                competency_gap=round(gap.gap_magnitude / 100.0, 2),
                prerequisites_met=len(missing_prereqs) == 0,
                missing_prerequisites=missing_prereqs,
                evidence_strength=round(evidence_strength, 2),
                estimated_effort_hours=estimated_hours,
                priority_score=priority,
                rationale=rationale,
                decision_trace=trace,
            )
        )

    moves.sort(key=lambda m: m.priority_score, reverse=True)
    return moves


def build_dynamic_skill_genome(
    role: Dict[str, Any],
    competency_map: Dict[str, SkillCompetencyState],
    role_compatibility: float,
) -> tuple[List[DynamicGenomeNode], List[DynamicGenomeEdge]]:
    """Build layered React Flow nodes and prerequisite edges for a target role."""
    nodes: List[DynamicGenomeNode] = []
    edges: List[DynamicGenomeEdge] = []
    included_ids = set()

    req_map = {req["skill_id"]: req for req in role["requirements"]}
    prereq_ids: List[str] = []
    core_ids: List[str] = []

    for req in role["requirements"]:
        sid = req["skill_id"]
        core_ids.append(sid)
        meta = SKILL_BY_ID.get(sid)
        if meta:
            for p in meta["prerequisites"]:
                if p not in req_map and p not in prereq_ids:
                    prereq_ids.append(p)

    # Layer 1: Prerequisite skills
    for idx, pid in enumerate(prereq_ids):
        meta = SKILL_BY_ID.get(pid)
        comp = competency_map.get(pid)
        prof = comp.verified_level if comp else 0
        node_type = (
            "verified_skill" if prof >= 60 else "partial_skill" if prof > 0 else "missing_skill"
        )
        nodes.append(
            DynamicGenomeNode(
                id=pid,
                label=meta["name"] if meta else pid,
                node_type=node_type,
                proficiency=prof,
                required=60,
                category=meta["category"] if meta else "Foundation",
                x=40,
                y=40 + idx * 105,
            )
        )
        included_ids.add(pid)

    # Layer 2: Role-required skills
    x_core = 320 if prereq_ids else 60
    for idx, sid in enumerate(core_ids):
        req = req_map[sid]
        meta = SKILL_BY_ID.get(sid)
        comp = competency_map.get(sid)
        prof = comp.verified_level if comp else 0
        req_level = req["required_level"]
        node_type = (
            "verified_skill"
            if prof >= req_level * 0.75
            else "partial_skill"
            if prof > 0
            else "missing_skill"
        )
        nodes.append(
            DynamicGenomeNode(
                id=sid,
                label=meta["name"] if meta else sid,
                node_type=node_type,
                proficiency=prof,
                required=req_level,
                category=meta["category"] if meta else "Core",
                x=x_core,
                y=30 + idx * 92,
            )
        )
        included_ids.add(sid)

    # Target role node
    role_node_id = f"role-{role['slug']}"
    nodes.append(
        DynamicGenomeNode(
            id=role_node_id,
            label=f"Target: {role['title']}",
            node_type="target_role",
            proficiency=round(role_compatibility),
            required=75,
            category="Opportunity Radar",
            x=x_core + 330,
            y=max(120, (len(core_ids) * 92) // 2 - 30),
        )
    )

    # Edges
    for sid in core_ids:
        meta = SKILL_BY_ID.get(sid)
        if meta:
            for pid in meta["prerequisites"]:
                if pid in included_ids:
                    edges.append(
                        DynamicGenomeEdge(
                            id=f"e-{pid}-{sid}",
                            source=pid,
                            target=sid,
                            relation="prerequisite",
                        )
                    )
        comp = competency_map.get(sid)
        prof = comp.verified_level if comp else 0
        req_level = req_map[sid]["required_level"]
        edges.append(
            DynamicGenomeEdge(
                id=f"e-{sid}-{role_node_id}",
                source=sid,
                target=role_node_id,
                relation="critical_gap" if prof < req_level * 0.5 else "required_competency",
            )
        )

    return nodes, edges


def compute_live_twin(
    user_id: str,
    target_role_slug: str,
    career_interests: List[str],
    self_reported_skills: List[str],
    evidence_docs: List[Dict[str, Any]],
) -> LiveTwinResponse:
    """Compute the full live Personal Career Digital Twin snapshot."""
    quarantined_unknown: List[str] = []
    competency_map = build_competency_map(
        self_reported_skills, evidence_docs, quarantined_out=quarantined_unknown
    )

    recommendations = [
        evaluate_role_compatibility(role, competency_map, career_interests)
        for role in CAREER_ROLES
    ]
    recommendations.sort(key=lambda r: r.compatibility_score, reverse=True)

    target_role = CAREER_ROLE_BY_SLUG.get(target_role_slug) or CAREER_ROLES[0]
    target_eval = next(
        (r for r in recommendations if r.role_slug == target_role["slug"]),
        recommendations[0],
    )

    # Canonical role_benchmarks preserve ALL target-role requirements stably in importance order
    # regardless of which unrelated competencies are verified in ProofVault.
    role_benchmarks: List[RoleSkillGapItem] = []
    role_req_ids = set()
    for req in sorted(target_role["requirements"], key=lambda r: r["importance"], reverse=True):
        sid = req["skill_id"]
        role_req_ids.add(sid)
        meta = SKILL_BY_ID.get(sid)
        comp = competency_map.get(sid)
        verified = comp.verified_level if comp else 0
        claimed = comp.claimed_level if comp else 0
        req_level = req["required_level"]
        prereqs = meta["prerequisites"] if meta else []
        prereqs_met = all(
            (competency_map.get(p) and competency_map[p].verified_level >= 50) for p in prereqs
        )
        role_benchmarks.append(
            RoleSkillGapItem(
                skill_id=sid,
                skill_name=meta["name"] if meta else sid,
                category=meta["category"] if meta else "General",
                current_verified=verified,
                current_claimed=claimed,
                required_level=req_level,
                gap_magnitude=max(0, req_level - verified),
                importance=req["importance"],
                prerequisites=prereqs,
                prerequisites_met=prereqs_met,
            )
        )

    additional_assessed = sorted(
        [
            c
            for c in competency_map.values()
            if c.skill_id not in role_req_ids and (c.verified_level > 0 or c.is_assessed)
        ],
        key=lambda c: (c.verified_level, c.claimed_level, c.skill_name),
        reverse=True,
    )

    has_verified = any(c.verified_level > 0 for c in competency_map.values())
    readiness_index = target_eval.compatibility_score if has_verified else None
    readiness_note = (
        "Computed from confidence-calibrated ProofVault evidence and target-role benchmarks. "
        "Internal preparation indicator, not a hiring probability."
        if has_verified
        else "Readiness index withheld until at least one skill has verified assessment or "
        "interview evidence in ProofVault."
    )

    next_moves = rank_next_moves(
        target_eval.missing_skills, competency_map, target_role_title=target_role["title"]
    )
    nodes, edges = build_dynamic_skill_genome(
        target_role, competency_map, target_eval.compatibility_score
    )

    competencies = sorted(
        competency_map.values(),
        key=lambda c: (c.verified_level, c.claimed_level, c.skill_name),
        reverse=True,
    )

    return LiveTwinResponse(
        user_id=user_id,
        target_role_slug=target_role["slug"],
        target_role_title=target_role["title"],
        algorithm_version=ALGORITHM_VERSION,
        has_verified_evidence=has_verified,
        readiness_index=readiness_index,
        readiness_note=readiness_note,
        competencies=competencies,
        role_benchmarks=role_benchmarks,
        additional_assessed_skills=additional_assessed,
        quarantined_unknown_skills=sorted(set(quarantined_unknown)),
        role_recommendations=recommendations,
        gap_matrix=target_eval.missing_skills,
        next_moves=next_moves,
        skill_genome_nodes=nodes,
        skill_genome_edges=edges,
        suggested_projects=target_role["suggested_projects"],
    )


def simulate_futurelab_scenario(
    target_role_slug: str,
    career_interests: List[str],
    self_reported_skills: List[str],
    evidence_docs: List[Dict[str, Any]],
    hypothetical_skills: Dict[str, int],
) -> FutureLabResponse:
    """Run non-mutating what-if simulation without writing to persisted competency records."""
    role = CAREER_ROLE_BY_SLUG.get(target_role_slug) or CAREER_ROLES[0]
    baseline_map = build_competency_map(self_reported_skills, evidence_docs)
    baseline_eval = evaluate_role_compatibility(role, baseline_map, career_interests)

    sim_map: Dict[str, SkillCompetencyState] = {
        k: v.model_copy(deep=True) for k, v in baseline_map.items()
    }

    added_points = 0
    for raw_skill, target_score in hypothetical_skills.items():
        sid, display = normalize_skill_name(raw_skill)
        clamped = max(0, min(100, int(target_score)))
        current_verified = sim_map[sid].verified_level if sid in sim_map else 0
        if clamped > current_verified:
            added_points += clamped - current_verified

        if sid in sim_map:
            sim_map[sid].verified_level = max(current_verified, clamped)
            sim_map[sid].claimed_level = max(sim_map[sid].claimed_level, clamped)
            sim_map[sid].verification_status = "Verified" if clamped >= 65 else "Partially Verified"
        else:
            meta = SKILL_BY_ID.get(sid)
            sim_map[sid] = SkillCompetencyState(
                skill_id=sid,
                skill_name=meta["name"] if meta else display,
                category=meta["category"] if meta else "General",
                claimed_level=clamped,
                verified_level=clamped,
                verification_status="Verified" if clamped >= 65 else "Partially Verified",
                evidence_count=1,
                sources=["FutureLab Hypothetical"],
            )

    sim_eval = evaluate_role_compatibility(role, sim_map, career_interests)
    next_moves = rank_next_moves(
        sim_eval.missing_skills, sim_map, target_role_title=role["title"]
    )
    delta = round(sim_eval.compatibility_score - baseline_eval.compatibility_score, 1)
    est_hours = round(added_points * 0.4, 1)

    return FutureLabResponse(
        is_hypothetical=True,
        disclaimer=(
            "HYPOTHETICAL SIMULATION: Computed using the deterministic compatibility engine "
            "without altering your persisted Kharizent Twin records. Not a guaranteed employment outcome."
        ),
        algorithm_version=ALGORITHM_VERSION,
        target_role_slug=role["slug"],
        target_role_title=role["title"],
        baseline_compatibility=baseline_eval.compatibility_score,
        simulated_compatibility=sim_eval.compatibility_score,
        improvement_delta=delta,
        estimated_learning_hours=est_hours,
        effort_assumption_note=(
            "Estimated at 0.4 focused hours per simulated proficiency point gained above baseline."
        ),
        remaining_gaps=sim_eval.missing_skills,
        next_moves=next_moves,
    )


def compare_career_decisions(
    target_role_slug: str,
    career_interests: List[str],
    self_reported_skills: List[str],
    evidence_docs: List[Dict[str, Any]],
    scenarios: List[Dict[str, Any]],
) -> CareerDecisionCompareResponse:
    """
    Compare up to 3 hypothetical skill-improvement scenarios using the exact same
    deterministic `evaluate_role_compatibility` formula. Strictly non-mutating.
    Never fabricates learning durations — uses strictly user-entered hours.
    """
    role = CAREER_ROLE_BY_SLUG.get(target_role_slug) or CAREER_ROLES[0]
    req_by_skill = {req["skill_id"]: req for req in role["requirements"]}
    baseline_map = build_competency_map(self_reported_skills, evidence_docs)
    baseline_eval = evaluate_role_compatibility(role, baseline_map, career_interests)
    has_any_verified = any(c.verified_level > 0 for c in baseline_map.values())

    evaluated: List[DecisionScenarioResult] = []
    default_labels = ["Scenario A", "Scenario B", "Scenario C"]

    for idx, raw in enumerate(scenarios):
        raw_skill = str(raw.get("skill_id") or "").strip()
        sid, display_name, is_known = canonicalize_skill_reference(raw_skill)
        if not is_known or sid not in SKILL_BY_ID:
            raise ValueError(f"Unknown canonical skill '{raw_skill}'. Select a valid skill from the taxonomy.")

        skill_meta = SKILL_BY_ID[sid]
        label = str(raw.get("scenario_label") or "").strip() or default_labels[min(idx, 2)]
        target_prof = max(0, min(100, int(raw.get("target_proficiency", 0))))
        raw_hours = raw.get("estimated_learning_hours")
        if raw_hours is None or isinstance(raw_hours, bool):
            raise ValueError(
                f"Estimated learning hours for '{label}' must be a finite number between 0 and 500."
            )
        try:
            hours_float = float(raw_hours)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"Estimated learning hours for '{label}' must be a finite number between 0 and 500."
            ) from exc
        if not math.isfinite(hours_float) or hours_float < 0.0 or hours_float > 500.0:
            raise ValueError(
                f"Estimated learning hours for '{label}' must be a finite number between 0 and 500."
            )
        est_hours = round(hours_float, 2)

        base_comp = baseline_map.get(sid)
        cur_verified = int(base_comp.verified_level) if base_comp else 0
        cur_claimed = int(base_comp.claimed_level) if base_comp else 0
        skill_has_evidence = bool(base_comp and base_comp.is_assessed)

        # Clone baseline strictly in memory — zero mutation of real Twin/ProofVault records
        sim_map: Dict[str, SkillCompetencyState] = {
            k: v.model_copy(deep=True) for k, v in baseline_map.items()
        }
        if sid in sim_map:
            sim_map[sid].verified_level = max(cur_verified, target_prof)
            sim_map[sid].claimed_level = max(sim_map[sid].claimed_level, target_prof)
            sim_map[sid].verification_status = (
                "Verified" if sim_map[sid].verified_level >= 65 else "Partially Verified"
            )
        else:
            sim_map[sid] = SkillCompetencyState(
                skill_id=sid,
                skill_name=skill_meta["name"],
                category=skill_meta["category"],
                claimed_level=target_prof,
                verified_level=target_prof,
                verification_status="Verified" if target_prof >= 65 else "Partially Verified",
                evidence_count=1,
                sources=["FutureLab Hypothetical"],
            )

        sim_eval = evaluate_role_compatibility(role, sim_map, career_interests)
        gain_pts = round(sim_eval.compatibility_score - baseline_eval.compatibility_score, 1)

        if est_hours <= 0.0:
            gain_per_hour: Optional[float] = None
            gph_note = (
                "Zero learning hours entered; efficiency ratio (pts/hour) cannot be computed. "
                "Enter realistic user-estimated study hours to compare effort efficiency."
            )
        elif gain_pts <= 0.0:
            gain_per_hour = 0.0
            gph_note = (
                f"No compatibility gain over baseline ({gain_pts:+.1f} pts per {est_hours:g}h)."
            )
        else:
            gain_per_hour = round(gain_pts / est_hours, 3)
            gph_note = f"+{gain_per_hour:.3f} compatibility pts per estimated learning hour."

        req = req_by_skill.get(sid)
        is_req = req is not None
        prereq_ids = list(skill_meta.get("prerequisites") or [])
        prereq_names = [SKILL_BY_ID[p]["name"] if p in SKILL_BY_ID else p for p in prereq_ids]
        missing_prereq_names = [
            SKILL_BY_ID[p]["name"] if p in SKILL_BY_ID else p
            for p in prereq_ids
            if not (baseline_map.get(p) and baseline_map[p].verified_level >= 50)
        ]
        prereqs_met = len(missing_prereq_names) == 0

        if est_hours <= 0.0:
            note = (
                "Excluded from gain-per-hour ranking because 0 learning hours were entered."
            )
        elif not is_req:
            note = (
                f"{display_name} is not a weighted benchmark requirement for {role['title']}, "
                "so improving it yields 0.0 pts direct compatibility change."
            )
        elif target_prof <= cur_verified:
            note = (
                f"Target ({target_prof}%) does not exceed current verified proficiency "
                f"({cur_verified}%), so compatibility stays unchanged."
            )
        else:
            note = (
                f"Raises {role['title']} compatibility by +{gain_pts:.1f} pts "
                f"({gain_per_hour:.3f} pts/h across {est_hours:g}h)."
            )

        learning_action = (
            f"Study {display_name} via PathForge milestones"
            + (
                f" (complete prerequisites first: {', '.join(missing_prereq_names)})."
                if missing_prereq_names
                else " (prerequisites satisfied)."
            )
        )
        assessment_action = (
            f"Validate {display_name} via Technical Assessments or a substantive InterviewLab rubric session "
            "(simulations and practice do not grant verified ProofVault competency)."
        )

        evaluated.append(
            DecisionScenarioResult(
                rank=None,
                scenario_label=label,
                skill_id=sid,
                skill_name=skill_meta["name"],
                category=skill_meta["category"],
                current_verified_proficiency=cur_verified,
                current_claimed_proficiency=cur_claimed,
                has_verified_evidence=skill_has_evidence,
                target_proficiency=target_prof,
                estimated_learning_hours=est_hours,
                current_role_compatibility=baseline_eval.compatibility_score,
                simulated_role_compatibility=sim_eval.compatibility_score,
                compatibility_gain_pts=gain_pts,
                gain_per_hour=gain_per_hour,
                gain_per_hour_note=gph_note,
                is_role_requirement=is_req,
                required_level=req["required_level"] if req else None,
                importance=req["importance"] if req else None,
                prerequisites=prereq_names,
                missing_prerequisites=missing_prereq_names,
                prerequisites_met=prereqs_met,
                recommended_learning_action=learning_action,
                recommended_assessment_action=assessment_action,
                pathforge_url="/pathforge",
                assessment_url="/assessments?tab=technical",
                ranking_note=note,
            )
        )

    # Sort measurable scenarios (gain_per_hour is not None) before excluded 0h scenarios.
    # Within measurable scenarios: positive gain_per_hour first, then ratio, gain_pts, prerequisites_met.
    def _sort_key(item: DecisionScenarioResult) -> tuple[int, int, float, float, int]:
        is_measurable = 1 if item.gain_per_hour is not None else 0
        has_positive_ratio = (
            1 if (item.gain_per_hour is not None and item.compatibility_gain_pts > 0) else 0
        )
        ratio_val = item.gain_per_hour if item.gain_per_hour is not None else -1.0
        return (
            is_measurable,
            has_positive_ratio,
            ratio_val,
            item.compatibility_gain_pts,
            1 if item.prerequisites_met else 0,
        )

    evaluated.sort(key=_sort_key, reverse=True)

    # Assign competition ranks (#1, #1, #3, ...) ONLY to scenarios with positive learning hours.
    # Zero-hour scenarios remain excluded with rank=None and is_tied_top=False.
    ranked_items = [item for item in evaluated if item.gain_per_hour is not None]
    for i, item in enumerate(ranked_items):
        if i == 0:
            item.rank = 1
        else:
            prev = ranked_items[i - 1]
            same_ratio = (
                item.gain_per_hour is not None
                and prev.gain_per_hour is not None
                and abs(item.gain_per_hour - prev.gain_per_hour) < 1e-6
            )
            if same_ratio and abs(item.compatibility_gain_pts - prev.compatibility_gain_pts) < 1e-6:
                item.rank = prev.rank
            else:
                item.rank = i + 1

    # Identify top positive measurable winners
    positive_measurable = [
        item for item in ranked_items if item.compatibility_gain_pts > 0 and item.rank is not None
    ]
    if positive_measurable:
        top_rank = positive_measurable[0].rank
        winners = [item for item in positive_measurable if item.rank == top_rank]
        is_tie = len(winners) > 1
        for w in winners:
            w.is_tied_top = True
        winner_labels = [w.scenario_label for w in winners]
        lead = winners[0]
        if is_tie:
            names = ", ".join(f"{w.scenario_label} ({w.skill_name})" for w in winners)
            summary = (
                f"Tie at rank #1 (+{lead.gain_per_hour:.3f} pts/h): {names}. "
                "Consider prerequisites met and available study time to choose between them."
            )
            why_first = (
                f"{names} produce the exact same simulated compatibility improvement per estimated "
                f"hour (+{lead.gain_per_hour:.3f} pts/h, +{lead.compatibility_gain_pts:.1f} pts total)."
            )
        else:
            summary = (
                f"Top hypothetical option: {lead.scenario_label} ({lead.skill_name}) — "
                f"+{lead.compatibility_gain_pts:.1f} pts over {lead.estimated_learning_hours:g}h "
                f"(+{lead.gain_per_hour:.3f} pts/h)."
            )
            why_first = (
                f"{lead.scenario_label} ({lead.skill_name}) ranks #1 because it delivers the highest "
                f"simulated compatibility improvement per user-estimated hour (+{lead.gain_per_hour:.3f} pts/h) "
                f"against {role['title']}, raising fit from {baseline_eval.compatibility_score:.1f}% to "
                f"{lead.simulated_role_compatibility:.1f}% (+{lead.compatibility_gain_pts:.1f} pts)."
            )
        req_text = (
            f"Addresses {lead.skill_name} (benchmark {lead.required_level}% with "
            f"{round((lead.importance or 0) * 100)}% role weight inside {role['title']})."
            if lead.is_role_requirement
            else f"{lead.skill_name} is outside the weighted {role['title']} benchmark."
        )
        prereq_text = (
            f"Prerequisites currently unmet: {', '.join(lead.missing_prerequisites)}. "
            "Building prerequisite foundations first may increase actual study time required."
            if lead.missing_prerequisites
            else "All mapped prerequisites are satisfied (or this skill has no prerequisites)."
        )
        validation_text = (
            f"Validate real progress for {lead.skill_name} by completing server-graded Technical "
            "Assessments or a substantive InterviewLab rubric session so ProofVault records verified evidence."
        )
    else:
        is_tie = False
        winner_labels = []
        all_zero_hours = bool(evaluated) and all(
            item.estimated_learning_hours <= 0.0 for item in evaluated
        )
        any_zero_hours_gain = any(
            item.compatibility_gain_pts > 0 and item.estimated_learning_hours <= 0.0
            for item in evaluated
        )
        if all_zero_hours:
            summary = (
                "All scenarios have 0 estimated learning hours. Positive study-hour estimates "
                "are required for efficiency (gain/hour) ranking; hypothetical compatibility "
                "gains are still shown below."
            )
            why_first = (
                "Efficiency ranking is unavailable because positive study-hour estimates are "
                "required to compute gain per hour without dividing by zero or fabricating durations."
            )
        elif any_zero_hours_gain:
            summary = (
                "No scenario can be ranked as a gain/hour winner because positive-gain scenarios "
                "have 0 learning hours entered. Enter positive study-hour estimates for efficiency ranking."
            )
            why_first = (
                "Gain-per-hour requires positive user-estimated learning hours so the system never "
                "fabricates study durations or divides by zero."
            )
        else:
            summary = (
                f"No scenario produces a simulated compatibility improvement over baseline "
                f"({baseline_eval.compatibility_score:.1f}%) for {role['title']}."
            )
            why_first = (
                "Every selected scenario either targets a skill outside this role's weighted benchmarks "
                "or specifies a target proficiency at or below current verified proficiency."
            )
        req_text = (
            f"Select a weighted gap skill from {role['title']} with a target above your current verified level."
        )
        prereq_text = "Review prerequisite readiness inside PathForge or SkillGenome before setting target hours."
        validation_text = (
            "After choosing a target skill, validate actual proficiency through Technical Assessments "
            "or InterviewLab rather than hypothetical scenarios."
        )

    return CareerDecisionCompareResponse(
        is_hypothetical=True,
        mutated_records=False,
        disclaimer=(
            "HYPOTHETICAL SIMULATION: Computed with the deterministic compatibility engine "
            f"({ALGORITHM_VERSION}) using user-estimated learning hours. Never modifies ProofVault, "
            "actual proficiency, readiness, or historical snapshots, and is NOT a hiring probability."
        ),
        algorithm_version=ALGORITHM_VERSION,
        target_role_slug=role["slug"],
        target_role_title=role["title"],
        baseline_compatibility=baseline_eval.compatibility_score,
        baseline_verified_coverage_pct=baseline_eval.verified_coverage_pct,
        has_verified_evidence=has_any_verified,
        recommended_scenario_labels=winner_labels,
        is_tie=is_tie,
        decision_summary=summary,
        explainable_reasoning=DecisionExplainableReasoning(
            why_ranked_first=why_first,
            requirements_addressed=req_text,
            prerequisite_considerations=prereq_text,
            validation_plan=validation_text,
            simulation_limitation=(
                "Simulated compatibility gains assume verified mastery reaches your target proficiency "
                "within the hours you entered. Real progress depends on assessment performance, prior "
                "foundations, and study consistency — not guaranteed employment outcomes."
            ),
        ),
        scenarios=evaluated,
    )
