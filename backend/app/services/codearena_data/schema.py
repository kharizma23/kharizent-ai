"""
Schema contracts and validation utilities for KHARIZENT AI CodeArena problems.
Supports the built-in original catalog and extensible licensed JSON/JSONL imports.
Never executes arbitrary user code; AST syntax checking is used safely for imports.
"""

import ast
import hashlib
import re
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

CODEARENA_TOPICS: List[str] = [
    "Arrays",
    "Strings",
    "Mathematics",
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
    "Python Fundamentals",
]

DifficultyLevel = Literal["Easy", "Medium", "Hard"]


class CodeArenaExample(BaseModel):
    input: str
    output: str
    explanation: Optional[str] = None


class CodeArenaTestCase(BaseModel):
    args: List[Any]
    expected: Any


class CodeArenaProblemSchema(BaseModel):
    id: str = Field(min_length=2, max_length=64)
    slug: str = Field(min_length=2, max_length=120)
    title: str = Field(min_length=3, max_length=140)
    topic: str
    skill_id: Literal["python", "dsa"] = "dsa"
    difficulty: DifficultyLevel
    tags: List[str] = Field(default_factory=list, max_length=12)
    problem_statement: str = Field(min_length=20, max_length=3000)
    constraints: List[str] = Field(min_length=1, max_length=12)
    examples: List[CodeArenaExample] = Field(min_length=1, max_length=6)
    test_cases: List[CodeArenaTestCase] = Field(default_factory=list, max_length=20)
    hints: List[str] = Field(min_length=1, max_length=6)
    starter_code: str = Field(min_length=10, max_length=4000)
    reference_solution: str = Field(min_length=10, max_length=8000)
    solution_explanation: str = Field(min_length=15, max_length=2000)
    time_complexity: str = Field(min_length=2, max_length=80)
    space_complexity: str = Field(min_length=2, max_length=80)
    entry_function: str = Field(min_length=1, max_length=80)
    source: str = Field(default="kharizent_original", min_length=2, max_length=80)
    license: str = Field(default="Original / Project MIT", min_length=2, max_length=120)

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value: str) -> str:
        if value not in CODEARENA_TOPICS:
            raise ValueError(f"Unsupported topic '{value}'. Must be one of {CODEARENA_TOPICS}.")
        return value

    @field_validator("starter_code", "reference_solution")
    @classmethod
    def validate_python_syntax(cls, value: str) -> str:
        try:
            ast.parse(value)
        except SyntaxError as exc:
            raise ValueError(f"Invalid Python syntax: {exc.msg} (line {exc.lineno})") from exc
        return value


def normalize_fingerprint_text(text: str) -> str:
    """Normalize text for duplicate problem detection."""
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def compute_problem_fingerprint(title: str, problem_statement: str) -> str:
    """Compute a stable SHA-256 fingerprint for deduplicating problem catalogs."""
    payload = f"{normalize_fingerprint_text(title)}::{normalize_fingerprint_text(problem_statement)}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:20]


def make_problem(
    *,
    pid: str,
    title: str,
    topic: str,
    difficulty: DifficultyLevel,
    tags: List[str],
    statement: str,
    constraints: List[str],
    examples: List[Dict[str, str]],
    hints: List[str],
    entry: str,
    starter_code: str,
    reference_solution: str,
    explanation: str,
    time_complexity: str,
    space_complexity: str,
    test_cases: List[Dict[str, Any]],
    skill_id: Literal["python", "dsa"] = "dsa",
) -> Dict[str, Any]:
    """Build a canonical CodeArena problem dictionary with backward-compatible fields."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    ex_objs = [
        {
            "input": ex["input"],
            "output": ex["output"],
            "explanation": ex.get("explanation"),
        }
        for ex in examples
    ]
    return {
        "id": pid,
        "slug": slug,
        "title": title,
        "topic": topic,
        "skill_id": skill_id,
        "difficulty": difficulty,
        "tags": tags,
        "problem_statement": statement,
        "constraints": constraints,
        "examples": ex_objs,
        "test_cases": test_cases,
        "hints": hints,
        "entry_function": entry,
        "starter_code": starter_code.rstrip() + "\n",
        "reference_solution": reference_solution.rstrip() + "\n",
        "solution_explanation": explanation,
        "time_complexity": time_complexity,
        "space_complexity": space_complexity,
        "source": "kharizent_original",
        "license": "Original / Project MIT",
    }
