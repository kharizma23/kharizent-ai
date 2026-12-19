from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pymongo import DESCENDING
from pymongo.database import Database

from app.algorithms.twin_engine import VERIFIED_SOURCES, compute_assessment_calibration
from app.services.catalog_data import SKILL_BY_ID, canonicalize_skill_reference

_FRAC_RE = re.compile(r"\b(\d+)\s*/\s*(\d+)\b")

_SCORE_PRESENTATION: Dict[tuple[str, bool], tuple[str, str, bool]] = {
    (
        "Assessment-supported",
        True,
    ): (
        "Measured assessment score",
        "Calibrated from raw MCQ accuracy and distinct question coverage (4-question target heuristic).",
        True,
    ),
    (
        "Interview-supported",
        True,
    ): (
        "InterviewLab evaluation score",
        "Evaluated score computed from structured InterviewLab rubric criteria.",
        True,
    ),
    (
        "Project-supported",
        True,
    ): (
        "Verified project evaluation",
        "Project evidence validated through a verified evaluation pipeline.",
        True,
    ),
    (
        "Project-supported",
        False,
    ): (
        "Unverified project claim (self-submitted)",
        "Self-submitted project evidence; repository and code quality are not independently verified.",
        False,
    ),
    (
        "Certification",
        False,
    ): (
        "Unverified certification claim",
        "Self-submitted certification record; issuer verification is not automated.",
        False,
    ),
    (
        "Self-reported",
        False,
    ): (
        "Self-reported proficiency — Unverified",
        "User self-assessment; treated strictly as an unverified claim.",
        False,
    ),
    (
        "Resume-mentioned",
        False,
    ): (
        "Resume-mentioned — Proficiency not assessed",
        "Internal unverified claim baseline weight (60) used for secondary alignment only; proficiency has not been measured.",
        False,
    ),
}


