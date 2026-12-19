"""
PathForge Adaptive Learning Roadmap Engine.
Orders learning milestones by prerequisite dependencies (topological ordering),
NextMove priority, and weekly learning availability.
Includes linked CodeArena practice problems and curated learning resources.
Mastery is strictly gated by system-evaluated verification evidence — never manual checkboxes
or unverified project attachments.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List

from app.algorithms.twin_engine import compute_live_twin
from app.services.catalog_data import CAREER_ROLE_BY_SLUG, CAREER_ROLES, SKILL_BY_ID
from app.services.codearena_data import BUILTIN_CODEARENA_PROBLEMS

CURATED_RESOURCES: Dict[str, Dict[str, str]] = {
    "python": {
        "resource_title": "Python Official Docs — Data Structures & Standard Library",
        "resource_url": "https://docs.python.org/3/tutorial/",
        "practice_task": "Complete Python Fundamentals & Strings problems in CodeArena and Python MCQs in Technical Assessments.",
    },
    "fastapi": {
        "resource_title": "FastAPI Official Tutorial — Path Params, Pydantic & Dependencies",
        "resource_url": "https://fastapi.tiangolo.com/tutorial/",
        "practice_task": "Design a 3-endpoint validated REST service with dependency injection and Pytest mocks.",
    },
    "rest-apis": {
        "resource_title": "HTTP Semantics & RESTful API Design Guide",
        "resource_url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview",
        "practice_task": "Design status-code-accurate CRUD routes with pagination, filtering, and error contracts.",
    },
    "sql": {
        "resource_title": "PostgreSQL / SQL Indexing & Query Fundamentals",
        "resource_url": "https://www.postgresql.org/docs/current/tutorial.html",
        "practice_task": "Write normalized schemas, JOIN queries, and composite B-tree index explanations.",
    },
    "mongodb": {
        "resource_title": "MongoDB University — Data Modeling & Indexing Basics",
        "resource_url": "https://www.mongodb.com/docs/manual/core/data-modeling-introduction/",
        "practice_task": "Model user-isolated collections with unique compound indexes and TTL expiration.",
    },
    "dsa": {
        "resource_title": "Problem Solving with Algorithms & Data Structures",
        "resource_url": "https://runestone.academy/ns/books/published/pythonds3/index.html",
        "practice_task": "Practice Arrays, Hashing, Trees, Graphs, and Dynamic Programming problems in CodeArena.",
    },
    "oop": {
        "resource_title": "Real Python — Object-Oriented Programming & SOLID Principles",
        "resource_url": "https://realpython.com/python3-object-oriented-programming/",
        "practice_task": "Refactor procedural helper scripts into testable class abstractions with clear interfaces.",
    },
    "git": {
        "resource_title": "Pro Git Book — Branching, Rebasing & Workflow Hygiene",
        "resource_url": "https://git-scm.com/book/en/v2",
        "practice_task": "Practice clean feature branches, .gitignore verification, and conflict resolution.",
    },
    "testing": {
        "resource_title": "Pytest Official Documentation — Fixtures & Dependency Overrides",
        "resource_url": "https://docs.pytest.org/en/stable/",
        "practice_task": "Write unit and FastAPI integration tests using fixtures and mocked external providers.",
    },
    "docker": {
        "resource_title": "Docker Official Docs — Multi-Stage Builds & Best Practices",
        "resource_url": "https://docs.docker.com/get-started/",
        "practice_task": "Containerize a backend/frontend stack cleanly with non-root runtime stages.",
    },
    "react": {
        "resource_title": "React Official Docs — Thinking in React & Hooks",
        "resource_url": "https://react.dev/learn",
        "practice_task": "Build an accessible data-driven component with loading, empty, and retry states.",
    },
    "typescript": {
        "resource_title": "TypeScript Handbook — Narrowing & Generics",
        "resource_url": "https://www.typescriptlang.org/docs/handbook/intro.html",
        "practice_task": "Eliminate `any` types across API clients and component props.",
    },
    "ml": {
        "resource_title": "Scikit-learn User Guide — Pipelines & Model Evaluation",
        "resource_url": "https://scikit-learn.org/stable/user_guide.html",
        "practice_task": "Build a leakage-free TF-IDF + cosine similarity ranking pipeline with train/test split.",
    },
    "llm-engineering": {
        "resource_title": "Google Gemini API Structured Outputs Guide",
        "resource_url": "https://ai.google.dev/gemini-api/docs",
        "practice_task": "Implement Pydantic-validated JSON extraction with bounded timeout and deterministic fallback.",
    },
}

_SKILL_CODEARENA_TOPICS: Dict[str, List[str]] = {
    "python": ["Python Fundamentals", "Strings", "Hashing"],
    "dsa": ["Arrays", "Searching", "Sorting", "Trees", "Graphs", "Dynamic Programming"],
    "oop": ["Python Fundamentals", "Linked Lists", "Stacks"],
    "ml": ["Mathematics", "Arrays", "Sorting"],
}


def _select_practice_problems(skill_id: str, limit: int = 2) -> List[Dict[str, str]]:
    """Attach genuine CodeArena practice problems linked ONLY to matching coding competencies."""
    if skill_id not in _SKILL_CODEARENA_TOPICS:
        return []
    topics = _SKILL_CODEARENA_TOPICS[skill_id]
    picked: List[Dict[str, str]] = []
    for diff in ("Easy", "Medium", "Hard"):
        for prob in BUILTIN_CODEARENA_PROBLEMS:
            if prob["difficulty"] == diff and prob["topic"] in topics:
                if all(p["id"] != prob["id"] for p in picked):
                    picked.append(
                        {
                            "id": prob["id"],
                            "title": prob["title"],
                            "topic": prob["topic"],
                            "difficulty": prob["difficulty"],
                        }
                    )
                    if len(picked) >= limit:
                        return picked
    return picked


def _order_moves_respecting_prerequisites(moves: List[Any]) -> List[Any]:
    """
    Topologically order roadmap moves so any prerequisite milestone inside the roadmap
    is scheduled strictly before its dependent milestone, breaking ties by priority_score.
    """
    move_by_id = {m.skill_id: m for m in moves}
    indegree: Dict[str, int] = {m.skill_id: 0 for m in moves}
    dependents: Dict[str, List[str]] = {m.skill_id: [] for m in moves}

    for m in moves:
        meta = SKILL_BY_ID.get(m.skill_id)
        if not meta:
            continue
        for prereq in meta.get("prerequisites") or []:
            if prereq in move_by_id:
                indegree[m.skill_id] += 1
                dependents[prereq].append(m.skill_id)

    ready = [m.skill_id for m in moves if indegree[m.skill_id] == 0]
    ordered: List[Any] = []
    visited = set()

    while ready:
        ready.sort(
            key=lambda sid: (
                not move_by_id[sid].prerequisites_met,
                -move_by_id[sid].priority_score,
                sid,
            )
        )
        curr_id = ready.pop(0)
        if curr_id in visited:
            continue
        visited.add(curr_id)
        ordered.append(move_by_id[curr_id])
        for dep_id in dependents[curr_id]:
            indegree[dep_id] -= 1
            if indegree[dep_id] == 0:
                ready.append(dep_id)

    # Append any remaining cycle edge nodes deterministically (defensive safeguard)
    for m in sorted(moves, key=lambda item: (not item.prerequisites_met, -item.priority_score)):
        if m.skill_id not in visited:
            ordered.append(m)
    return ordered


def generate_adaptive_roadmap(
    user_id: str,
    target_role_slug: str,
    career_interests: List[str],
    self_reported_skills: List[str],
    evidence_docs: List[Dict[str, Any]],
    weekly_learning_hours: int,
    learning_preference: str,
) -> Dict[str, Any]:
    """Generate a prerequisite-ordered, week-paced adaptive learning roadmap."""
    twin = compute_live_twin(
        user_id=user_id,
        target_role_slug=target_role_slug,
        career_interests=career_interests,
        self_reported_skills=self_reported_skills,
        evidence_docs=evidence_docs,
    )
    role = CAREER_ROLE_BY_SLUG.get(twin.target_role_slug) or CAREER_ROLES[0]
    comp_map = {c.skill_id: c for c in twin.competencies}

    milestones: List[Dict[str, Any]] = []
    cumulative_hours = 0.0
    hours_per_week = max(1, int(weekly_learning_hours))

    ordered_moves = _order_moves_respecting_prerequisites(twin.next_moves)

    for idx, move in enumerate(ordered_moves, start=1):
        res = CURATED_RESOURCES.get(
            move.skill_id,
            {
                "resource_title": f"Curated Practice Module: {move.skill_name}",
                "resource_url": "https://roadmap.sh",
                "practice_task": f"Study core concepts and complete targeted exercises for {move.skill_name}.",
            },
        )
        start_week = int(cumulative_hours // hours_per_week) + 1
        cumulative_hours += move.estimated_effort_hours
        end_week = int((cumulative_hours - 0.01) // hours_per_week) + 1

        comp = comp_map.get(move.skill_id)
        verified_lvl = comp.verified_level if comp else 0
        milestone_status = (
            "Mastered (Evidence Verified)"
            if verified_lvl >= 75
            else "In Progress (Partial Proof)"
            if verified_lvl > 0
            else "Blocked by Prerequisites"
            if not move.prerequisites_met
            else "Ready to Start"
        )

        milestones.append(
            {
                "order": idx,
                "skill_id": move.skill_id,
                "skill_name": move.skill_name,
                "priority_score": move.priority_score,
                "prerequisites_met": move.prerequisites_met,
                "missing_prerequisites": move.missing_prerequisites,
                "estimated_effort_hours": move.estimated_effort_hours,
                "target_weeks": f"Week {start_week}" if start_week == end_week else f"Weeks {start_week}-{end_week}",
                "status": milestone_status,
                "verified_level": verified_lvl,
                "resource_title": res["resource_title"],
                "resource_url": res["resource_url"],
                "practice_task": res["practice_task"],
                "practice_problems": _select_practice_problems(move.skill_id, limit=2),
                "verification_checkpoint": (
                    f"Pass verified {move.skill_name} questions in Technical Assessments "
                    "or complete a substantive InterviewLab rubric evaluation."
                ),
            }
        )

    total_weeks = round(cumulative_hours / hours_per_week, 1) if cumulative_hours else 0.0
    return {
        "user_id": user_id,
        "target_role_slug": role["slug"],
        "target_role_title": role["title"],
        "learning_preference": learning_preference,
        "weekly_learning_hours": hours_per_week,
        "total_estimated_hours": round(cumulative_hours, 1),
        "estimated_weeks_to_target": total_weeks,
        "milestones": milestones,
        "suggested_projects": role["suggested_projects"],
        "mastery_rule_note": (
            "Milestones are marked mastered strictly from system-verified Technical Assessment or "
            "substantive InterviewLab evidence — never manual checkbox clicks or unverified project attachments."
        ),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
