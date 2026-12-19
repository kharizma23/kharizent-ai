"""
CodeArena — Comprehensive Coding Practice Platform API.
Provides search, filtering, sorting, pagination, editable draft persistence,
bookmarks, revision tracking, Twin-personalized recommendations, and safe
import validation without executing arbitrary user code on the FastAPI host.
"""

from collections import Counter
from datetime import datetime, timezone
import math
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from pymongo import DESCENDING
from pymongo.database import Database

from app.algorithms.twin_engine import compute_live_twin
from app.repositories.evidence_repository import EvidenceRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.auth import UserPublic
from app.security.dependencies import get_current_user, get_db, get_optional_user
from app.services.codearena_data import (
    BUILTIN_CODEARENA_PROBLEMS,
    CODEARENA_TOPICS,
    CodeArenaProblemSchema,
    compute_problem_fingerprint,
)

router = APIRouter(prefix="/codearena", tags=["CodeArena Practice Platform"])

EXECUTION_NOTICE = (
    "Practice-Only Workspace: Interactive server-side Python execution is intentionally disabled "
    "in this deployment because no isolated container/judge sandbox is attached. Arbitrary user "
    "Python code is never executed on the FastAPI host. Opening a problem, viewing a solution, or "
    "manually marking a problem complete never awards verified ProofVault competency."
)

DIFFICULTY_ORDER = {"Easy": 1, "Medium": 2, "Hard": 3}

# Strict mapping ONLY to genuine coding/algorithmic competencies where CodeArena puzzles apply.
# Never map non-algorithmic skills (e.g., REST APIs, FastAPI, SQL, MongoDB, Testing, Docker, Git)
# to string/hashing/DSA practice puzzles.
SKILL_TO_CODEARENA_TOPICS: Dict[str, List[str]] = {
    "dsa": [
        "Arrays",
        "Strings",
        "Hashing",
        "Sorting",
        "Searching",
        "Recursion",
        "Linked Lists",
        "Stacks",
        "Queues",
        "Trees",
        "Graphs",
        "Dynamic Programming",
        "Greedy Algorithms",
        "Backtracking",
        "Bit Manipulation",
    ],
    "python": ["Python Fundamentals", "Strings", "Hashing", "Arrays"],
    "oop": ["Python Fundamentals", "Linked Lists", "Stacks", "Queues"],
    "ml": ["Mathematics", "Arrays", "Sorting", "Dynamic Programming"],
}

# Explicit topic-level skill mapping so every problem cites only genuinely relevant skill gaps
TOPIC_TO_CANONICAL_SKILLS: Dict[str, List[str]] = {
    "Arrays": ["dsa", "python", "ml"],
    "Strings": ["dsa", "python"],
    "Hashing": ["dsa", "python"],
    "Python Fundamentals": ["python", "oop"],
    "Mathematics": ["ml", "dsa"],
    "Sorting": ["dsa", "ml"],
    "Searching": ["dsa"],
    "Recursion": ["dsa", "python"],
    "Linked Lists": ["dsa", "oop"],
    "Stacks": ["dsa", "oop"],
    "Queues": ["dsa", "oop"],
    "Trees": ["dsa"],
    "Graphs": ["dsa"],
    "Dynamic Programming": ["dsa", "ml"],
    "Greedy Algorithms": ["dsa"],
    "Backtracking": ["dsa"],
    "Bit Manipulation": ["dsa"],
}

STATUS_RANK: Dict[str, int] = {
    "unattempted": 0,
    "attempted": 1,
    "self_completed": 2,
    "system_verified": 3,
}


class ProgressUpdateRequest(BaseModel):
    draft_code: Optional[str] = Field(default=None, max_length=20000)
    bookmarked: Optional[bool] = None
    status: Optional[Literal["unattempted", "attempted", "self_completed"]] = None
    hints_revealed: Optional[int] = Field(default=None, ge=0, le=10)
    viewed_solution: Optional[bool] = None
    notes: Optional[str] = Field(default=None, max_length=4000)
    increment_revision: bool = False
    action_label: Optional[str] = Field(default=None, max_length=100)


