from datetime import datetime, timezone
from typing import Any, Dict, List, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from pymongo import DESCENDING
from pymongo.database import Database

from app.algorithms.twin_engine import compute_assessment_calibration
from app.repositories.evidence_repository import EvidenceRepository
from app.schemas.auth import UserPublic
from app.security.dependencies import get_current_user, get_db
from app.services.assessment_bank import QUESTION_BANK
from app.services.catalog_data import SKILL_BY_ID
from app.services.history_service import record_competency_snapshot

router = APIRouter(tags=["AptiCore, Technical Assessments & CodeArena"])


class AssessmentSubmission(BaseModel):
    track: Literal["apticore", "technical"]
    answers: Dict[str, int] = Field(min_length=1)
    duration_seconds: int = Field(ge=1, le=7200)


@router.get("/assessments/bank", summary="Fetch validated assessment questions (without answer keys)")
def get_assessment_questions(
    track: Literal["apticore", "technical"] = Query(default="technical"),
) -> Dict[str, Any]:
    questions = [
        {
            "id": q["id"],
            "track": q["track"],
            "topic": q["topic"],
            "aptitude_domain": q.get("aptitude_domain"),
            "skill_id": q["skill_id"],
            "difficulty": q["difficulty"],
            "question": q["question"],
            "options": q["options"],
        }
        for q in QUESTION_BANK
        if q["track"] == track
    ]
    return {"track": track, "count": len(questions), "questions": questions}


