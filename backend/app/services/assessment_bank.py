"""
Validated AptiCore, Technical Knowledge, and CodeArena catalogs for KHARIZENT AI.
All questions have verified answer keys and concise explanations.
"""

from typing import List, Literal, Optional, TypedDict

from app.services.catalog_data import SKILL_BY_ID
from app.services.codearena_data import BUILTIN_CODEARENA_PROBLEMS


class MCQQuestion(TypedDict):
    id: str
    track: Literal["apticore", "technical"]
    topic: str
    aptitude_domain: Optional[Literal["quantitative", "logical", "verbal"]]
    skill_id: Optional[str]
    difficulty: Literal["Beginner", "Intermediate", "Advanced"]
    question: str
    options: List[str]
    correct_index: int
    explanation: str


class CodingProblem(TypedDict):
    id: str
    title: str
    topic: str
    skill_id: str
    difficulty: Literal["Beginner", "Intermediate", "Advanced"]
    problem_statement: str
    examples: List[str]
    constraints: List[str]
    hints: List[str]
    solution_explanation: str
    starter_code: str


QUESTION_BANK: List[MCQQuestion] = [
    # AptiCore — Quantitative Aptitude, Logical Reasoning, Verbal Ability (not mapped to Technical Communication)
    {
        "id": "apt-1",
        "track": "apticore",
        "topic": "Percentages",
        "aptitude_domain": "quantitative",
        "skill_id": None,
        "difficulty": "Beginner",
        "question": "If a software build pipeline runtime decreases from 250 seconds to 200 seconds, what is the percentage reduction?",
        "options": ["15%", "20%", "25%", "50%"],
        "correct_index": 1,
        "explanation": "Reduction = 50s. Percentage reduction = (50 / 250) * 100 = 20%.",
    },
    {
        "id": "apt-2",
        "track": "apticore",
        "topic": "Time & Work",
        "aptitude_domain": "quantitative",
        "skill_id": None,
        "difficulty": "Intermediate",
        "question": "Developer A can complete a module in 12 hours and Developer B in 18 hours. Working together at constant rates, how many hours will they take?",
        "options": ["6.5 hours", "7.2 hours", "7.5 hours", "8.0 hours"],
        "correct_index": 1,
        "explanation": "Combined rate = 1/12 + 1/18 = 5/36 modules/hour. Time = 36/5 = 7.2 hours.",
    },
    {
        "id": "apt-3",
        "track": "apticore",
        "topic": "Probability",
        "aptitude_domain": "quantitative",
        "skill_id": None,
        "difficulty": "Intermediate",
        "question": "Two fair six-sided dice are rolled. What is the probability that the sum of the numbers is 9?",
        "options": ["1/12", "1/9", "1/6", "5/36"],
        "correct_index": 1,
        "explanation": "Favorable outcomes: (3,6), (4,5), (5,4), (6,3) -> 4 out of 36 = 1/9.",
    },
    {
        "id": "apt-4",
        "track": "apticore",
        "topic": "Ratio & Proportion",
        "aptitude_domain": "quantitative",
        "skill_id": None,
        "difficulty": "Beginner",
        "question": "If the ratio of backend engineers to QA engineers in a squad of 45 people is 7:2, how many QA engineers are in the squad?",
        "options": ["9", "10", "12", "14"],
        "correct_index": 1,
        "explanation": "Total parts = 7 + 2 = 9. Each part = 45 / 9 = 5. QA = 2 * 5 = 10.",
    },
    {
        "id": "apt-5",
        "track": "apticore",
        "topic": "Time, Speed & Distance",
        "aptitude_domain": "quantitative",
        "skill_id": None,
        "difficulty": "Intermediate",
        "question": "A train travels 180 km at 60 km/h and returns the same distance at 90 km/h. What is its average speed for the round trip?",
        "options": ["72 km/h", "75 km/h", "78 km/h", "80 km/h"],
        "correct_index": 0,
        "explanation": "Harmonic mean = 2 * 60 * 90 / (60 + 90) = 10800 / 150 = 72 km/h.",
    },
    {
        "id": "apt-6",
        "track": "apticore",
        "topic": "Logical Reasoning",
        "aptitude_domain": "logical",
        "skill_id": None,
        "difficulty": "Beginner",
        "question": "All compiled modules pass type checks. Some Python services are not compiled modules. Which conclusion strictly follows?",
        "options": [
            "No Python services pass type checks",
            "All Python services pass type checks",
            "At least one Python service is not covered by the 'compiled modules' premise",
            "Type checks fail on all Python services",
        ],
        "correct_index": 2,
        "explanation": "Only the statement that some Python services are outside the compiled modules set is guaranteed.",
    },
    {
        "id": "apt-7",
        "track": "apticore",
        "topic": "Permutations & Combinations",
        "aptitude_domain": "quantitative",
        "skill_id": None,
        "difficulty": "Intermediate",
        "question": "In how many distinct ways can 3 leads be chosen from a pool of 6 engineers?",
        "options": ["18", "20", "120", "36"],
        "correct_index": 1,
        "explanation": "C(6, 3) = (6 * 5 * 4) / (3 * 2 * 1) = 20.",
    },
    {
        "id": "apt-8",
        "track": "apticore",
        "topic": "Verbal Ability",
        "aptitude_domain": "verbal",
        "skill_id": None,
        "difficulty": "Beginner",
        "question": "Choose the clearest revision: 'The system was made faster by us doing caching on queries.'",
        "options": [
            "Query latency was made faster when caching was done by us.",
            "We reduced query latency by caching frequent read queries.",
            "Doing caching on queries made the system have speed.",
            "The system had speed improvements due to us caching.",
        ],
        "correct_index": 1,
        "explanation": "Active voice with concrete action verb ('reduced') and specific object ('query latency') is clearest.",
    },
    # Technical Knowledge Assessments
    {
        "id": "tech-1",
        "track": "technical",
        "topic": "Python",
        "aptitude_domain": None,
        "skill_id": "python",
        "difficulty": "Beginner",
        "question": "Which Python data structure guarantees O(1) average-case membership testing (`x in container`)?",
        "options": ["list", "tuple", "set", "deque"],
        "correct_index": 2,
        "explanation": "A Python `set` uses a hash table, giving O(1) average lookup time versus O(n) for lists/tuples.",
    },
    {
        "id": "tech-2",
        "track": "technical",
        "topic": "Python",
        "aptitude_domain": None,
        "skill_id": "python",
        "difficulty": "Intermediate",
        "question": "Why is using a mutable default argument like `def add_item(x, items=[]):` discouraged in Python?",
        "options": [
            "Lists cannot be passed to functions",
            "The default list is evaluated once at function definition and shared across calls",
            "It raises a SyntaxError in Python 3.12",
            "It forces deep copying on every call",
        ],
        "correct_index": 1,
        "explanation": "Default parameter values are bound once when `def` executes; use `items=None` instead.",
    },
    {
        "id": "tech-3",
        "track": "technical",
        "topic": "SQL & Relational Databases",
        "aptitude_domain": None,
        "skill_id": "sql",
        "difficulty": "Intermediate",
        "question": "What is the primary trade-off of adding multiple B-tree indexes to a high-write SQL table?",
        "options": [
            "SELECT queries become slower",
            "INSERT, UPDATE, and DELETE operations incur additional index maintenance overhead",
            "Primary keys are automatically dropped",
            "Foreign key constraints stop working",
        ],
        "correct_index": 1,
        "explanation": "Indexes accelerate read lookups but must be updated on every write, increasing write latency and storage.",
    },
    {
        "id": "tech-4",
        "track": "technical",
        "topic": "MongoDB & NoSQL",
        "aptitude_domain": None,
        "skill_id": "mongodb",
        "difficulty": "Intermediate",
        "question": "How do you implement automatic expiration of refresh session documents in MongoDB?",
        "options": [
            "Using a capped collection only",
            "Creating a TTL index on a UTC date field with expireAfterSeconds=0",
            "Running DELETE * every minute manually",
            "Storing dates as plain strings",
        ],
        "correct_index": 1,
        "explanation": "MongoDB TTL indexes automatically purge documents after the specified Date field expires.",
    },
    {
        "id": "tech-5",
        "track": "technical",
        "topic": "REST API Design",
        "aptitude_domain": None,
        "skill_id": "rest-apis",
        "difficulty": "Beginner",
        "question": "Which HTTP status code is most appropriate when a client attempts to register with an email address that already exists?",
        "options": ["200 OK", "401 Unauthorized", "409 Conflict", "500 Internal Server Error"],
        "correct_index": 2,
        "explanation": "409 Conflict indicates a request conflicts with the current state of the target resource (duplicate unique key).",
    },
    {
        "id": "tech-6",
        "track": "technical",
        "topic": "FastAPI",
        "aptitude_domain": None,
        "skill_id": "fastapi",
        "difficulty": "Intermediate",
        "question": "In FastAPI, what is the primary benefit of declaring a `response_model` on a route?",
        "options": [
            "It skips database queries",
            "It validates, serializes, and filters out unexposed fields (like password hashes) while generating OpenAPI schemas",
            "It bypasses CORS middleware",
            "It automatically compiles Python to C",
        ],
        "correct_index": 1,
        "explanation": "`response_model` enforces output schema contracts and prevents accidental leakage of internal fields.",
    },
    {
        "id": "tech-7",
        "track": "technical",
        "topic": "Data Structures & Algorithms",
        "aptitude_domain": None,
        "skill_id": "dsa",
        "difficulty": "Intermediate",
        "question": "Which traversal order of a Binary Search Tree yields keys in sorted ascending order?",
        "options": ["Pre-order", "In-order", "Post-order", "Level-order (BFS)"],
        "correct_index": 1,
        "explanation": "In-order traversal visits Left -> Root -> Right, producing ascending sorted output for a valid BST.",
    },
    {
        "id": "tech-8",
        "track": "technical",
        "topic": "Automated Software Testing",
        "aptitude_domain": None,
        "skill_id": "testing",
        "difficulty": "Intermediate",
        "question": "In FastAPI automated testing with Pytest, why use `app.dependency_overrides`?",
        "options": [
            "To skip running assertions",
            "To swap live external dependencies (e.g., database or AI provider) with deterministic test doubles",
            "To disable Pydantic validation",
            "To expose `.env` secrets to tests",
        ],
        "correct_index": 1,
        "explanation": "Dependency overrides isolate unit/API tests from external infrastructure cleanly without changing production code.",
    },
    {
        "id": "tech-9",
        "track": "technical",
        "topic": "Object-Oriented Programming",
        "aptitude_domain": None,
        "skill_id": "oop",
        "difficulty": "Intermediate",
        "question": "What does the Dependency Inversion Principle (the 'D' in SOLID) recommend?",
        "options": [
            "High-level business modules should depend directly on concrete database drivers",
            "High-level modules and low-level details should both depend on abstractions/interfaces",
            "Every class must inherit from a single base class",
            "Avoid unit testing interfaces",
        ],
        "correct_index": 1,
        "explanation": "Depending on abstractions decouples core logic (e.g., Twin scoring or AI provider interface) from concrete implementations.",
    },
    {
        "id": "tech-10",
        "track": "technical",
        "topic": "Git & Version Control",
        "aptitude_domain": None,
        "skill_id": "git",
        "difficulty": "Beginner",
        "question": "Which command verifies whether a sensitive file such as `backend/.env` is properly excluded by `.gitignore`?",
        "options": ["git add -f backend/.env", "git check-ignore -v backend/.env", "git commit --amend", "git push --force"],
        "correct_index": 1,
        "explanation": "`git check-ignore -v <path>` shows the exact `.gitignore` rule matching an ignored file.",
    },
    {
        "id": "tech-11",
        "track": "technical",
        "topic": "Computer Networks & Security",
        "aptitude_domain": None,
        "skill_id": "networks",
        "difficulty": "Intermediate",
        "question": "Why should a production FastAPI backend configure explicit CORS `allow_origins` rather than `['*']` when `allow_credentials=True`?",
        "options": [
            "Wildcard origins break JSON serialization",
            "Browsers reject credentialed wildcard CORS and explicit origins prevent unauthorized cross-origin token/cookie exposure",
            "CORS replaces JWT authentication",
            "Wildcard disables HTTPS",
        ],
        "correct_index": 1,
        "explanation": "Restricting CORS origins enforces browser origin boundaries and pairs safely with authenticated APIs.",
    },
    {
        "id": "tech-12",
        "track": "technical",
        "topic": "Docker & Containers",
        "aptitude_domain": None,
        "skill_id": "docker",
        "difficulty": "Beginner",
        "question": "What is the purpose of a multi-stage Dockerfile when packaging a React + TypeScript frontend?",
        "options": [
            "To run two databases inside one container",
            "To compile static assets in a Node builder stage and copy only the minimal output into a lightweight runtime image",
            "To commit node_modules into Git",
            "To bypass TypeScript type checking",
        ],
        "correct_index": 1,
        "explanation": "Multi-stage builds keep production images small and exclude build toolchains and dev dependencies.",
    },
    {
        "id": "tech-13",
        "track": "technical",
        "topic": "Machine Learning (Scikit-learn)",
        "aptitude_domain": None,
        "skill_id": "ml",
        "difficulty": "Intermediate",
        "question": "Why must TF-IDF vectorizers or scalers be fit ONLY on the training split and transformed on the test split?",
        "options": [
            "To make inference slower",
            "To prevent data leakage from test distributions into training feature statistics",
            "Because Scikit-learn raises an error otherwise",
            "To increase model variance",
        ],
        "correct_index": 1,
        "explanation": "Fitting on test data leaks evaluation distribution statistics and inflates offline metrics.",
    },
]


def validate_question_bank() -> None:
    """Validate that every technical question maps to a single canonical SKILL_BY_ID entry."""
    for q in QUESTION_BANK:
        if q["track"] == "technical":
            sid = q.get("skill_id")
            if not sid or sid not in SKILL_BY_ID:
                raise ValueError(f"Question {q['id']} has invalid canonical skill_id {sid!r}")
        elif q.get("skill_id") not in (None, ""):
            raise ValueError(
                f"AptiCore question {q['id']} must not map directly to technical skill {q['skill_id']!r}"
            )


validate_question_bank()


CODING_PROBLEMS = BUILTIN_CODEARENA_PROBLEMS
