from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

EvidenceSource = Literal[
    "Self-reported",
    "Resume-mentioned",
    "Assessment-supported",
    "Project-supported",
    "Certification",
    "Interview-supported",
]

ManualEvidenceSource = Literal[
    "Self-reported",
    "Project-supported",
    "Certification",
]


class SkillEvidenceCreate(BaseModel):
    """Create or attach a manual unverified skill evidence item in ProofVault."""

    skill_name: str = Field(min_length=1, max_length=80)
    proficiency_score: int = Field(default=55, ge=0, le=100)
    evidence_source: str = Field(...)
    artifact_title: str = Field(min_length=2, max_length=160)
    artifact_url: Optional[str] = Field(default=None, max_length=300)
    description: Optional[str] = Field(default=None, max_length=600)
    issuing_organization: Optional[str] = Field(default=None, max_length=160)
    notes: Optional[str] = Field(default=None, max_length=400)

    @field_validator("evidence_source")
    @classmethod
    def reject_system_only_sources(cls, value: str) -> str:
        allowed = {"Self-reported", "Project-supported", "Certification"}
        if value not in allowed:
            raise ValueError(
                f"Manual evidence source '{value}' is not permitted. System-evaluated evidence "
                "('Assessment-supported', 'Interview-supported', 'Resume-mentioned') must "
                "originate from completed Assessments, InterviewLab, or ResumeLens."
            )
        return value


class SkillEvidenceRecord(BaseModel):
    """Persisted ProofVault skill evidence entry."""

    id: str
    user_id: str
    skill_id: str
    skill_name: str
    category: str
    proficiency_score: int
    evidence_source: EvidenceSource
    evidence_strength: Literal["Low", "Moderate", "Strong"]
    is_verified_source: bool
    verification_status: str = "Unverified Claim"
    score_label: str = "Unverified claim"
    score_explanation: str = ""
    proficiency_is_measured: bool = False
    raw_accuracy_pct: Optional[float] = None
    correct_count: Optional[int] = None
    total_questions: Optional[int] = None
    evidence_confidence: Optional[float] = None
    confidence_label: Optional[str] = None
    calibrated_proficiency: Optional[int] = None
    applies_to_technical_competency: bool = True
    is_canonical_skill: bool = True
    artifact_title: str
    artifact_url: Optional[str] = None
    source_metadata: Optional[Dict[str, Any]] = None
    notes: Optional[str] = None
    created_at: str


class SkillCompetencyState(BaseModel):
    """Unified Twin state for one normalized skill."""

    skill_id: str
    skill_name: str
    category: str
    claimed_level: int = Field(ge=0, le=100)
    verified_level: int = Field(ge=0, le=100)
    verification_status: Literal[
        "Unverified Claim",
        "Assessed — Needs Practice",
        "Partially Verified",
        "Verified",
    ]
    evidence_count: int
    verified_evidence_count: int = 0
    unverified_evidence_count: int = 0
    evidence_confidence: float = 0.0
    confidence_label: str = "Not Assessed"
    raw_assessment_accuracy: Optional[float] = None
    distinct_questions_count: int = 0
    is_assessed: bool = False
    sources: List[str]


class RoleSkillGapItem(BaseModel):
    """Gap details for one required skill of a target role."""

    skill_id: str
    skill_name: str
    category: str
    current_verified: int
    current_claimed: int
    required_level: int
    gap_magnitude: int
    importance: float
    prerequisites: List[str]
    prerequisites_met: bool


class RoleCompatibilityItem(BaseModel):
    """Explainable career recommendation entry."""

    role_slug: str
    role_title: str
    category: str
    compatibility_score: float
    verified_coverage_pct: float
    claimed_alignment_pct: float
    interest_alignment_pct: float
    matched_skills: List[str]
    missing_skills: List[RoleSkillGapItem]
    supporting_evidence_count: int
    explanation: str
    dataset_source: str


class DecisionTraceItem(BaseModel):
    """Explainable deterministic rationale for a NextMove learning recommendation."""

    why_recommended: str
    skill_gap_addressed: str
    target_role: str
    supporting_evidence: List[str]
    expected_direction: str
    how_to_verify: str


class RankedLearningMove(BaseModel):
    """Deterministic NextMove Engine action item."""

    skill_id: str
    skill_name: str
    action_title: str
    importance: float
    competency_gap: float
    prerequisites_met: bool
    missing_prerequisites: List[str]
    evidence_strength: float
    estimated_effort_hours: float
    priority_score: float
    rationale: str
    decision_trace: Optional[DecisionTraceItem] = None


