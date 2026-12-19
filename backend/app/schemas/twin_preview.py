from typing import List, Literal

from pydantic import BaseModel, Field


class SignatureModuleInfo(BaseModel):
    """Metadata describing one of the 17 KHARIZENT AI signature modules."""

    id: str
    number: int
    name: str
    subtitle: str
    category: Literal["core_twin", "intelligence", "assessment", "career_prep", "institutional"]
    target_phase: str
    status: Literal["implemented", "preview_active", "planned"]
    description: str


class FeedbackLoopStep(BaseModel):
    """One stage in the continuous Personal Career Digital Twin feedback loop."""

    step: int
    title: str
    module: str
    summary: str


class PlatformOverviewResponse(BaseModel):
    """Platform identity, continuous loop, and 17-module catalog."""

    product_name: str
    academic_title: str
    tagline: str
    core_concept: str
    current_phase: str
    feedback_loop: List[FeedbackLoopStep]
    modules: List[SignatureModuleInfo]


class PotentialDNAAxis(BaseModel):
    """Comparison between claimed and evidence-verified proficiency on one competency axis."""

    dimension: str
    claimed_score: int = Field(ge=0, le=100)
    verified_score: int = Field(ge=0, le=100)
    target_role_benchmark: int = Field(ge=0, le=100)
    evidence_count: int = Field(ge=0)


class NextMoveAction(BaseModel):
    """Deterministic learning action ranked by the NextMove Engine."""

    id: str
    skill: str
    action_title: str
    importance: float = Field(ge=0.0, le=1.0)
    competency_gap: float = Field(ge=0.0, le=1.0)
    prerequisites_met: bool
    evidence_strength: float = Field(ge=0.0, le=1.0)
    estimated_effort_hours: float = Field(gt=0.0)
    priority_score: float = Field(ge=0.0, le=100.0)
    rationale: str


class ProofVaultEntry(BaseModel):
    """Single skill evidence record showing source and verification weight."""

    id: str
    skill_name: str
    category: str
    claimed_level: int = Field(ge=0, le=100)
    verified_level: int = Field(ge=0, le=100)
    evidence_source: Literal[
        "Self-reported",
        "Resume-mentioned",
        "Assessment-supported",
        "Project-supported",
        "Interview-supported",
    ]
    evidence_strength: Literal["Low", "Moderate", "Strong"]
    verification_status: Literal["Unverified Claim", "Partially Verified", "Verified"]
    last_updated: str


class SkillGenomeNode(BaseModel):
    """Node for the interactive SkillGenome React Flow preview."""

    id: str
    label: str
    node_type: Literal["verified_skill", "partial_skill", "missing_skill", "target_role"]
    proficiency: int = Field(ge=0, le=100)
    required: int = Field(ge=0, le=100)
    category: str
    x: float
    y: float


class SkillGenomeEdge(BaseModel):
    """Directed edge between SkillGenome nodes."""

    id: str
    source: str
    target: str
    relation: str


class TwinSummaryMetrics(BaseModel):
    """Top-level Twin telemetry metrics computed from the demonstration profile."""

    persona_label: str
    target_role: str
    twin_readiness_index: float = Field(ge=0.0, le=100.0)
    role_compatibility_score: float = Field(ge=0.0, le=100.0)
    verified_skill_ratio: float = Field(ge=0.0, le=100.0)
    evidence_items_count: int
    readiness_assumptions_note: str


class TwinDemoPreviewResponse(BaseModel):
    """Phase 1 clearly labeled demonstration payload for the Kharizent Twin workspace."""

    is_demo_data: bool = True
    demo_notice: str
    algorithm_version: str
    summary: TwinSummaryMetrics
    potential_dna: List[PotentialDNAAxis]
    next_moves: List[NextMoveAction]
    proof_vault: List[ProofVaultEntry]
    skill_genome_nodes: List[SkillGenomeNode]
    skill_genome_edges: List[SkillGenomeEdge]