@router.post("/assessments/submit", summary="Grade assessment and update ProofVault evidence")
def submit_assessment(
    payload: AssessmentSubmission,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    track_questions = {q["id"]: q for q in QUESTION_BANK if q["track"] == payload.track}
    if not track_questions:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Track not found.")

    correct_count = 0
    total_answered = 0
    review: List[Dict[str, Any]] = []
    topic_stats: Dict[str, Dict[str, Any]] = {}
    domain_stats: Dict[str, Dict[str, int]] = {}

    for qid, q in track_questions.items():
        if qid not in payload.answers:
            continue
        selected = payload.answers[qid]
        total_answered += 1
        is_correct = selected == q["correct_index"]
        if is_correct:
            correct_count += 1

        if payload.track == "technical":
            sid = q.get("skill_id")
            if not sid or sid not in SKILL_BY_ID:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Question {qid} references unknown canonical skill '{sid}'.",
                )
            canonical_name = SKILL_BY_ID[sid]["name"]
            if sid not in topic_stats:
                topic_stats[sid] = {
                    "label": canonical_name,
                    "skill_id": sid,
                    "correct": 0,
                    "total": 0,
                    "question_ids": [],
                    "correct_question_ids": [],
                    "question_outcomes": {},
                    "difficulties": [],
                }
            stat = topic_stats[sid]
            stat["total"] += 1
            stat["question_ids"].append(qid)
            stat["difficulties"].append(q["difficulty"])
            stat["question_outcomes"][qid] = {
                "is_correct": is_correct,
                "difficulty": q["difficulty"],
            }
            if is_correct:
                stat["correct"] += 1
                stat["correct_question_ids"].append(qid)
        else:
            t_label = q["topic"]
            if t_label not in topic_stats:
                topic_stats[t_label] = {
                    "label": t_label,
                    "skill_id": None,
                    "correct": 0,
                    "total": 0,
                }
            topic_stats[t_label]["total"] += 1
            if is_correct:
                topic_stats[t_label]["correct"] += 1

            domain = str(q.get("aptitude_domain") or "quantitative")
            if domain not in domain_stats:
                domain_stats[domain] = {"correct": 0, "total": 0}
            domain_stats[domain]["total"] += 1
            if is_correct:
                domain_stats[domain]["correct"] += 1

        review.append(
            {
                "question_id": qid,
                "topic": SKILL_BY_ID[q["skill_id"]]["name"] if q.get("skill_id") in SKILL_BY_ID else q["topic"],
                "selected_index": selected,
                "correct_index": q["correct_index"],
                "is_correct": is_correct,
                "explanation": q["explanation"],
            }
        )

    if total_answered == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Submit at least one valid question ID for the selected track.",
        )

    accuracy_pct = round((correct_count / total_answered) * 100.0, 1)
    weak_topics = [
        stat["label"]
        for stat in topic_stats.values()
        if (stat["correct"] / stat["total"]) < 0.6
    ]

    domain_breakdown = {
        dom: {
            "correct": d["correct"],
            "total": d["total"],
            "accuracy_pct": round((d["correct"] / d["total"]) * 100.0, 1),
        }
        for dom, d in domain_stats.items()
    }

    attempt_doc: Dict[str, Any] = {
        "id": str(uuid4()),
        "user_id": current_user.id,
        "track": payload.track,
        "total_questions": total_answered,
        "correct_count": correct_count,
        "accuracy_pct": accuracy_pct,
        "duration_seconds": payload.duration_seconds,
        "weak_topics": weak_topics,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    if domain_breakdown:
        attempt_doc["domain_breakdown"] = domain_breakdown
    db.assessment_attempts.insert_one(dict(attempt_doc))

    # Update ProofVault only for canonical Technical competencies; keep AptiCore in readiness Aptitude pillar
    evidence_repo = EvidenceRepository(db)
    evidence_updates: List[str] = []
    if payload.track == "technical":
        for sid, stat in topic_stats.items():
            raw_accuracy_pct = round((stat["correct"] / stat["total"]) * 100.0, 1)
            cal = compute_assessment_calibration(
                raw_accuracy_pct=raw_accuracy_pct,
                distinct_questions_count=len(set(stat["question_ids"])),
                difficulties=stat["difficulties"],
            )
            evidence_repo.add_evidence(
                user_id=current_user.id,
                skill_name=stat["label"],
                proficiency_score=cal["calibrated_proficiency"],
                evidence_source="Assessment-supported",
                artifact_title=f"Technical Assessment ({stat['label']}: {stat['correct']}/{stat['total']})",
                notes=(
                    f"Raw accuracy {raw_accuracy_pct}% ({stat['correct']}/{stat['total']}); "
                    f"confidence-calibrated estimate {cal['calibrated_proficiency']}% ({cal['confidence_label']})."
                ),
                verified_by_system=True,
                require_canonical=True,
                source_metadata={
                    "attempt_id": attempt_doc["id"],
                    "track": payload.track,
                    "question_ids": stat["question_ids"],
                    "correct_question_ids": stat["correct_question_ids"],
                    "question_outcomes": stat["question_outcomes"],
                    "correct_count": stat["correct"],
                    "total_questions": stat["total"],
                    "raw_accuracy_pct": raw_accuracy_pct,
                    "calibrated_proficiency": cal["calibrated_proficiency"],
                    "evidence_confidence": cal["evidence_confidence"],
                    "confidence_label": cal["confidence_label"],
                    "difficulties": stat["difficulties"],
                },
            )
            evidence_updates.append(
                f"{stat['label']}: {raw_accuracy_pct}% raw ({stat['correct']}/{stat['total']}, "
                f"calibrated {cal['calibrated_proficiency']}%)"
            )
    else:
        for dom_name, dom_vals in domain_breakdown.items():
            evidence_updates.append(
                f"AptiCore {dom_name.title()}: {dom_vals['accuracy_pct']}% ({dom_vals['correct']}/{dom_vals['total']})"
            )
        if not evidence_updates:
            evidence_updates.append(f"AptiCore ({accuracy_pct}%)")

    record_competency_snapshot(db, current_user.id, f"assessment:{payload.track}")
    return {
        "attempt": attempt_doc,
        "review": review,
        "weak_topics": weak_topics,
        "proofvault_updated": evidence_updates,
    }


@router.get("/assessments/history", summary="List user's past assessment attempts")
def list_assessment_history(
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> List[Dict[str, Any]]:
    return list(
        db.assessment_attempts.find({"user_id": current_user.id}, {"_id": 0}).sort(
            "created_at", DESCENDING
        )
    )
