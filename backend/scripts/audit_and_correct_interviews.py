r"""
Auditable historical InterviewLab evaluation integrity audit & safe correction script.

Never deletes or silently overwrites original user records.
Preserves `original_evaluation` and records corrections inside `audit_corrections`
with algorithm versions, reasons, and timestamps. Excludes invalidated ProofVault
entries from verified competency scoring via `applies_to_technical_competency: False`
and `audit_status: "invalidated_by_interview_guard"`.

Usage (dry-run by default):
  cd backend
  $env:DATABASE_MODE="local"; .\.venv\Scripts\python.exe scripts\audit_and_correct_interviews.py
  $env:DATABASE_MODE="local"; .\.venv\Scripts\python.exe scripts\audit_and_correct_interviews.py --apply
"""

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys
from typing import Any, Dict, List

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.v1.interviews import (  # noqa: E402
    INTERVIEW_ALGORITHM_VERSION,
    _assess_answer_substantiveness,
    _deterministic_rubric_eval,
)
from app.core.config import get_settings  # noqa: E402
from app.database.mongodb import MongoDBManager  # noqa: E402


def audit_interviews(db, *, apply_changes: bool = False) -> Dict[str, Any]:
    """Inspect all historical interview sessions and optionally apply non-destructive corrections."""
    now = datetime.now(timezone.utc).isoformat()
    sessions = list(db.interview_sessions.find({}, {"_id": 0}))
    flagged_responses: List[Dict[str, Any]] = []
    sessions_updated = 0
    evidence_flagged = 0

    for sess in sessions:
        sid = sess.get("id")
        uid = sess.get("user_id")
        iv_type = sess.get("interview_type", "technical")
        responses = list(sess.get("responses") or [])
        session_dirty = False
        new_responses: List[Dict[str, Any]] = []

        for resp in responses:
            q_idx = resp.get("question_index", 0)
            q_prompt = str(resp.get("question_prompt") or "")
            ans_text = str(resp.get("answer_text") or "")
            cur_eval = dict(resp.get("evaluation") or {})
            cur_score = float(cur_eval.get("overall_score") or 0.0)

            is_sub, reason = _assess_answer_substantiveness(
                ans_text, question_prompt=q_prompt, interview_type=iv_type
            )
            if not is_sub and cur_score > 0:
                flagged_responses.append(
                    {
                        "session_id": sid,
                        "user_id": uid,
                        "question_index": q_idx,
                        "previous_score": cur_score,
                        "previous_mode": cur_eval.get("evaluation_mode"),
                        "previous_algorithm_version": cur_eval.get("algorithm_version", "legacy-interview-v1"),
                        "corrected_score": 0.0,
                        "reason": reason,
                        "corrected_algorithm_version": INTERVIEW_ALGORITHM_VERSION,
                    }
                )
                session_dirty = True
                if apply_changes:
                    corrected_eval = _deterministic_rubric_eval(
                        ans_text,
                        q_prompt,
                        ai_status="audit_corrected",
                        ai_message=f"Historical evaluation audited and corrected to 0%: {reason}",
                        substantive=(False, reason),
                        interview_type=iv_type,
                    )
                    correction_entry = {
                        "corrected_at": now,
                        "previous_score": cur_score,
                        "new_score": 0.0,
                        "previous_algorithm_version": cur_eval.get("algorithm_version", "legacy-interview-v1"),
                        "corrected_algorithm_version": INTERVIEW_ALGORITHM_VERSION,
                        "reason": reason,
                    }
                    updated_resp = dict(resp)
                    updated_resp.setdefault("original_evaluation", cur_eval)
                    updated_resp["evaluation"] = corrected_eval
                    audit_list = list(updated_resp.get("audit_corrections") or [])
                    audit_list.append(correction_entry)
                    updated_resp["audit_corrections"] = audit_list
                    new_responses.append(updated_resp)

                    # Flag matching ProofVault evidence without deleting it!
                    ev_res = db.skill_evidence.update_many(
                        {
                            "user_id": uid,
                            "evidence_source": "Interview-supported",
                            "source_metadata.session_id": sid,
                            "source_metadata.question_index": q_idx,
                        },
                        {
                            "$set": {
                                "applies_to_technical_competency": False,
                                "is_verified_source": False,
                                "audit_status": "invalidated_by_interview_guard",
                                "audit_reason": reason,
                                "audit_algorithm_version": INTERVIEW_ALGORITHM_VERSION,
                                "audited_at": now,
                                "original_proficiency_score": cur_score,
                                "proficiency_score": 0,
                            }
                        },
                    )
                    evidence_flagged += int(getattr(ev_res, "modified_count", 0))
                else:
                    new_responses.append(resp)
            else:
                new_responses.append(resp)

        if session_dirty and apply_changes:
            recomputed_avg = (
                round(
                    sum(float(r.get("evaluation", {}).get("overall_score") or 0.0) for r in new_responses)
                    / len(new_responses),
                    1,
                )
                if new_responses
                else None
            )
            audit_history = list(sess.get("audit_history") or [])
            audit_history.append(
                {
                    "audited_at": now,
                    "previous_overall_score": sess.get("overall_score"),
                    "corrected_overall_score": recomputed_avg,
                    "algorithm_version": INTERVIEW_ALGORITHM_VERSION,
                }
            )
            db.interview_sessions.update_one(
                {"id": sid, "user_id": uid},
                {
                    "$set": {
                        "original_overall_score": sess.get("original_overall_score", sess.get("overall_score")),
                        "overall_score": recomputed_avg,
                        "responses": new_responses,
                        "audit_history": audit_history,
                    }
                },
            )
            sessions_updated += 1

    return {
        "sessions_inspected": len(sessions),
        "invalid_responses_found": len(flagged_responses),
        "sessions_updated": sessions_updated,
        "evidence_records_flagged": evidence_flagged,
        "applied": apply_changes,
        "findings": flagged_responses,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit historical InterviewLab evaluations safely.")
    parser.add_argument("--apply", action="store_true", help="Apply non-destructive audit corrections")
    args = parser.parse_args()

    settings = get_settings()
    db = MongoDBManager.get_database(settings)
    result = audit_interviews(db, apply_changes=args.apply)
    print(
        f"InterviewLab Audit: inspected={result['sessions_inspected']} | "
        f"invalid_responses={result['invalid_responses_found']} | "
        f"sessions_updated={result['sessions_updated']} | "
        f"evidence_flagged={result['evidence_records_flagged']} | applied={result['applied']}"
    )
    for finding in result["findings"]:
        print(
            f"  - Session {finding['session_id']} Q{finding['question_index']}: "
            f"{finding['previous_score']}% -> 0.0% ({finding['reason']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
