"""
Deterministic, punctuation-aware, traceable ResumeLens & RoleSync skill extractor.

Design goals:
- Exclude URLs/emails before keyword matching so profile links never fabricate claims.
- Distinguish punctuation-sensitive tokens (C vs C++ vs C# vs .NET, Node.js, Next.js).
- Separate explicitly mentioned skills (including skills outside the 27-skill Twin catalog)
  from curated Career Twin competency mappings.
- Attach genuine source traceability (matched_text, source_section, page_number, source_snippet).
- Never convert inferred associations into Resume-mentioned evidence.
"""

from dataclasses import dataclass
import io
import re
from typing import Any, Dict, List, Optional, Pattern

import docx
import fitz  # PyMuPDF

from app.services.catalog_data import SKILL_BY_ID

URL_OR_EMAIL_RE = re.compile(
    r"(?:https?://\S+|www\.\S+|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})",
    re.IGNORECASE,
)

SECTION_HEADING_PATTERNS: List[tuple[str, Pattern[str]]] = [
    ("Skills", re.compile(r"^\s*(?:technical\s+skills|core\s+skills|skills|tech\s+stack|technologies|tools\s*&\s*technologies|competencies|programming\s+languages)(?:\s*[:|\-—]|\s*$)", re.IGNORECASE)),
    ("Projects", re.compile(r"^\s*(?:key\s+projects|academic\s+projects|projects|personal\s+projects|portfolio)(?:\s*[:|\-—]|\s*$)", re.IGNORECASE)),
    ("Experience", re.compile(r"^\s*(?:work\s+experience|professional\s+experience|experience|internships?|employment)(?:\s*[:|\-—]|\s*$)", re.IGNORECASE)),
    ("Education", re.compile(r"^\s*(?:education|academic\s+background|qualifications)(?:\s*[:|\-—]|\s*$)", re.IGNORECASE)),
    ("Certifications", re.compile(r"^\s*(?:certifications?|certificates?|licenses?|awards)(?:\s*[:|\-—]|\s*$)", re.IGNORECASE)),
    ("Summary", re.compile(r"^\s*(?:summary|objective|profile|about\s+me)(?:\s*[:|\-—]|\s*$)", re.IGNORECASE)),
]


@dataclass(frozen=True)
class ExplicitSkillRule:
    """Deterministic pattern rule for an explicit skill or tool."""

    skill_name: str
    category: str
    pattern: Pattern[str]
    normalized_skill_id: Optional[str] = None
    match_type: str = "unmapped_explicit"  # exact | alias | unmapped_explicit
    skills_section_only: bool = False


_RIGHT_BOUNDARY = r"(?![A-Za-z0-9_+#-]|\.(?=[A-Za-z0-9_+#-]))"


def _token_boundary_re(*phrases: str) -> Pattern[str]:
    """
    Build a case-insensitive regex requiring non-alphanumeric boundaries on both sides,
    allowing trailing sentence punctuation '.' when not followed by identifier chars (e.g., Next.js).
    """
    escaped = [re.escape(p).replace(r"\ ", r"\s+") for p in phrases]
    joined = "|".join(escaped)
    return re.compile(
        rf"(?<![A-Za-z0-9_.+#-])(?:{joined}){_RIGHT_BOUNDARY}",
        re.IGNORECASE,
    )


