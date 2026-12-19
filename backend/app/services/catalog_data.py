"""
Curated, documented skill taxonomy and career-role benchmark dataset for KHARIZENT AI.
Source: Curated internal engineering curriculum baseline (v0.3, updated 2026-12-15).
Does not fabricate live salary statistics or external job-market demand counts.
"""

from typing import Dict, List, TypedDict


class SkillDefinition(TypedDict):
    id: str
    name: str
    category: str
    aliases: List[str]
    prerequisites: List[str]


class RoleSkillRequirement(TypedDict):
    skill_id: str
    required_level: int
    importance: float  # 0.0 to 1.0


class CareerRoleDefinition(TypedDict):
    slug: str
    title: str
    category: str
    summary: str
    responsibilities: List[str]
    requirements: List[RoleSkillRequirement]
    suggested_projects: List[str]
    dataset_source: str


SKILL_CATALOG: List[SkillDefinition] = [
    {
        "id": "python",
        "name": "Python",
        "category": "Programming",
        "aliases": ["python", "python3", "py", "python 3"],
        "prerequisites": [],
    },
    {
        "id": "javascript",
        "name": "JavaScript",
        "category": "Programming",
        "aliases": ["javascript", "js", "es6"],
        "prerequisites": [],
    },
    {
        "id": "typescript",
        "name": "TypeScript",
        "category": "Programming",
        "aliases": ["typescript", "ts"],
        "prerequisites": ["javascript"],
    },
    {
        "id": "c-cpp",
        "name": "C / C++",
        "category": "Programming",
        "aliases": ["c", "c++", "cpp", "embedded c", "c/c++"],
        "prerequisites": [],
    },
    {
        "id": "dsa",
        "name": "Data Structures & Algorithms",
        "category": "Core CS",
        "aliases": ["dsa", "data structures", "algorithms", "data structures and algorithms"],
        "prerequisites": ["python"],
    },
    {
        "id": "oop",
        "name": "Object-Oriented Programming",
        "category": "Core CS",
        "aliases": ["oop", "object oriented programming", "solid"],
        "prerequisites": ["python"],
    },
    {
        "id": "git",
        "name": "Git & Version Control",
        "category": "Engineering Tools",
        "aliases": ["git", "version control"],
        "prerequisites": [],
    },
    {
        "id": "sql",
        "name": "SQL & Relational Databases",
        "category": "Databases",
        "aliases": [
            "sql",
            "mysql",
            "postgresql",
            "postgres",
            "sqlite",
            "rdbms",
            "dbms",
            "sql & databases",
            "sql and databases",
            "sql & relational databases",
        ],
        "prerequisites": [],
    },
    {
        "id": "mongodb",
        "name": "MongoDB & NoSQL",
        "category": "Databases",
        "aliases": ["mongodb", "nosql", "mongo"],
        "prerequisites": [],
    },
    {
        "id": "rest-apis",
        "name": "REST API Design",
        "category": "Backend",
        "aliases": ["rest api design", "rest api", "rest apis", "restful api", "api design", "http apis"],
        "prerequisites": ["python"],
    },
    {
        "id": "fastapi",
        "name": "FastAPI",
        "category": "Backend",
        "aliases": ["fastapi", "fast api"],
        "prerequisites": ["python", "rest-apis"],
    },
    {
        "id": "react",
        "name": "React.js",
        "category": "Frontend",
        "aliases": ["react", "reactjs", "react.js"],
        "prerequisites": ["javascript"],
    },
    {
        "id": "tailwind",
        "name": "Tailwind CSS & UI Systems",
        "category": "Frontend",
        "aliases": ["tailwind", "tailwindcss", "css", "html", "html/css"],
        "prerequisites": [],
    },
    {
        "id": "testing",
        "name": "Automated Software Testing",
        "category": "Quality Engineering",
        "aliases": [
            "testing",
            "pytest",
            "unit testing",
            "vitest",
            "qa",
            "selenium",
            "playwright",
            "automated testing",
            "automated software testing",
            "software testing",
        ],
        "prerequisites": ["python"],
    },
    {
        "id": "docker",
        "name": "Docker & Containers",
        "category": "Cloud & DevOps",
        "aliases": ["docker", "containers", "containerization", "kubernetes", "k8s"],
        "prerequisites": ["git"],
    },
    {
        "id": "cicd",
        "name": "CI/CD & Automation",
        "category": "Cloud & DevOps",
        "aliases": ["ci/cd", "cicd", "github actions", "jenkins", "devops"],
        "prerequisites": ["git", "docker"],
    },
    {
        "id": "cloud",
        "name": "Cloud Fundamentals",
        "category": "Cloud & DevOps",
        "aliases": ["aws", "gcp", "azure", "cloud computing", "cloud architecture"],
        "prerequisites": ["docker"],
    },
    {
        "id": "linux",
        "name": "Linux & Operating Systems",
        "category": "Core CS",
        "aliases": ["linux", "os", "operating systems", "bash", "shell scripting"],
        "prerequisites": [],
    },
    {
        "id": "networks",
        "name": "Computer Networks & Security",
        "category": "Security & Systems",
        "aliases": ["computer networks", "network security", "tcp/ip", "cybersecurity", "information security", "owasp"],
        "prerequisites": ["linux"],
    },
    {
        "id": "pandas",
        "name": "Pandas & Data Wrangling",
        "category": "Data & AI",
        "aliases": ["pandas", "numpy", "data analysis", "eda", "excel"],
        "prerequisites": ["python"],
    },
    {
        "id": "statistics",
        "name": "Statistics & Probability",
        "category": "Data & AI",
        "aliases": ["statistics", "probability", "hypothesis testing", "regression"],
        "prerequisites": ["pandas"],
    },
    {
        "id": "dataviz",
        "name": "Data Visualization & BI",
        "category": "Data & AI",
        "aliases": ["power bi", "tableau", "matplotlib", "recharts", "data visualization", "bi"],
        "prerequisites": ["pandas"],
    },
    {
        "id": "ml",
        "name": "Machine Learning (Scikit-learn)",
        "category": "Data & AI",
        "aliases": ["machine learning", "ml", "scikit-learn", "sklearn"],
        "prerequisites": ["python", "pandas"],
    },
    {
        "id": "llm-engineering",
        "name": "Applied LLM & AI Systems",
        "category": "Data & AI",
        "aliases": ["llm", "generative ai", "gemini", "rag", "prompt engineering", "ai engineering"],
        "prerequisites": ["python", "rest-apis"],
    },
    {
        "id": "system-design",
        "name": "System Architecture & Scalability",
        "category": "Architecture",
        "aliases": ["system design", "architecture", "microservices", "caching"],
        "prerequisites": ["rest-apis", "sql"],
    },
    {
        "id": "embedded-iot",
        "name": "Microcontrollers & IoT Protocols",
        "category": "Embedded & IoT",
        "aliases": ["embedded", "iot", "mqtt", "esp32", "arduino", "rtos", "spi", "i2c", "uart"],
        "prerequisites": ["c-cpp"],
    },
    {
        "id": "communication",
        "name": "Technical Communication & Analysis",
        "category": "Professional",
        "aliases": ["technical communication", "technical writing", "technical documentation", "requirements analysis"],
        "prerequisites": [],
    },
]