class ImportValidateRequest(BaseModel):
    problems: List[Dict[str, Any]] = Field(min_length=1, max_length=500)


def _load_full_catalog(db: Database | None) -> List[Dict[str, Any]]:
    """Combine built-in original problems with any validated imported problems in MongoDB."""
    problems = list(BUILTIN_CODEARENA_PROBLEMS)
    seen_ids = {p["id"] for p in problems}
    if db is not None:
        try:
            custom_docs = list(db.codearena_custom_problems.find({}, {"_id": 0}))
            for doc in custom_docs:
                if doc.get("id") and doc["id"] not in seen_ids:
                    problems.append(doc)
                    seen_ids.add(doc["id"])
        except Exception:
            # Never break built-in catalog if optional custom collection is unavailable
            pass
    return problems


def _serialize_problem_for_client(
    problem: Dict[str, Any],
    *,
    progress: Optional[Dict[str, Any]] = None,
    include_solution: bool = True,
) -> Dict[str, Any]:
    """Attach safe progress metadata without fabricating verified competency."""
    item = dict(problem)
    item.setdefault("source", "kharizent_original")
    item.setdefault("license", "Original / Project MIT")
    item["user_progress"] = {
        "status": (progress or {}).get("status", "unattempted"),
        "bookmarked": bool((progress or {}).get("bookmarked", False)),
        "revision_count": int((progress or {}).get("revision_count", 0)),
        "viewed_solution": bool((progress or {}).get("viewed_solution", False)),
        "hints_revealed": int((progress or {}).get("hints_revealed", 0)),
        "draft_code": (progress or {}).get("draft_code"),
        "notes": (progress or {}).get("notes", ""),
        "last_practiced_at": (progress or {}).get("last_practiced_at"),
        "history": (progress or {}).get("history", [])[-10:],
        "grants_verified_competency": False,
    }
    if not include_solution:
        item.pop("reference_solution", None)
    return item


