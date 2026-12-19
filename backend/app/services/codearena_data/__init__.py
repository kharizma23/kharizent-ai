"""
Validated original CodeArena problem catalog for KHARIZENT AI.
102 genuinely distinct, original, test-verified problems across 17 core topics
(6 problems per topic balanced across Easy, Medium, and Hard).
Supports safe extensible JSON/JSONL bulk imports into MongoDB without filler clones.
"""

from typing import Any, Dict, List

from app.services.codearena_data.algorithms import ALGORITHM_PROBLEMS
from app.services.codearena_data.linear_foundations import LINEAR_AND_FOUNDATION_PROBLEMS
from app.services.codearena_data.math_sort_search import MATH_SORT_SEARCH_PROBLEMS
from app.services.codearena_data.schema import (
    CODEARENA_TOPICS,
    CodeArenaProblemSchema,
    compute_problem_fingerprint,
)
from app.services.codearena_data.structures import STRUCTURE_PROBLEMS

BUILTIN_CODEARENA_PROBLEMS: List[Dict[str, Any]] = [
    *LINEAR_AND_FOUNDATION_PROBLEMS,
    *MATH_SORT_SEARCH_PROBLEMS,
    *STRUCTURE_PROBLEMS,
    *ALGORITHM_PROBLEMS,
]


def validate_builtin_catalog() -> Dict[str, Any]:
    """Validate schema, AST syntax, unique IDs, slugs, and statement fingerprints."""
    seen_ids: set[str] = set()
    seen_slugs: set[str] = set()
    seen_fps: set[str] = set()
    for prob in BUILTIN_CODEARENA_PROBLEMS:
        validated = CodeArenaProblemSchema(**prob)
        fp = compute_problem_fingerprint(validated.title, validated.problem_statement)
        if validated.id in seen_ids:
            raise ValueError(f"Duplicate CodeArena problem id: {validated.id}")
        if validated.slug in seen_slugs:
            raise ValueError(f"Duplicate CodeArena problem slug: {validated.slug}")
        if fp in seen_fps:
            raise ValueError(f"Duplicate CodeArena problem content: {validated.title}")
        seen_ids.add(validated.id)
        seen_slugs.add(validated.slug)
        seen_fps.add(fp)
    return {
        "count": len(BUILTIN_CODEARENA_PROBLEMS),
        "topics": list(CODEARENA_TOPICS),
    }


__all__ = [
    "BUILTIN_CODEARENA_PROBLEMS",
    "CODEARENA_TOPICS",
    "CodeArenaProblemSchema",
    "compute_problem_fingerprint",
    "validate_builtin_catalog",
]