class DynamicGenomeNode(BaseModel):
    id: str
    label: str
    node_type: Literal["verified_skill", "partial_skill", "missing_skill", "target_role"]
    proficiency: int
    required: int
    category: str
    x: float
    y: float


class DynamicGenomeEdge(BaseModel):
    id: str
    source: str
    target: str
    relation: str


class LiveTwinResponse(BaseModel):
    """Complete live Personal Career Digital Twin snapshot for the authenticated user."""

    user_id: str
    target_role_slug: str
    target_role_title: str
    algorithm_version: str
    has_verified_evidence: bool
    readiness_index: Optional[float] = None
    readiness_note: str
    competencies: List[SkillCompetencyState]
    role_benchmarks: List[RoleSkillGapItem] = Field(default_factory=list)
    additional_assessed_skills: List[SkillCompetencyState] = Field(default_factory=list)
    quarantined_unknown_skills: List[str] = Field(default_factory=list)
    role_recommendations: List[RoleCompatibilityItem]
    gap_matrix: List[RoleSkillGapItem]
    next_moves: List[RankedLearningMove]
    skill_genome_nodes: List[DynamicGenomeNode]
    skill_genome_edges: List[DynamicGenomeEdge]
    suggested_projects: List[str]


class FutureLabRequest(BaseModel):
    """Non-mutating what-if simulation input."""

    target_role_slug: str = Field(min_length=2, max_length=80)
    hypothetical_skills: Dict[str, int] = Field(
        default_factory=dict,
        description="Map of canonical skill_id to hypothetical proficiency (0-100).",
    )


class FutureLabResponse(BaseModel):
    """Hypothetical career compatibility output (persisted records unchanged)."""

    is_hypothetical: bool = True
    disclaimer: str
    algorithm_version: str
    target_role_slug: str
    target_role_title: str
    baseline_compatibility: float
    simulated_compatibility: float
    improvement_delta: float
    estimated_learning_hours: float
    effort_assumption_note: str
    remaining_gaps: List[RoleSkillGapItem]
    next_moves: List[RankedLearningMove]


class DecisionScenarioInput(BaseModel):
    """One hypothetical skill-improvement scenario with strictly user-entered learning hours."""

    scenario_label: Optional[str] = Field(default=None, max_length=60)
    skill_id: str = Field(min_length=1, max_length=80)
    target_proficiency: int = Field(ge=0, le=100)
    estimated_learning_hours: float = Field(ge=0, le=500, allow_inf_nan=False)


class CareerDecisionCompareRequest(BaseModel):
    """Compare up to three hypothetical skill-improvement scenarios against a target role."""

    target_role_slug: str = Field(min_length=2, max_length=80)
    scenarios: List[DecisionScenarioInput] = Field(min_length=1, max_length=3)


class DecisionScenarioResult(BaseModel):
    """Deterministic comparison output for a single hypothetical scenario."""

    rank: Optional[int] = None
    is_tied_top: bool = False
    scenario_label: str
    skill_id: str
    skill_name: str
    category: str
    current_verified_proficiency: int
    current_claimed_proficiency: int
    has_verified_evidence: bool
    target_proficiency: int
    estimated_learning_hours: float
    current_role_compatibility: float
    simulated_role_compatibility: float
    compatibility_gain_pts: float
    gain_per_hour: Optional[float] = None
    gain_per_hour_note: str
    is_role_requirement: bool
    required_level: Optional[int] = None
    importance: Optional[float] = None
    prerequisites: List[str] = Field(default_factory=list)
    missing_prerequisites: List[str] = Field(default_factory=list)
    prerequisites_met: bool = True
    recommended_learning_action: str
    recommended_assessment_action: str
    pathforge_url: str = "/pathforge"
    assessment_url: str = "/assessments?tab=technical"
    ranking_note: str


class DecisionExplainableReasoning(BaseModel):
    """Structured explainable rationale for the top-ranked hypothetical decision."""

    why_ranked_first: str
    requirements_addressed: str
    prerequisite_considerations: str
    validation_plan: str
    simulation_limitation: str


class CareerDecisionCompareResponse(BaseModel):
    """Non-mutating Career Decision Comparator result (persisted Twin & ProofVault unchanged)."""

    is_hypothetical: bool = True
    mutated_records: bool = False
    disclaimer: str
    algorithm_version: str
    target_role_slug: str
    target_role_title: str
    baseline_compatibility: float
    baseline_verified_coverage_pct: float
    has_verified_evidence: bool
    recommended_scenario_labels: List[str] = Field(default_factory=list)
    is_tie: bool = False
    decision_summary: str
    explainable_reasoning: DecisionExplainableReasoning
    scenarios: List[DecisionScenarioResult]