def _compute_recommendations_bundle(
    user: UserPublic,
    db: Database,
    catalog: List[Dict[str, Any]],
    progress_map: Dict[str, Dict[str, Any]],
) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Rank CodeArena problems strictly against genuinely relevant Twin coding/algorithmic gaps.
    Returns (coding_recommendations, non_coding_gap_suggestions).
    Never maps REST APIs / SQL / Testing / FastAPI gaps onto string/hash puzzles.
    """
    profile = ProfileRepository(db).ensure_initial_profile(
        user_id=user.id, email=user.email, full_name=user.full_name
    )
    evidence_docs = EvidenceRepository(db).list_for_user(user.id)
    twin = compute_live_twin(
        user_id=user.id,
        target_role_slug=profile.get("target_role_slug") or "backend-engineer",
        career_interests=profile.get("career_interests", []),
        self_reported_skills=profile.get("self_reported_skills", []),
        evidence_docs=evidence_docs,
    )

    gaps_by_skill_id = {g.skill_id: g for g in twin.gap_matrix}
    non_coding_suggestions: List[Dict[str, Any]] = []
    for gap in twin.gap_matrix:
        if gap.skill_id not in SKILL_TO_CODEARENA_TOPICS:
            non_coding_suggestions.append(
                {
                    "skill_id": gap.skill_id,
                    "skill_name": gap.skill_name,
                    "current_verified": gap.current_verified,
                    "required_level": gap.required_level,
                    "gap_magnitude": gap.gap_magnitude,
                    "recommended_module": "Technical Assessments & PathForge",
                    "action_label": f"Practice {gap.skill_name} in PathForge / Assessments",
                    "action_url": "/pathforge",
                    "reason": (
                        f"No dedicated CodeArena coding puzzle maps directly to {gap.skill_name}; "
                        "use PathForge milestones or Technical Assessments instead."
                    ),
                }
            )

    recs: List[Dict[str, Any]] = []
    for prob in catalog:
        prog = progress_map.get(prob["id"]) or {}
        st = prog.get("status", "unattempted")
        if st == "system_verified":
            continue

        # Identify genuinely relevant gaps for THIS specific problem's skill_id + topic
        relevant_skill_ids: List[str] = []
        prob_sid = str(prob.get("skill_id") or "")
        if prob_sid in SKILL_TO_CODEARENA_TOPICS:
            relevant_skill_ids.append(prob_sid)
        for sid in TOPIC_TO_CANONICAL_SKILLS.get(prob["topic"], []):
            if sid not in relevant_skill_ids:
                relevant_skill_ids.append(sid)

        matching_gaps = [
            gaps_by_skill_id[sid]
            for sid in relevant_skill_ids
            if sid in gaps_by_skill_id
        ]
        # Prefer gap matching the problem's primary skill_id first, then highest importance*gap
        best_gap = (
            max(
                matching_gaps,
                key=lambda g: (
                    1 if g.skill_id == prob_sid else 0,
                    g.importance * g.gap_magnitude,
                ),
            )
            if matching_gaps
            else None
        )

        if best_gap is not None:
            gap_score = round(best_gap.importance * best_gap.gap_magnitude, 1)
            prereq_bonus = 6.0 if best_gap.prerequisites_met else 0.0
            reason = (
                f"Supports practice for {best_gap.skill_name} "
                f"({best_gap.current_verified}% vs {best_gap.required_level}% benchmark)"
            )
            matched_skill_id = best_gap.skill_id
        else:
            gap_score = 8.0
            prereq_bonus = 2.0
            fallback_label = (
                "Python" if prob_sid == "python" else "Data Structures & Algorithms"
            )
            reason = f"Supports practice for {fallback_label} fundamentals ({prob['topic']})"
            matched_skill_id = prob_sid or "dsa"

        # Prefer unattempted Easy/Medium problems first to build confidence smoothly
        diff_bonus = 12.0 if prob["difficulty"] == "Easy" else 8.0 if prob["difficulty"] == "Medium" else 4.0
        status_bonus = 15.0 if st == "unattempted" else 10.0 if st == "attempted" else 2.0
        recs.append(
            {
                "problem_id": prob["id"],
                "title": prob["title"],
                "topic": prob["topic"],
                "skill_id": prob["skill_id"],
                "matched_skill_id": matched_skill_id,
                "difficulty": prob["difficulty"],
                "status": st,
                "recommendation_score": round(gap_score + prereq_bonus + diff_bonus + status_bonus, 1),
                "reason": reason,
            }
        )

    recs.sort(key=lambda r: (-r["recommendation_score"], DIFFICULTY_ORDER.get(r["difficulty"], 9), r["title"]))
    return recs, non_coding_suggestions


def _compute_recommended_ids(
    user: UserPublic,
    db: Database,
    catalog: List[Dict[str, Any]],
    progress_map: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    recs, _ = _compute_recommendations_bundle(user, db, catalog, progress_map)
    return recs


@router.get("/problems", summary="Search, filter, sort, and paginate CodeArena problems")
def list_codearena_problems(
    q: str = Query(default="", max_length=120),
    difficulty: str = Query(default="", max_length=20),
    topic: str = Query(default="", max_length=60),
    skill_id: str = Query(default="", max_length=40),
    status_filter: str = Query(default="", alias="status", max_length=30),
    bookmarked_only: bool = Query(default=False),
    sort: Literal["recommended", "title_asc", "difficulty_asc", "difficulty_desc", "topic", "recent"] = Query(default="difficulty_asc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=120),
    current_user: UserPublic | None = Depends(get_optional_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    catalog = _load_full_catalog(db)
    progress_map: Dict[str, Dict[str, Any]] = {}
    if current_user is not None:
        docs = db.codearena_progress.find({"user_id": current_user.id}, {"_id": 0})
        progress_map = {d["problem_id"]: d for d in docs}

    filtered = list(catalog)
    query_text = q.strip().lower()
    if query_text:
        filtered = [
            p
            for p in filtered
            if query_text in p["title"].lower()
            or query_text in p["topic"].lower()
            or query_text in p["problem_statement"].lower()
            or any(query_text in tag.lower() for tag in (p.get("tags") or []))
            or query_text in p["id"].lower()
        ]

    if difficulty and difficulty.lower() != "all":
        diff_norm = difficulty.strip().lower()
        filtered = [p for p in filtered if p["difficulty"].lower() == diff_norm]

    if topic and topic.lower() != "all":
        topic_norm = topic.strip().lower()
        filtered = [p for p in filtered if p["topic"].lower() == topic_norm]

    if skill_id and skill_id.lower() != "all":
        sid_norm = skill_id.strip().lower()
        filtered = [p for p in filtered if str(p.get("skill_id", "")).lower() == sid_norm]

    if status_filter and status_filter.lower() != "all":
        st_norm = status_filter.strip().lower()
        filtered = [
            p
            for p in filtered
            if (progress_map.get(p["id"]) or {}).get("status", "unattempted").lower() == st_norm
        ]

    if bookmarked_only:
        filtered = [p for p in filtered if bool((progress_map.get(p["id"]) or {}).get("bookmarked", False))]

    if sort == "title_asc":
        filtered.sort(key=lambda p: p["title"].lower())
    elif sort == "difficulty_asc":
        filtered.sort(key=lambda p: (DIFFICULTY_ORDER.get(p["difficulty"], 9), p["topic"], p["title"]))
    elif sort == "difficulty_desc":
        filtered.sort(key=lambda p: (-DIFFICULTY_ORDER.get(p["difficulty"], 0), p["topic"], p["title"]))
    elif sort == "topic":
        filtered.sort(key=lambda p: (p["topic"], DIFFICULTY_ORDER.get(p["difficulty"], 9), p["title"]))
    elif sort == "recent":
        filtered.sort(
            key=lambda p: str((progress_map.get(p["id"]) or {}).get("last_practiced_at") or ""),
            reverse=True,
        )
    elif sort == "recommended" and current_user is not None:
        rec_order = {
            r["problem_id"]: idx
            for idx, r in enumerate(_compute_recommended_ids(current_user, db, catalog, progress_map))
        }
        filtered.sort(key=lambda p: (rec_order.get(p["id"], 9999), DIFFICULTY_ORDER.get(p["difficulty"], 9)))
    else:
        filtered.sort(key=lambda p: (DIFFICULTY_ORDER.get(p["difficulty"], 9), p["topic"], p["title"]))

    total_catalog = len(catalog)
    filtered_count = len(filtered)
    total_pages = max(1, math.ceil(filtered_count / page_size))
    safe_page = min(page, total_pages)
    start = (safe_page - 1) * page_size
    page_items = filtered[start : start + page_size]

    diff_counts = dict(Counter(p["difficulty"] for p in catalog))
    topic_counts = dict(Counter(p["topic"] for p in catalog))
    custom_count = max(0, total_catalog - len(BUILTIN_CODEARENA_PROBLEMS))

    return {
        "execution_enabled": False,
        "execution_limitation_notice": EXECUTION_NOTICE,
        "catalog_summary": {
            "total_validated_problems": total_catalog,
            "builtin_original_count": len(BUILTIN_CODEARENA_PROBLEMS),
            "imported_custom_count": custom_count,
            "topics_count": len(topic_counts),
            "difficulty_counts": {
                "Easy": diff_counts.get("Easy", 0),
                "Medium": diff_counts.get("Medium", 0),
                "Hard": diff_counts.get("Hard", 0),
            },
            "topic_counts": topic_counts,
            "target_expansion_note": (
                f"Currently ships {total_catalog} genuinely distinct, original, test-case-verified "
                "problems across 17 CS topics (no duplicate fillers or proprietary problems). "
                "Use scripts/import_codearena_problems.py to validate and import licensed packs toward 1,000+ problems."
            ),
        },
        "total_catalog_count": total_catalog,
        "filtered_count": filtered_count,
        "page": safe_page,
        "page_size": page_size,
        "total_pages": total_pages,
        "topics": CODEARENA_TOPICS,
        "problems": [
            _serialize_problem_for_client(p, progress=progress_map.get(p["id"]))
            for p in page_items
        ],
    }


@router.get("/problems/{problem_id}", summary="Get full CodeArena problem detail and saved draft")
def get_codearena_problem(
    problem_id: str,
    current_user: UserPublic | None = Depends(get_optional_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    catalog = _load_full_catalog(db)
    prob = next((p for p in catalog if p["id"] == problem_id or p["slug"] == problem_id), None)
    if not prob:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CodeArena problem not found.")
    prog = None
    if current_user is not None:
        prog = db.codearena_progress.find_one(
            {"user_id": current_user.id, "problem_id": prob["id"]}, {"_id": 0}
        )
    return {
        "execution_enabled": False,
        "execution_limitation_notice": EXECUTION_NOTICE,
        "problem": _serialize_problem_for_client(prob, progress=prog),
    }


@router.get("/progress", summary="Get authenticated user's CodeArena practice progress & history")
def get_codearena_progress(
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    docs = list(
        db.codearena_progress.find({"user_id": current_user.id}, {"_id": 0}).sort(
            "last_practiced_at", DESCENDING
        )
    )
    attempted = sum(1 for d in docs if d.get("status") == "attempted")
    self_completed = sum(1 for d in docs if d.get("status") == "self_completed")
    system_verified = sum(1 for d in docs if d.get("status") == "system_verified")
    bookmarked = sum(1 for d in docs if d.get("bookmarked"))
    revisions = sum(int(d.get("revision_count", 0)) for d in docs)

    return {
        "attempted_count": attempted,
        "self_completed_count": self_completed,
        "system_verified_count": system_verified,
        "bookmarked_count": bookmarked,
        "total_revisions": revisions,
        "grants_verified_competency": False,
        "recent_history": docs[:15],
        "note": (
            "Self-completed and attempted statuses track personal practice only. "
            "System-verified status requires an isolated judge execution environment (not attached in this deployment)."
        ),
    }


@router.get("/recommendations", summary="Get personalized CodeArena recommendations from Twin gaps")
def get_codearena_recommendations(
    limit: int = Query(default=6, ge=1, le=20),
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    catalog = _load_full_catalog(db)
    docs = db.codearena_progress.find({"user_id": current_user.id}, {"_id": 0})
    progress_map = {d["problem_id"]: d for d in docs}
    recs, non_coding = _compute_recommendations_bundle(current_user, db, catalog, progress_map)
    return {
        "recommendations": recs[:limit],
        "non_coding_gap_suggestions": non_coding[:4],
        "execution_enabled": False,
    }


@router.put("/problems/{problem_id}/progress", summary="Persist editable draft, bookmark, status, or revision")
def update_codearena_progress(
    problem_id: str,
    payload: ProgressUpdateRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    catalog = _load_full_catalog(db)
    prob = next((p for p in catalog if p["id"] == problem_id), None)
    if not prob:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CodeArena problem not found.")

    query = {"user_id": current_user.id, "problem_id": problem_id}
    existing = db.codearena_progress.find_one(query, {"_id": 0}) or {}
    now = datetime.now(timezone.utc).isoformat()

    set_fields: Dict[str, Any] = {
        "user_id": current_user.id,
        "problem_id": problem_id,
        "problem_title": prob["title"],
        "topic": prob["topic"],
        "difficulty": prob["difficulty"],
        "last_practiced_at": now,
    }
    set_on_insert: Dict[str, Any] = {}
    inc_fields: Dict[str, int] = {}
    max_fields: Dict[str, int] = {}

    if payload.draft_code is not None:
        set_fields["draft_code"] = payload.draft_code
    if payload.bookmarked is not None:
        set_fields["bookmarked"] = bool(payload.bookmarked)
    elif "bookmarked" not in existing:
        set_on_insert["bookmarked"] = False
    if payload.notes is not None:
        set_fields["notes"] = payload.notes
    elif "notes" not in existing:
        set_on_insert["notes"] = ""
    if payload.viewed_solution is not None and payload.viewed_solution:
        set_fields["viewed_solution"] = True
    elif "viewed_solution" not in existing:
        set_on_insert["viewed_solution"] = False

    if payload.hints_revealed is not None:
        max_fields["hints_revealed"] = int(payload.hints_revealed)
    elif "hints_revealed" not in existing:
        set_on_insert["hints_revealed"] = 0

    if payload.increment_revision:
        inc_fields["revision_count"] = 1
    elif "revision_count" not in existing:
        set_on_insert["revision_count"] = 0

    # Monotonic status protection: NEVER downgrade self_completed -> attempted or system_verified -> lower
    current_status = str(existing.get("status") or "unattempted")
    current_rank = STATUS_RANK.get(current_status, 0)
    if payload.status is not None:
        requested_rank = STATUS_RANK.get(payload.status, 0)
        if requested_rank >= current_rank:
            set_fields["status"] = payload.status
        else:
            # Preserve existing higher status strictly (prevents accidental/racing downgrades)
            set_fields["status"] = current_status
    elif not existing:
        set_on_insert["status"] = "attempted" if payload.draft_code else "unattempted"
    elif current_status == "unattempted" and payload.draft_code:
        set_fields["status"] = "attempted"

    event = payload.action_label or (
        "revision_logged"
        if payload.increment_revision
        else f"status:{set_fields.get('status', payload.status)}"
        if payload.status is not None
        else "draft_saved"
        if payload.draft_code is not None
        else "bookmark_updated"
        if payload.bookmarked is not None
        else "practice_updated"
    )

    update_doc: Dict[str, Any] = {
        "$set": set_fields,
        "$push": {
            "history": {
                "$each": [{"event": event, "timestamp": now}],
                "$slice": -20,
            }
        },
    }
    if set_on_insert:
        update_doc["$setOnInsert"] = set_on_insert
    if inc_fields:
        update_doc["$inc"] = inc_fields
    if max_fields:
        update_doc["$max"] = max_fields

    db.codearena_progress.update_one(query, update_doc, upsert=True)
    saved = db.codearena_progress.find_one(query, {"_id": 0})
    return {
        "saved": True,
        "status_preserved": (
            payload.status is not None
            and STATUS_RANK.get(payload.status, 0) < current_rank
        ),
        "grants_verified_competency": False,
        "progress": saved,
    }


@router.post("/import/validate", summary="Validate external licensed CodeArena problem JSON pack without execution")
def validate_problem_import_pack(
    payload: ImportValidateRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    _ = current_user
    catalog = _load_full_catalog(db)
    existing_ids = {p["id"] for p in catalog}
    existing_slugs = {p["slug"] for p in catalog}
    existing_fps = {compute_problem_fingerprint(p["title"], p["problem_statement"]) for p in catalog}

    valid_items: List[str] = []
    rejected: List[Dict[str, Any]] = []
    for idx, raw in enumerate(payload.problems):
        try:
            prob = CodeArenaProblemSchema(**raw)
            fp = compute_problem_fingerprint(prob.title, prob.problem_statement)
            if prob.id in existing_ids:
                rejected.append({"index": idx, "id": prob.id, "reason": "Duplicate problem ID."})
                continue
            if prob.slug in existing_slugs:
                rejected.append({"index": idx, "id": prob.id, "reason": "Duplicate problem slug."})
                continue
            if fp in existing_fps:
                rejected.append({"index": idx, "id": prob.id, "reason": "Duplicate title/statement content."})
                continue
            existing_ids.add(prob.id)
            existing_slugs.add(prob.slug)
            existing_fps.add(fp)
            valid_items.append(prob.id)
        except Exception as exc:
            rejected.append({"index": idx, "id": raw.get("id", f"row-{idx}"), "reason": str(exc)[:240]})

    return {
        "dry_run": True,
        "total_submitted": len(payload.problems),
        "valid_count": len(valid_items),
        "rejected_count": len(rejected),
        "valid_ids": valid_items[:50],
        "rejected": rejected[:50],
    }