SKILL_BY_ID: Dict[str, SkillDefinition] = {skill["id"]: skill for skill in SKILL_CATALOG}

# Authoritative mapping for known legacy broken slugs / topics created before canonical enforcement.
LEGACY_SKILL_ID_ALIASES: Dict[str, str] = {
    "sql-&-databases": "sql",
    "sql & databases": "sql",
    "automated-testing": "testing",
    "automated testing": "testing",
    "rest-apis-&-fastapi": "rest-apis",
    "rest apis & fastapi": "rest-apis",
    "technical communication": "communication",
}

_ALIAS_MAP: Dict[str, str] = {}
for _skill in SKILL_CATALOG:
    _ALIAS_MAP[_skill["id"]] = _skill["id"]
    _ALIAS_MAP[_skill["name"].lower()] = _skill["id"]
    for _alias in _skill["aliases"]:
        _ALIAS_MAP[_alias.lower()] = _skill["id"]


def canonicalize_skill_reference(raw: str) -> tuple[str, str, bool]:
    """
    Resolve a raw skill name or legacy skill ID to `(canonical_skill_id, display_name, is_known_canonical)`.
    Never fabricates a duplicate canonical competency for unrecognized names.
    """
    cleaned = " ".join((raw or "").strip().lower().split())
    if not cleaned:
        return "", "", False
    if cleaned in SKILL_BY_ID:
        return cleaned, SKILL_BY_ID[cleaned]["name"], True
    if cleaned in LEGACY_SKILL_ID_ALIASES:
        sid = LEGACY_SKILL_ID_ALIASES[cleaned]
        return sid, SKILL_BY_ID[sid]["name"], True
    if cleaned in _ALIAS_MAP:
        sid = _ALIAS_MAP[cleaned]
        return sid, SKILL_BY_ID[sid]["name"], True
    slug = cleaned.replace(" ", "-")
    if slug in LEGACY_SKILL_ID_ALIASES:
        sid = LEGACY_SKILL_ID_ALIASES[slug]
        return sid, SKILL_BY_ID[sid]["name"], True
    return slug, raw.strip(), False