# Ordered carefully so multi-word or punctuation-specific skills stay unambiguous.
EXPLICIT_SKILL_RULES: List[ExplicitSkillRule] = [
    # Programming languages (punctuation-sensitive separation: C vs C++ vs C#, Java vs JS)
    ExplicitSkillRule(
        skill_name="C#",
        category="Programming",
        pattern=re.compile(rf"(?<![A-Za-z0-9_.+#-])C#{_RIGHT_BOUNDARY}", re.IGNORECASE),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="C++",
        category="Programming",
        pattern=re.compile(
            rf"(?<![A-Za-z0-9_.+#-])(?:C\+\+|CPP){_RIGHT_BOUNDARY}",
            re.IGNORECASE,
        ),
        normalized_skill_id="c-cpp",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="C",
        category="Programming",
        # Matches standalone C only when not preceded by Grade/Section/Part/Option/etc.
        # and not touching C++, C#, C., Objective-C, USB-C.
        pattern=re.compile(
            r"(?<!Grade\s)(?<!Section\s)(?<!Part\s)(?<!Option\s)(?<!Track\s)(?<!Appendix\s)"
            rf"(?<![A-Za-z0-9_.+#-])C{_RIGHT_BOUNDARY}",
        ),
        normalized_skill_id="c-cpp",
        match_type="alias",
        skills_section_only=True,
    ),
    ExplicitSkillRule(
        skill_name=".NET",
        category="Backend",
        pattern=re.compile(rf"(?<![A-Za-z0-9_.+#-])(?:\.NET|ASP\.NET){_RIGHT_BOUNDARY}", re.IGNORECASE),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="Java",
        category="Programming",
        pattern=_token_boundary_re("Java"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="JavaScript",
        category="Programming",
        pattern=_token_boundary_re("JavaScript", "ES6"),
        normalized_skill_id="javascript",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="TypeScript",
        category="Programming",
        pattern=_token_boundary_re("TypeScript"),
        normalized_skill_id="typescript",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="Python",
        category="Programming",
        pattern=_token_boundary_re("Python", "Python 3", "Python3"),
        normalized_skill_id="python",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="MATLAB",
        category="Programming",
        pattern=_token_boundary_re("MATLAB"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    # Core CS
    ExplicitSkillRule(
        skill_name="Object-Oriented Programming",
        category="Core CS",
        pattern=_token_boundary_re(
            "Object-Oriented Programming",
            "Object Oriented Programming",
            "OOP",
            "OOPs",
        ),
        normalized_skill_id="oop",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="Data Structures & Algorithms",
        category="Core CS",
        pattern=_token_boundary_re(
            "Data Structures & Algorithms",
            "Data Structures and Algorithms",
            "Data Structures",
            "DSA",
        ),
        normalized_skill_id="dsa",
        match_type="exact",
    ),
    # Frontend & Design (React vs React Native; HTML/CSS kept separate from Tailwind CSS)
    ExplicitSkillRule(
        skill_name="React Native",
        category="Frontend",
        pattern=_token_boundary_re("React Native"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="React",
        category="Frontend",
        pattern=re.compile(
            rf"(?<![A-Za-z0-9_.+#-])(?:React\.js|ReactJS|React)(?!\s+Native\b){_RIGHT_BOUNDARY}",
            re.IGNORECASE,
        ),
        normalized_skill_id="react",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="Next.js",
        category="Frontend",
        pattern=_token_boundary_re("Next.js", "NextJS"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="Tailwind CSS",
        category="Frontend",
        pattern=_token_boundary_re("Tailwind CSS", "TailwindCSS", "Tailwind"),
        normalized_skill_id="tailwind",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="HTML",
        category="Frontend",
        pattern=_token_boundary_re("HTML", "HTML5"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="CSS",
        category="Frontend",
        pattern=_token_boundary_re("CSS", "CSS3"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="Figma",
        category="Design & Creative",
        pattern=_token_boundary_re("Figma"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="Canva",
        category="Design & Creative",
        pattern=_token_boundary_re("Canva"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    # Backend (FastAPI / Fast API never auto-claims REST API Design)
    ExplicitSkillRule(
        skill_name="FastAPI",
        category="Backend",
        pattern=_token_boundary_re("FastAPI", "Fast API"),
        normalized_skill_id="fastapi",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="Flask",
        category="Backend",
        pattern=_token_boundary_re("Flask"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="Node.js",
        category="Backend",
        pattern=_token_boundary_re("Node.js", "NodeJS"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="REST API",
        category="Backend",
        # Never matches bare English word 'rest'
        pattern=_token_boundary_re("REST API", "REST APIs", "RESTful API", "RESTful APIs", "API Design", "HTTP APIs"),
        normalized_skill_id="rest-apis",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="System Architecture & Scalability",
        category="Architecture",
        pattern=_token_boundary_re("System Design", "Microservices", "System Architecture"),
        normalized_skill_id="system-design",
        match_type="exact",
    ),
    # Databases (SQL vs SQLite vs NoSQL vs MongoDB)
    ExplicitSkillRule(
        skill_name="SQLite",
        category="Databases",
        pattern=_token_boundary_re("SQLite"),
        normalized_skill_id="sql",
        match_type="alias",
    ),
    ExplicitSkillRule(
        skill_name="PostgreSQL",
        category="Databases",
        pattern=_token_boundary_re("PostgreSQL", "Postgres"),
        normalized_skill_id="sql",
        match_type="alias",
    ),
    ExplicitSkillRule(
        skill_name="MySQL",
        category="Databases",
        pattern=_token_boundary_re("MySQL"),
        normalized_skill_id="sql",
        match_type="alias",
    ),
    ExplicitSkillRule(
        skill_name="SQL",
        category="Databases",
        pattern=_token_boundary_re("SQL", "RDBMS", "DBMS"),
        normalized_skill_id="sql",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="MongoDB",
        category="Databases",
        pattern=_token_boundary_re("MongoDB", "MongoDB Atlas"),
        normalized_skill_id="mongodb",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="NoSQL",
        category="Databases",
        pattern=_token_boundary_re("NoSQL"),
        normalized_skill_id="mongodb",
        match_type="alias",
    ),
    # Developer Tools (Git vs GitHub kept distinct!)
    ExplicitSkillRule(
        skill_name="Git",
        category="Engineering Tools",
        pattern=_token_boundary_re("Git", "Version Control"),
        normalized_skill_id="git",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="GitHub",
        category="Developer Tools",
        pattern=_token_boundary_re("GitHub"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="VS Code",
        category="Developer Tools",
        pattern=_token_boundary_re("VS Code", "VSCode", "Visual Studio Code"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    # Testing
    ExplicitSkillRule(
        skill_name="Automated Software Testing",
        category="Quality Engineering",
        pattern=_token_boundary_re(
            "Pytest",
            "Playwright",
            "Vitest",
            "Selenium",
            "Automated Software Testing",
            "Unit Testing",
            "Unit Tests",
            "Automated Testing",
            "Software Testing",
        ),
        normalized_skill_id="testing",
        match_type="exact",
    ),
    # Cloud & DevOps (Strict: never bare 'cloud' or 'MongoDB Atlas')
    ExplicitSkillRule(
        skill_name="Docker & Containers",
        category="Cloud & DevOps",
        pattern=_token_boundary_re("Docker", "Kubernetes", "Containerization"),
        normalized_skill_id="docker",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="CI/CD & Automation",
        category="Cloud & DevOps",
        pattern=_token_boundary_re("CI/CD", "CICD", "GitHub Actions", "Jenkins"),
        normalized_skill_id="cicd",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="Cloud Computing Platforms",
        category="Cloud & DevOps",
        pattern=_token_boundary_re(
            "Amazon Web Services",
            "AWS",
            "Google Cloud Platform",
            "GCP",
            "Microsoft Azure",
            "Azure",
            "Cloud Computing",
            "Cloud Architecture",
        ),
        normalized_skill_id="cloud",
        match_type="alias",
    ),
    ExplicitSkillRule(
        skill_name="Linux & Operating Systems",
        category="Core CS",
        pattern=_token_boundary_re("Linux", "Operating Systems", "Bash", "Shell Scripting"),
        normalized_skill_id="linux",
        match_type="exact",
    ),
    # Security & Systems (Strict: never generic 'network', 'security', or URLs)
    ExplicitSkillRule(
        skill_name="Computer Networks & Security",
        category="Security & Systems",
        pattern=_token_boundary_re(
            "Computer Networks",
            "Computer Networking",
            "Network Security",
            "Cybersecurity",
            "Information Security",
            "TCP/IP",
            "OWASP",
        ),
        normalized_skill_id="networks",
        match_type="exact",
    ),
    # Data & AI
    ExplicitSkillRule(
        skill_name="Pandas & Data Wrangling",
        category="Data & AI",
        pattern=_token_boundary_re("Pandas", "NumPy", "Data Analysis", "Excel"),
        normalized_skill_id="pandas",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="Statistics & Probability",
        category="Data & AI",
        pattern=_token_boundary_re("Statistics", "Probability", "Hypothesis Testing"),
        normalized_skill_id="statistics",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="Data Visualization & BI",
        category="Data & AI",
        pattern=_token_boundary_re("Power BI", "Tableau", "Matplotlib", "Recharts", "Data Visualization"),
        normalized_skill_id="dataviz",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="Machine Learning",
        category="Data & AI",
        pattern=_token_boundary_re("Machine Learning", "Scikit-learn", "Scikit Learn", "sklearn"),
        normalized_skill_id="ml",
        match_type="exact",
    ),
    ExplicitSkillRule(
        skill_name="OpenAI GPT",
        category="AI & LLM",
        pattern=_token_boundary_re("OpenAI GPT", "OpenAI API", "ChatGPT API", "GPT-4", "GPT-3.5"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="Prompt Engineering",
        category="AI & LLM",
        pattern=_token_boundary_re("Prompt Engineering", "Generative AI", "RAG", "Gemini API", "LangChain"),
        normalized_skill_id="llm-engineering",
        match_type="alias",
    ),
    # Embedded & IoT
    ExplicitSkillRule(
        skill_name="Microcontrollers & IoT",
        category="Embedded & IoT",
        pattern=_token_boundary_re("Embedded Systems", "Embedded C", "ESP32", "Arduino", "MQTT", "RTOS"),
        normalized_skill_id="embedded-iot",
        match_type="exact",
    ),
    # Technical Communication (Strict: never matches 'Electronics and Communication' or bare 'communication')
    ExplicitSkillRule(
        skill_name="Technical Communication & Analysis",
        category="Professional",
        pattern=_token_boundary_re(
            "Technical Communication",
            "Technical Writing",
            "Technical Documentation",
            "Requirements Analysis",
        ),
        normalized_skill_id="communication",
        match_type="exact",
    ),
]


def _mask_non_evidence_spans(line: str) -> str:
    """Replace URLs, email addresses, and degree-branch phrases with spaces to prevent false matches."""
    masked = URL_OR_EMAIL_RE.sub(lambda m: " " * len(m.group(0)), line)
    masked = re.sub(
        r"(?:Electronics\s+(?:&|and)\s+Communication(?:\s+Engineering)?|Communication\s+Engineering)",
        lambda m: " " * len(m.group(0)),
        masked,
        flags=re.IGNORECASE,
    )
    return masked


def _detect_section(line: str, current: str) -> str:
    stripped = line.strip()
    has_inline_colon = ":" in stripped[:40] or "—" in stripped[:40]
    if len(stripped) > 55 and not has_inline_colon:
        return current
    for label, pat in SECTION_HEADING_PATTERNS:
        if pat.match(stripped):
            return label
    return current


def extract_resume_pages(filename: str, content: bytes) -> List[Dict[str, Any]]:
    """Extract readable text page-by-page from a validated PDF or DOCX resume."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        if not content.startswith(b"%PDF"):
            raise ValueError("Uploaded file does not have a valid PDF signature.")
        doc = fitz.open(stream=content, filetype="pdf")
        try:
            pages = [
                {"page": idx + 1, "text": page.get_text("text")}
                for idx, page in enumerate(doc)
            ]
        finally:
            doc.close()
        total_text = "\n".join(p["text"] for p in pages).strip()
        if len(total_text) < 30:
            raise ValueError("Could not extract sufficient readable text from the uploaded document.")
        return pages

    if lower.endswith(".docx"):
        if not content.startswith(b"PK"):
            raise ValueError("Uploaded file does not have a valid DOCX archive signature.")
        document = docx.Document(io.BytesIO(content))
        parts = [p.text for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        text = "\n".join(parts).strip()
        if len(text) < 30:
            raise ValueError("Could not extract sufficient readable text from the uploaded document.")
        return [{"page": 1, "text": text}]

    raise ValueError("Only PDF and DOCX files are supported.")


def extract_skills_with_traceability(
    text: str,
    pages: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Deterministically extract explicit resume skills and map validated ones to Twin competencies
    with exact matched_text, source_section, page_number, and source_snippet traceability.
    """
    page_items = pages if pages else [{"page": 1, "text": text}]
    explicit_by_key: Dict[str, Dict[str, Any]] = {}
    section = "Header / General"

    for page_obj in page_items:
        page_num = int(page_obj.get("page", 1))
        page_text = str(page_obj.get("text") or "")
        for raw_line in page_text.splitlines():
            trimmed = " ".join(raw_line.split())
            if not trimmed:
                continue
            section = _detect_section(trimmed, section)
            clean_line = _mask_non_evidence_spans(trimmed)

            for rule in EXPLICIT_SKILL_RULES:
                if rule.skills_section_only and section not in {"Skills", "Projects"}:
                    continue
                match = rule.pattern.search(clean_line)
                if not match:
                    continue

                matched_text = match.group(0).strip()
                meta = SKILL_BY_ID.get(rule.normalized_skill_id) if rule.normalized_skill_id else None
                is_mapped = meta is not None
                actual_match_type = rule.match_type
                if is_mapped and meta:
                    exact_forms = {meta["name"].lower(), rule.skill_name.lower()}
                    actual_match_type = "exact" if (rule.match_type == "exact" and matched_text.lower() in exact_forms) else "alias"

                key = rule.skill_name.lower()
                if key not in explicit_by_key:
                    explicit_by_key[key] = {
                        "skill_id": meta["id"] if meta else rule.skill_name.lower().replace(" ", "-"),
                        "skill_name": rule.skill_name,
                        "matched_text": matched_text,
                        "normalized_skill_id": meta["id"] if meta else None,
                        "normalized_skill_name": meta["name"] if meta else None,
                        "is_mapped_to_twin": is_mapped,
                        "category": rule.category,
                        "match_type": actual_match_type,
                        "evidence_status": (
                            "Resume-mentioned (Unverified)"
                            if is_mapped
                            else "Extracted Skill (Outside Twin Catalog)"
                        ),
                        "source_section": section,
                        "page_number": page_num,
                        "source_snippet": trimmed[:120],
                    }

    extracted_skills = sorted(explicit_by_key.values(), key=lambda s: s["skill_name"].lower())

    # Aggregate Section B: Mapped Career Twin Competencies (strictly exact/curated alias only)
    comp_grouped: Dict[str, Dict[str, Any]] = {}
    for item in extracted_skills:
        nid = item["normalized_skill_id"]
        if not nid or nid not in SKILL_BY_ID:
            continue
        meta = SKILL_BY_ID[nid]
        if nid not in comp_grouped:
            comp_grouped[nid] = {
                "skill_id": nid,
                "skill_name": meta["name"],
                "category": meta["category"],
                "match_type": item["match_type"],
                "evidence_status": "Resume-mentioned (Unverified)",
                "matched_terms": [],
                "source_sections": [],
                "page_numbers": [],
                "sources": [],
            }
        grp = comp_grouped[nid]
        if item["match_type"] == "exact":
            grp["match_type"] = "exact"
        if item["matched_text"] not in grp["matched_terms"]:
            grp["matched_terms"].append(item["matched_text"])
        if item["source_section"] not in grp["source_sections"]:
            grp["source_sections"].append(item["source_section"])
        if item["page_number"] not in grp["page_numbers"]:
            grp["page_numbers"].append(item["page_number"])
        grp["sources"].append(
            {
                "explicit_skill": item["skill_name"],
                "matched_text": item["matched_text"],
                "match_type": item["match_type"],
                "source_section": item["source_section"],
                "page_number": item["page_number"],
                "source_snippet": item["source_snippet"],
            }
        )

    mapped_competencies = sorted(comp_grouped.values(), key=lambda c: c["skill_name"])
    unmapped_skills = [s for s in extracted_skills if not s["is_mapped_to_twin"]]

    # Non-binding advisory notes on associations that were deliberately NOT auto-claimed
    mapped_ids = {c["skill_id"] for c in mapped_competencies}
    explicit_names = {s["skill_name"] for s in extracted_skills}
    inferred_associations: List[str] = []
    if "GitHub" in explicit_names and "git" not in mapped_ids:
        inferred_associations.append(
            "GitHub was extracted as an explicit tool; 'Git & Version Control' was NOT auto-claimed unless Git is explicitly mentioned or verified."
        )
    if "FastAPI" in explicit_names and "rest-apis" not in mapped_ids:
        inferred_associations.append(
            "FastAPI is recorded directly; 'REST API Design' was NOT inferred automatically."
        )
    if ("HTML" in explicit_names or "CSS" in explicit_names) and "tailwind" not in mapped_ids:
        inferred_associations.append(
            "HTML/CSS were extracted explicitly without inferring 'Tailwind CSS & UI Systems'."
        )
    if "MongoDB" in explicit_names and "cloud" not in mapped_ids:
        inferred_associations.append(
            "MongoDB is categorized under Databases without inferring 'Cloud Fundamentals'."
        )

    return {
        "extracted_skills": extracted_skills,
        "mapped_competencies": mapped_competencies,
        "unmapped_skills": unmapped_skills,
        "inferred_associations": inferred_associations,
    }


JD_SECTION_PATTERNS: List[tuple[str, str, Pattern[str]]] = [
    (
        "Preferred Qualifications",
        "preferred",
        re.compile(
            r"^\s*(?:preferred\s+qualifications|preferred\s+skills|preferred|nice\s+to\s+have|good\s+to\s+have|bonus\s+skills|desirable|plus)(?:\s*[:|\-—]|\s*$)",
            re.IGNORECASE,
        ),
    ),
    (
        "Required Qualifications",
        "required",
        re.compile(
            r"^\s*(?:required\s+qualifications|required\s+skills|requirements|mandatory\s+skills|mandatory|must\s+have|must-have|essential\s+skills|minimum\s+qualifications|basic\s+qualifications|core\s+qualifications)(?:\s*[:|\-—]|\s*$)",
            re.IGNORECASE,
        ),
    ),
    (
        "Responsibilities",
        "unspecified",
        re.compile(
            r"^\s*(?:responsibilities|key\s+responsibilities|what\s+you(?:'ll|\s+will)\s+do|role\s+overview|about\s+the\s+role)(?:\s*[:|\-—]|\s*$)",
            re.IGNORECASE,
        ),
    ),
]

# Technologies explicitly treated as outside the 27-skill Twin catalog during JD parsing
# so they remain visible under Additional Job Requirements without being silently merged.
JD_OUTSIDE_CATALOG_SKILL_RULES: List[ExplicitSkillRule] = [
    ExplicitSkillRule(
        skill_name="Kubernetes",
        category="Cloud & DevOps",
        pattern=_token_boundary_re("Kubernetes", "K8s"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="Terraform",
        category="Cloud & DevOps",
        pattern=_token_boundary_re("Terraform"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="Ansible",
        category="Cloud & DevOps",
        pattern=_token_boundary_re("Ansible"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="Podman",
        category="Cloud & DevOps",
        pattern=_token_boundary_re("Podman"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="Jenkins",
        category="Cloud & DevOps",
        pattern=_token_boundary_re("Jenkins"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="PostgreSQL",
        category="Databases",
        pattern=_token_boundary_re("PostgreSQL", "Postgres"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="MySQL",
        category="Databases",
        pattern=_token_boundary_re("MySQL"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
    ExplicitSkillRule(
        skill_name="AWS Services (EC2 / S3 / Lambda / EKS)",
        category="Cloud & DevOps",
        pattern=_token_boundary_re("AWS Lambda", "AWS EC2", "AWS S3", "Amazon S3", "Amazon EKS", "AWS RDS"),
        normalized_skill_id=None,
        match_type="unmapped_explicit",
    ),
]

# Build JD rule list: prefer JD_OUTSIDE_CATALOG_SKILL_RULES for specific outside-catalog tools,
# while reusing all punctuation-safe rules from EXPLICIT_SKILL_RULES (including C in JDs).
_JD_OVERRIDE_NAMES = {"PostgreSQL", "MySQL"}
_JD_FILTERED_RULES: List[ExplicitSkillRule] = []
for _r in EXPLICIT_SKILL_RULES:
    if _r.skill_name in _JD_OVERRIDE_NAMES:
        continue
    if _r.skill_name == "Docker & Containers":
        _JD_FILTERED_RULES.append(
            ExplicitSkillRule(
                skill_name="Docker",
                category="Cloud & DevOps",
                pattern=_token_boundary_re("Docker", "Containerization"),
                normalized_skill_id="docker",
                match_type="exact",
            )
        )
    elif _r.skill_name == "CI/CD & Automation":
        _JD_FILTERED_RULES.append(
            ExplicitSkillRule(
                skill_name="CI/CD & Automation",
                category="Cloud & DevOps",
                pattern=_token_boundary_re("CI/CD", "CICD", "GitHub Actions"),
                normalized_skill_id="cicd",
                match_type="exact",
            )
        )
    elif _r.skill_name == "Cloud Computing Platforms":
        _JD_FILTERED_RULES.append(
            ExplicitSkillRule(
                skill_name="AWS / Azure / GCP Cloud",
                category="Cloud & DevOps",
                pattern=_token_boundary_re(
                    "Amazon Web Services",
                    "AWS",
                    "Google Cloud Platform",
                    "GCP",
                    "Microsoft Azure",
                    "Azure",
                    "Cloud Computing",
                    "Cloud Architecture",
                ),
                normalized_skill_id="cloud",
                match_type="alias",
            )
        )
    elif _r.skill_name == "C":
        # Allow standalone C in Job Descriptions when adjacent to JD tech punctuation or programming
        _JD_FILTERED_RULES.append(
            ExplicitSkillRule(
                skill_name="C",
                category="Programming",
                pattern=re.compile(
                    r"(?<!Grade\s)(?<!Section\s)(?<!Part\s)(?<!Option\s)"
                    rf"(?<![A-Za-z0-9_.+#-])C{_RIGHT_BOUNDARY}"
                    r"(?=\s*(?:,|/|\||\.|and\b|or\b|programming\b|language\b|$))",
                ),
                normalized_skill_id="c-cpp",
                match_type="alias",
                skills_section_only=False,
            )
        )
    else:
        _JD_FILTERED_RULES.append(_r)

JD_SKILL_RULES: List[ExplicitSkillRule] = [*JD_OUTSIDE_CATALOG_SKILL_RULES, *_JD_FILTERED_RULES]


def _detect_jd_section_and_priority(
    line: str,
    current_section: str,
    current_priority: str,
) -> tuple[str, str, str]:
    stripped = line.strip()
    has_inline_colon = ":" in stripped[:42] or "—" in stripped[:42]
    next_section = current_section
    next_priority = current_priority
    if len(stripped) <= 60 or has_inline_colon:
        for sec_label, prio, pat in JD_SECTION_PATTERNS:
            if pat.match(stripped):
                next_section = sec_label
                next_priority = prio
                break

    # Line-level inline overrides (without mutating section default for next lines)
    line_priority = next_priority
    lower = stripped.lower()
    if any(cue in lower for cue in ("nice to have", "good to have", "bonus", "preferred:", "a plus", "optional:")):
        line_priority = "preferred"
    elif any(cue in lower for cue in ("must have", "mandatory:", "required:")):
        line_priority = "required"
    return next_section, next_priority, line_priority


def extract_jd_requirements(jd_text: str) -> Dict[str, Any]:
    """
    Extract traceable Job Description skill requirements with priority classification
    (required / preferred / unspecified), outside-catalog technologies, and 'A or B' alternatives.
    """
    explicit_by_key: Dict[str, Dict[str, Any]] = {}
    alternative_groups: Dict[str, Dict[str, Any]] = {}
    prio_rank = {"required": 2, "preferred": 1, "unspecified": 0}
    section = "General Description"
    section_priority = "unspecified"

    for raw_line in jd_text.splitlines():
        trimmed = " ".join(raw_line.split())
        if not trimmed:
            continue
        section, section_priority, line_priority = _detect_jd_section_and_priority(
            trimmed, section, section_priority
        )
        clean_line = _mask_non_evidence_spans(trimmed)

        line_matches: List[Dict[str, Any]] = []
        # Track character spans matched so overlapping rules (e.g. AWS EC2 vs AWS) do not duplicate
        claimed_spans: List[tuple[int, int]] = []

        for rule in JD_SKILL_RULES:
            for match in rule.pattern.finditer(clean_line):
                span = (match.start(), match.end())
                if any(not (span[1] <= cs[0] or span[0] >= cs[1]) for cs in claimed_spans):
                    continue
                claimed_spans.append(span)
                matched_text = match.group(0).strip()
                meta = SKILL_BY_ID.get(rule.normalized_skill_id) if rule.normalized_skill_id else None
                is_mapped = meta is not None
                item_info = {
                    "skill_id": meta["id"] if meta else rule.skill_name.lower().replace(" ", "-"),
                    "skill_name": rule.skill_name,
                    "matched_text": matched_text,
                    "normalized_skill_id": meta["id"] if meta else None,
                    "normalized_skill_name": meta["name"] if meta else None,
                    "is_mapped_to_twin": is_mapped,
                    "category": rule.category,
                    "match_type": "unmapped_explicit" if not is_mapped else ("exact" if rule.match_type == "exact" else "alias"),
                    "priority": line_priority,
                    "source_section": section,
                    "source_snippet": trimmed[:120],
                    "start": span[0],
                    "end": span[1],
                }
                line_matches.append(item_info)

                key = f"{rule.skill_name.lower()}::{meta['id'] if meta else 'ext'}"
                if key not in explicit_by_key:
                    stored = {k: v for k, v in item_info.items() if k not in {"start", "end"}}
                    stored["matched_terms"] = [matched_text]
                    explicit_by_key[key] = stored
                else:
                    existing = explicit_by_key[key]
                    existing_rank = prio_rank[existing["priority"]]
                    new_rank = prio_rank[line_priority]
                    if new_rank > existing_rank:
                        # Explicit Required > Preferred > Unspecified: promote metadata cleanly
                        existing["priority"] = line_priority
                        existing["source_section"] = section
                        existing["source_snippet"] = trimmed[:120]
                        existing["matched_terms"] = [matched_text]
                        existing["matched_text"] = matched_text
                    elif new_rank == existing_rank:
                        seen_lower = {t.lower() for t in existing["matched_terms"]}
                        if matched_text.lower() not in seen_lower:
                            existing["matched_terms"].append(matched_text)
                            existing["matched_text"] = ", ".join(existing["matched_terms"])

        # Detect explicit 'A or B' / 'A, or B' / 'A / B' alternatives on the same line
        line_matches.sort(key=lambda m: m["start"])
        for idx in range(len(line_matches) - 1):
            left = line_matches[idx]
            right = line_matches[idx + 1]
            between = clean_line[left["end"] : right["start"]]
            if re.fullmatch(r"\s*(?:,?\s*or|/)\s*", between, flags=re.IGNORECASE):
                label = f"{left['matched_text']} or {right['matched_text']}"
                gkey = "||".join(sorted([left["skill_id"], right["skill_id"]]))
                if gkey not in alternative_groups:
                    option_ids = []
                    for opt in (left, right):
                        if opt["normalized_skill_id"]:
                            option_ids.append(opt["normalized_skill_id"])
                    has_unmapped = not (left["is_mapped_to_twin"] and right["is_mapped_to_twin"])
                    unmapped_names = [
                        opt["skill_name"] for opt in (left, right) if not opt["is_mapped_to_twin"]
                    ]
                    limitation = None
                    if has_unmapped and option_ids:
                        limitation = (
                            f"Alternative option {', '.join(unmapped_names)} is outside the 27-skill Twin catalog "
                            "and cannot be evaluated automatically."
                        )
                    elif has_unmapped and not option_ids:
                        limitation = (
                            f"Both options ({', '.join(unmapped_names)}) are outside the 27-skill Twin catalog "
                            "and excluded from deterministic scoring."
                        )
                    alternative_groups[gkey] = {
                        "label": label,
                        "options": [left["skill_name"], right["skill_name"]],
                        "option_mapped_ids": sorted(set(option_ids)),
                        "option_explicit_keys": [
                            f"{left['skill_name'].lower()}::{left['normalized_skill_id'] or 'ext'}",
                            f"{right['skill_name'].lower()}::{right['normalized_skill_id'] or 'ext'}",
                        ],
                        "priority": line_priority,
                        "has_unmapped_option": has_unmapped,
                        "evaluation_limitation": limitation,
                        "source_section": section,
                        "source_snippet": trimmed[:120],
                    }

    all_requirements = sorted(explicit_by_key.values(), key=lambda x: x["skill_name"].lower())
    outside_catalog = [r for r in all_requirements if not r["is_mapped_to_twin"]]

    # Aggregate unique mapped Twin skills (keeping highest priority if both required and preferred appear)
    mapped_by_id: Dict[str, Dict[str, Any]] = {}
    for req in all_requirements:
        nid = req["normalized_skill_id"]
        if not nid or nid not in SKILL_BY_ID:
            continue
        meta = SKILL_BY_ID[nid]
        if nid not in mapped_by_id:
            mapped_by_id[nid] = {
                "skill_id": nid,
                "skill_name": meta["name"],
                "category": meta["category"],
                "priority": req["priority"],
                "matched_terms": [req["matched_text"]],
                "source_sections": [req["source_section"]],
                "source_snippet": req["source_snippet"],
            }
        else:
            existing = mapped_by_id[nid]
            if prio_rank[req["priority"]] > prio_rank[existing["priority"]]:
                existing["priority"] = req["priority"]
            if req["matched_text"] not in existing["matched_terms"]:
                existing["matched_terms"].append(req["matched_text"])
            if req["source_section"] not in existing["source_sections"]:
                existing["source_sections"].append(req["source_section"])

    return {
        "all_requirements": all_requirements,
        "mapped_competencies": sorted(mapped_by_id.values(), key=lambda x: x["skill_name"]),
        "outside_catalog_skills": outside_catalog,
        "alternative_groups": list(alternative_groups.values()),
    }