def enrich_evidence_presentation(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Attach truthful score labels, canonical names, and calibration metadata on read/write."""
    enriched = dict(doc)
    source = str(enriched.get("evidence_source") or "Self-reported")
    meta = enriched.get("source_metadata") or {}
    is_apticore_doc = meta.get("track") == "apticore" or str(
        enriched.get("artifact_title") or ""
    ).startswith("AptiCore Diagnostic")
    applies = (enriched.get("applies_to_technical_competency", True) is not False) and (
        not is_apticore_doc
    )

    # Canonicalize on read when legacy aliases exist, while flagging reclassified AptiCore cleanly
    if applies:
        sid, canonical_name, is_known = canonicalize_skill_reference(
            str(enriched.get("skill_id") or enriched.get("skill_name") or "")
        )
        if not is_known and enriched.get("skill_name"):
            sid, canonical_name, is_known = canonicalize_skill_reference(str(enriched["skill_name"]))
        enriched["skill_id"] = sid
        enriched["skill_name"] = canonical_name
        enriched["is_canonical_skill"] = is_known
    else:
        if is_apticore_doc and str(enriched.get("skill_id") or "") == "communication":
            enriched["skill_id"] = "apticore-aggregate"
            enriched["skill_name"] = "AptiCore General Aptitude (Aggregate)"
            enriched["category"] = "Aptitude"
        enriched["is_canonical_skill"] = False

    is_verified = (
        bool(enriched.get("is_verified_source", False))
        and (source in VERIFIED_SOURCES)
        and (enriched.get("audit_status") != "invalidated_by_interview_guard")
    )
    enriched["is_verified_source"] = is_verified
    enriched["applies_to_technical_competency"] = applies and (
        enriched.get("audit_status") != "invalidated_by_interview_guard"
    )
    if enriched.get("audit_status") == "invalidated_by_interview_guard":
        enriched["verification_status"] = "Invalidated Historical Interview Evaluation"
        enriched["score_label"] = "Excluded by Interview Integrity Guard (0%)"
        enriched["score_explanation"] = (
            enriched.get("audit_reason")
            or "Historical interview answer failed substantiveness verification; preserved for audit only."
        )
        enriched["proficiency_is_measured"] = False
        return enriched
    if source == "Assessment-supported" and is_verified:
        c_cnt = meta.get("correct_count")
        t_cnt = meta.get("total_questions")
        if c_cnt is None or t_cnt is None:
            frac = _FRAC_RE.search(str(enriched.get("artifact_title") or ""))
            if frac:
                c_cnt = int(frac.group(1))
                t_cnt = int(frac.group(2))
        if c_cnt is not None and t_cnt:
            raw_acc = float(meta.get("raw_accuracy_pct", (int(c_cnt) / max(1, int(t_cnt))) * 100.0))
            if not applies:
                enriched["raw_accuracy_pct"] = round(raw_acc, 1)
                enriched["correct_count"] = int(c_cnt)
                enriched["total_questions"] = int(t_cnt)
                enriched["evidence_confidence"] = round(min(1.0, int(t_cnt) / 8.0), 2)
                enriched["confidence_label"] = "AptiCore General Aptitude"
                enriched["calibrated_proficiency"] = None
                enriched["verification_status"] = "Aptitude Assessment Record"
                enriched["score_label"] = f"Raw AptiCore score: {round(raw_acc, 1)}%"
                enriched["score_explanation"] = (
                    "General quantitative, logical, and verbal aptitude score; feeds AptiCore "
                    "readiness rather than Technical Communication competency."
                )
                enriched["proficiency_is_measured"] = True
                return enriched

            diffs = meta.get("difficulties") or ["Intermediate"]
            cal = compute_assessment_calibration(
                raw_accuracy_pct=raw_acc,
                distinct_questions_count=int(t_cnt),
                difficulties=list(diffs) if isinstance(diffs, list) else ["Intermediate"],
            )
            enriched["raw_accuracy_pct"] = cal["raw_accuracy_pct"]
            enriched["correct_count"] = int(c_cnt)
            enriched["total_questions"] = int(t_cnt)
            enriched["evidence_confidence"] = cal["evidence_confidence"]
            enriched["confidence_label"] = cal["confidence_label"]
            enriched["calibrated_proficiency"] = cal["calibrated_proficiency"]

    default_label, default_expl, is_measured = _SCORE_PRESENTATION.get(
        (source, is_verified),
        (
            "Unverified claim",
            "Self-submitted or unverified competency claim.",
            False,
        ),
    )
    if (
        source == "Assessment-supported"
        and is_verified
        and (enriched.get("calibrated_proficiency") == 0 or int(enriched.get("proficiency_score") or 0) == 0)
    ):
        enriched["verification_status"] = "Assessed — Needs Practice (0% Demonstrated)"
        enriched["score_label"] = "Authenticated Assessment Record (0% Demonstrated — Not Proven)"
        enriched["score_explanation"] = (
            "Assessment attempt was authenticated by the system, but 0% accuracy was demonstrated. "
            "Counted as assessed zero performance rather than verified proficiency."
        )
    elif source == "Interview-supported" and is_verified and int(enriched.get("proficiency_score") or 0) == 0:
        enriched["verification_status"] = "Interview Attempt — 0% Demonstrated"
        enriched["score_label"] = "Authenticated Interview Attempt (0% Demonstrated)"
    else:
        enriched["verification_status"] = (
            "Verified System Evidence" if is_verified else "Unverified Claim"
        )
    enriched["score_label"] = enriched.get("score_label") or default_label
    enriched["score_explanation"] = enriched.get("score_explanation") or default_expl
    enriched["proficiency_is_measured"] = bool(
        enriched.get("proficiency_is_measured", is_measured)
    )
    return enriched


class EvidenceRepository:
    """User-isolated ProofVault persistence in MongoDB."""

    def __init__(self, db: Database) -> None:
        self._collection = db.skill_evidence

    def list_for_user(self, user_id: str) -> List[Dict[str, Any]]:
        cursor = self._collection.find({"user_id": user_id}, {"_id": 0}).sort(
            "created_at", DESCENDING
        )
        return [enrich_evidence_presentation(doc) for doc in cursor]

    def add_evidence(
        self,
        user_id: str,
        skill_name: str,
        proficiency_score: int,
        evidence_source: str,
        artifact_title: str,
        artifact_url: str | None = None,
        notes: str | None = None,
        verified_by_system: bool = False,
        source_metadata: Optional[Dict[str, Any]] = None,
        require_canonical: bool = False,
    ) -> Dict[str, Any]:
        sid, canonical_name, is_known = canonicalize_skill_reference(skill_name)
        if require_canonical and not is_known:
            raise ValueError(
                f"Unknown skill '{skill_name}'. Select a valid skill from the canonical taxonomy."
            )
        meta = SKILL_BY_ID.get(sid)
        is_verified = verified_by_system and (evidence_source in VERIFIED_SOURCES)

        eff_score = int(proficiency_score)
        if source_metadata and "calibrated_proficiency" in source_metadata:
            eff_score = int(source_metadata["calibrated_proficiency"])

        if is_verified and eff_score >= 65:
            strength = "Strong"
        elif is_verified and eff_score > 0:
            strength = "Moderate"
        elif is_verified:
            strength = "Low"
        elif proficiency_score >= 55:
            strength = "Moderate"
        else:
            strength = "Low"

        doc: Dict[str, Any] = {
            "id": str(uuid4()),
            "user_id": user_id,
            "skill_id": sid,
            "skill_name": canonical_name,
            "category": meta["category"] if meta else "General",
            "proficiency_score": eff_score,
            "evidence_source": evidence_source,
            "evidence_strength": strength,
            "is_verified_source": is_verified,
            "is_canonical_skill": is_known,
            "applies_to_technical_competency": True,
            "artifact_title": artifact_title.strip(),
            "artifact_url": artifact_url.strip() if artifact_url else None,
            "source_metadata": source_metadata,
            "notes": notes.strip() if notes else None,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        doc = enrich_evidence_presentation(doc)
        self._collection.insert_one(dict(doc))
        return doc

    def delete_evidence(self, user_id: str, evidence_id: str) -> bool:
        result = self._collection.delete_one({"id": evidence_id, "user_id": user_id})
        return result.deleted_count > 0