def normalize_skill_name(raw: str) -> tuple[str, str]:
    """Normalize a raw skill string to (canonical_skill_id, display_name)."""
    sid, name, _ = canonicalize_skill_reference(raw)
    return sid, name


CAREER_ROLES: List[CareerRoleDefinition] = [
    {
        "slug": "python-developer",
        "title": "Python Developer",
        "category": "Software Engineering",
        "summary": "Builds clean Python applications, automation pipelines, APIs, and tested backend modules.",
        "responsibilities": [
            "Write maintainable object-oriented Python services and scripts",
            "Integrate databases, REST APIs, and automated Pytest suites",
        ],
        "requirements": [
            {"skill_id": "python", "required_level": 85, "importance": 0.98},
            {"skill_id": "oop", "required_level": 75, "importance": 0.85},
            {"skill_id": "dsa", "required_level": 72, "importance": 0.78},
            {"skill_id": "sql", "required_level": 70, "importance": 0.75},
            {"skill_id": "rest-apis", "required_level": 72, "importance": 0.80},
            {"skill_id": "testing", "required_level": 75, "importance": 0.80},
            {"skill_id": "git", "required_level": 72, "importance": 0.70},
        ],
        "suggested_projects": [
            "CLI + FastAPI document extraction pipeline with >85% Pytest coverage",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "software-engineer",
        "title": "Software Engineer",
        "category": "Software Engineering",
        "summary": "Applies core CS, data structures, testing, and system design to build reliable software.",
        "responsibilities": [
            "Design modular software components with strong algorithmic efficiency",
            "Collaborate via Git workflows, code reviews, and automated testing",
        ],
        "requirements": [
            {"skill_id": "dsa", "required_level": 82, "importance": 0.95},
            {"skill_id": "oop", "required_level": 80, "importance": 0.90},
            {"skill_id": "python", "required_level": 78, "importance": 0.85},
            {"skill_id": "sql", "required_level": 72, "importance": 0.78},
            {"skill_id": "rest-apis", "required_level": 74, "importance": 0.78},
            {"skill_id": "system-design", "required_level": 68, "importance": 0.75},
            {"skill_id": "testing", "required_level": 72, "importance": 0.75},
            {"skill_id": "git", "required_level": 78, "importance": 0.75},
        ],
        "suggested_projects": [
            "Modular task scheduler and REST backend with automated regression tests",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "backend-engineer",
        "title": "Backend Software Engineer",
        "category": "Software Engineering",
        "summary": "Designs reliable APIs, data models, authentication flows, and scalable backend services.",
        "responsibilities": [
            "Design and maintain RESTful APIs and backend business logic",
            "Model relational and NoSQL schemas with query indexing",
            "Write automated unit/integration tests and enforce security controls",
        ],
        "requirements": [
            {"skill_id": "python", "required_level": 80, "importance": 0.95},
            {"skill_id": "fastapi", "required_level": 75, "importance": 0.85},
            {"skill_id": "rest-apis", "required_level": 80, "importance": 0.90},
            {"skill_id": "sql", "required_level": 75, "importance": 0.85},
            {"skill_id": "mongodb", "required_level": 70, "importance": 0.75},
            {"skill_id": "dsa", "required_level": 75, "importance": 0.80},
            {"skill_id": "testing", "required_level": 70, "importance": 0.75},
            {"skill_id": "git", "required_level": 75, "importance": 0.70},
        ],
        "suggested_projects": [
            "Multi-tenant FastAPI service with JWT + Argon2id auth and indexed MongoDB storage",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "full-stack-developer",
        "title": "Full Stack Developer",
        "category": "Software Engineering",
        "summary": "Delivers end-to-end web products combining TypeScript/React interfaces with API backends.",
        "responsibilities": [
            "Architect responsive TypeScript frontend modules and state flows",
            "Build and secure REST APIs backed by persistent databases",
        ],
        "requirements": [
            {"skill_id": "typescript", "required_level": 78, "importance": 0.90},
            {"skill_id": "react", "required_level": 80, "importance": 0.92},
            {"skill_id": "tailwind", "required_level": 72, "importance": 0.72},
            {"skill_id": "python", "required_level": 72, "importance": 0.80},
            {"skill_id": "rest-apis", "required_level": 78, "importance": 0.88},
            {"skill_id": "sql", "required_level": 70, "importance": 0.78},
            {"skill_id": "git", "required_level": 75, "importance": 0.75},
            {"skill_id": "testing", "required_level": 68, "importance": 0.70},
        ],
        "suggested_projects": [
            "Full-stack analytics workspace with React, TypeScript, FastAPI, and MongoDB",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "data-analyst",
        "title": "Data Analyst",
        "category": "Data & Analytics",
        "summary": "Transforms raw datasets into clear KPIs, diagnostic dashboards, and business insights.",
        "responsibilities": [
            "Query relational databases and clean tabular datasets",
            "Create interactive visual reports and communicate findings clearly",
        ],
        "requirements": [
            {"skill_id": "sql", "required_level": 82, "importance": 0.95},
            {"skill_id": "pandas", "required_level": 78, "importance": 0.90},
            {"skill_id": "statistics", "required_level": 72, "importance": 0.82},
            {"skill_id": "python", "required_level": 70, "importance": 0.80},
            {"skill_id": "dataviz", "required_level": 80, "importance": 0.90},
            {"skill_id": "communication", "required_level": 78, "importance": 0.82},
        ],
        "suggested_projects": [
            "End-to-end SQL + Pandas cohort diagnostic dashboard with documented KPIs",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "data-scientist",
        "title": "Data Scientist",
        "category": "Data & AI",
        "summary": "Applies statistical modeling, hypothesis testing, and machine learning to solve analytical problems.",
        "responsibilities": [
            "Perform exploratory analysis, feature engineering, and statistical validation",
            "Train and evaluate predictive and clustering models responsibly",
        ],
        "requirements": [
            {"skill_id": "python", "required_level": 82, "importance": 0.92},
            {"skill_id": "statistics", "required_level": 84, "importance": 0.95},
            {"skill_id": "pandas", "required_level": 82, "importance": 0.90},
            {"skill_id": "ml", "required_level": 80, "importance": 0.92},
            {"skill_id": "sql", "required_level": 75, "importance": 0.80},
            {"skill_id": "dataviz", "required_level": 75, "importance": 0.78},
            {"skill_id": "communication", "required_level": 76, "importance": 0.78},
        ],
        "suggested_projects": [
            "Interpretable churn/readiness classification study with cross-validation & error analysis",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "ai-ml-engineer",
        "title": "AI/ML Engineer",
        "category": "Data & AI",
        "summary": "Combines Scikit-learn ML pipelines and structured LLM workflows inside production APIs.",
        "responsibilities": [
            "Build reproducible ML pipelines and TF-IDF/embedding retrieval services",
            "Integrate schema-validated LLM explanations with deterministic guardrails",
        ],
        "requirements": [
            {"skill_id": "python", "required_level": 85, "importance": 0.95},
            {"skill_id": "ml", "required_level": 82, "importance": 0.94},
            {"skill_id": "llm-engineering", "required_level": 80, "importance": 0.92},
            {"skill_id": "pandas", "required_level": 78, "importance": 0.85},
            {"skill_id": "fastapi", "required_level": 75, "importance": 0.82},
            {"skill_id": "rest-apis", "required_level": 75, "importance": 0.80},
            {"skill_id": "testing", "required_level": 70, "importance": 0.74},
        ],
        "suggested_projects": [
            "Explainable hybrid ML + Gemini recommendation microservice with fallback tests",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "software-test-engineer",
        "title": "Software Test Engineer",
        "category": "Quality Engineering",
        "summary": "Designs automated API, UI, and regression test suites safeguarding software quality.",
        "responsibilities": [
            "Create automated API, integration, and end-to-end UI test suites",
            "Verify security boundaries, input validation, and edge-case behavior",
        ],
        "requirements": [
            {"skill_id": "testing", "required_level": 86, "importance": 0.96},
            {"skill_id": "python", "required_level": 76, "importance": 0.85},
            {"skill_id": "rest-apis", "required_level": 74, "importance": 0.82},
            {"skill_id": "sql", "required_level": 70, "importance": 0.74},
            {"skill_id": "cicd", "required_level": 70, "importance": 0.75},
            {"skill_id": "git", "required_level": 72, "importance": 0.75},
        ],
        "suggested_projects": [
            "Pytest + Vitest + API boundary regression harness with CI reporting",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "cybersecurity-analyst",
        "title": "Cybersecurity Analyst",
        "category": "Security & Systems",
        "summary": "Protects applications and infrastructure through threat modeling, auth hardening, and network analysis.",
        "responsibilities": [
            "Audit authentication, API input validation, and network exposure",
            "Monitor security logs, investigate vulnerabilities, and enforce least privilege",
        ],
        "requirements": [
            {"skill_id": "networks", "required_level": 84, "importance": 0.96},
            {"skill_id": "linux", "required_level": 80, "importance": 0.90},
            {"skill_id": "python", "required_level": 72, "importance": 0.80},
            {"skill_id": "rest-apis", "required_level": 72, "importance": 0.78},
            {"skill_id": "sql", "required_level": 68, "importance": 0.72},
            {"skill_id": "cloud", "required_level": 68, "importance": 0.72},
        ],
        "suggested_projects": [
            "OWASP API security audit suite testing JWT rotation, CORS, and upload magic-byte checks",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "cloud-engineer",
        "title": "Cloud Engineer",
        "category": "Cloud & Infrastructure",
        "summary": "Automates containerized deployments, networking, observability, and resilient cloud services.",
        "responsibilities": [
            "Containerize web applications and configure cloud compute/database tiers",
            "Manage Linux servers, TLS networking, and environment isolation",
        ],
        "requirements": [
            {"skill_id": "cloud", "required_level": 82, "importance": 0.94},
            {"skill_id": "linux", "required_level": 80, "importance": 0.90},
            {"skill_id": "docker", "required_level": 80, "importance": 0.90},
            {"skill_id": "networks", "required_level": 75, "importance": 0.84},
            {"skill_id": "python", "required_level": 68, "importance": 0.72},
            {"skill_id": "git", "required_level": 75, "importance": 0.75},
        ],
        "suggested_projects": [
            "Dockerized FastAPI + React multi-service deployment with health probes and TLS",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "devops-engineer",
        "title": "DevOps Engineer",
        "category": "Cloud & Infrastructure",
        "summary": "Builds automated CI/CD pipelines, containerized environments, and reliable release workflows.",
        "responsibilities": [
            "Automate build, lint, test, and container release pipelines",
            "Maintain infrastructure reliability, monitoring, and rollback readiness",
        ],
        "requirements": [
            {"skill_id": "cicd", "required_level": 84, "importance": 0.95},
            {"skill_id": "docker", "required_level": 82, "importance": 0.92},
            {"skill_id": "linux", "required_level": 80, "importance": 0.90},
            {"skill_id": "cloud", "required_level": 76, "importance": 0.85},
            {"skill_id": "git", "required_level": 80, "importance": 0.85},
            {"skill_id": "python", "required_level": 70, "importance": 0.75},
        ],
        "suggested_projects": [
            "Zero-downtime CI/CD pipeline running Pytest, Ruff, Vitest, and container builds",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "business-analyst",
        "title": "Business Analyst",
        "category": "Data & Analytics",
        "summary": "Bridges stakeholder requirements, SQL data analysis, and clear KPI reporting.",
        "responsibilities": [
            "Translate product goals into structured requirements and measurable KPIs",
            "Analyze operational SQL datasets and present executive dashboards",
        ],
        "requirements": [
            {"skill_id": "communication", "required_level": 85, "importance": 0.95},
            {"skill_id": "sql", "required_level": 78, "importance": 0.90},
            {"skill_id": "dataviz", "required_level": 80, "importance": 0.90},
            {"skill_id": "pandas", "required_level": 68, "importance": 0.75},
            {"skill_id": "statistics", "required_level": 70, "importance": 0.75},
        ],
        "suggested_projects": [
            "Requirements spec + SQL/BI cohort readiness funnel analysis",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "database-developer",
        "title": "Database Developer",
        "category": "Databases & Architecture",
        "summary": "Architects normalized SQL and indexed NoSQL data models for performance and integrity.",
        "responsibilities": [
            "Design relational schemas, MongoDB document models, and indexing strategies",
            "Optimize slow queries, enforce unique/TTL constraints, and plan migrations",
        ],
        "requirements": [
            {"skill_id": "sql", "required_level": 88, "importance": 0.98},
            {"skill_id": "mongodb", "required_level": 80, "importance": 0.88},
            {"skill_id": "system-design", "required_level": 75, "importance": 0.82},
            {"skill_id": "python", "required_level": 70, "importance": 0.75},
            {"skill_id": "testing", "required_level": 68, "importance": 0.70},
        ],
        "suggested_projects": [
            "Indexed hybrid SQL + MongoDB analytics store with query latency benchmarks",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "embedded-systems-engineer",
        "title": "Embedded Systems Engineer",
        "category": "Embedded & IoT",
        "summary": "Develops low-level C/C++ firmware, peripheral drivers, and resource-constrained device logic.",
        "responsibilities": [
            "Write deterministic C/C++ firmware for microcontrollers and RTOS targets",
            "Debug hardware interfaces (UART, SPI, I2C) and memory constraints",
        ],
        "requirements": [
            {"skill_id": "c-cpp", "required_level": 86, "importance": 0.96},
            {"skill_id": "embedded-iot", "required_level": 84, "importance": 0.94},
            {"skill_id": "linux", "required_level": 75, "importance": 0.82},
            {"skill_id": "dsa", "required_level": 72, "importance": 0.75},
            {"skill_id": "git", "required_level": 70, "importance": 0.70},
        ],
        "suggested_projects": [
            "Interrupt-driven sensor telemetry firmware in C with ring-buffer diagnostics",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
    {
        "slug": "iot-engineer",
        "title": "IoT Engineer",
        "category": "Embedded & IoT",
        "summary": "Connects embedded edge devices via MQTT/HTTP telemetry to cloud APIs and dashboards.",
        "responsibilities": [
            "Integrate microcontroller sensor nodes with secure MQTT/REST telemetry",
            "Persist time-series edge events and surface real-time device health",
        ],
        "requirements": [
            {"skill_id": "embedded-iot", "required_level": 82, "importance": 0.94},
            {"skill_id": "c-cpp", "required_level": 76, "importance": 0.84},
            {"skill_id": "python", "required_level": 74, "importance": 0.82},
            {"skill_id": "networks", "required_level": 76, "importance": 0.85},
            {"skill_id": "rest-apis", "required_level": 72, "importance": 0.78},
            {"skill_id": "cloud", "required_level": 68, "importance": 0.72},
        ],
        "suggested_projects": [
            "ESP32 MQTT telemetry node streaming into FastAPI + MongoDB health dashboard",
        ],
        "dataset_source": "KHARIZENT AI Curated Engineering Dataset v0.3 (2026-12-15)",
    },
]

CAREER_ROLE_BY_SLUG: Dict[str, CareerRoleDefinition] = {
    role["slug"]: role for role in CAREER_ROLES
}
