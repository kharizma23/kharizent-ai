from typing import List

from app.schemas.twin_preview import (
    FeedbackLoopStep,
    NextMoveAction,
    PlatformOverviewResponse,
    PotentialDNAAxis,
    ProofVaultEntry,
    SignatureModuleInfo,
    SkillGenomeEdge,
    SkillGenomeNode,
    TwinDemoPreviewResponse,
    TwinSummaryMetrics,
)


def calculate_next_move_priority(
    importance: float,
    competency_gap: float,
    prerequisites_met: bool,
    evidence_strength: float,
    estimated_effort_hours: float,
) -> float:
    """
    Deterministic NextMove Engine priority formula (v0.1-preview).

    Weights:
    - Skill importance (0.35)
    - Competency gap (0.35)
    - Low evidence penalty / verification opportunity (0.15 * (1 - evidence_strength))
    - Effort efficiency bonus (0.15 * min(1.0, 8.0 / estimated_effort_hours))
    - Prerequisite readiness gate (1.0 if met, 0.55 multiplier if blocked)
    """
    prerequisite_factor = 1.0 if prerequisites_met else 0.55
    evidence_opportunity = 1.0 - evidence_strength
    effort_efficiency = min(1.0, 8.0 / max(estimated_effort_hours, 1.0))

    raw_score = (
        0.35 * importance
        + 0.35 * competency_gap
        + 0.15 * evidence_opportunity
        + 0.15 * effort_efficiency
    ) * prerequisite_factor

    return round(min(100.0, max(0.0, raw_score * 100.0)), 1)


def get_platform_overview() -> PlatformOverviewResponse:
    """Return the canonical KHARIZENT AI platform overview and 17 signature modules."""
    feedback_loop: List[FeedbackLoopStep] = [
        FeedbackLoopStep(
            step=1,
            title="Collect Evidence",
            module="ProofVault & ResumeLens",
            summary="Ingest resume claims, projects, coursework, and prior assessment artifacts.",
        ),
        FeedbackLoopStep(
            step=2,
            title="Update Competency Model",
            module="Kharizent Twin & Potential DNA",
            summary="Recalculate claimed vs. evidence-verified competency vectors.",
        ),
        FeedbackLoopStep(
            step=3,
            title="Calculate Career Compatibility",
            module="RoleSync & Opportunity Radar",
            summary="Compute transparent, weighted fit against target role requirements.",
        ),
        FeedbackLoopStep(
            step=4,
            title="Identify Skill Gaps",
            module="GapMatrix & SkillGenome",
            summary="Isolate missing competencies, prerequisite blockers, and weak evidence.",
        ),
        FeedbackLoopStep(
            step=5,
            title="Recommend Learning Actions",
            module="NextMove Engine & PathForge",
            summary="Prioritize concrete actions by importance, gap, prerequisites, and effort.",
        ),
        FeedbackLoopStep(
            step=6,
            title="Conduct Assessments",
            module="CodeArena, AptiCore & InterviewLab",
            summary="Validate practical problem-solving, aptitude, and communication.",
        ),
        FeedbackLoopStep(
            step=7,
            title="Update Evidence",
            module="ProofVault",
            summary="Attach timestamped rubric scores and verified artifacts to skill records.",
        ),
        FeedbackLoopStep(
            step=8,
            title="Recalculate Competency Model",
            module="GrowthPulse & Kharizent Twin",
            summary="Evolve the Personal Career Digital Twin and track longitudinal readiness.",
        ),
    ]

    modules: List[SignatureModuleInfo] = [
        SignatureModuleInfo(
            id="kharizent-twin",
            number=1,
            name="Kharizent Twin",
            subtitle="Personal Career Digital Twin",
            category="core_twin",
            target_phase="Phase 3 Core",
            status="implemented",
            description="Central evolving digital model unifying skills, evidence, assessments, and career fit.",
        ),
        SignatureModuleInfo(
            id="potential-dna",
            number=2,
            name="Potential DNA",
            subtitle="Evidence-based competency fingerprint",
            category="core_twin",
            target_phase="Phase 3 Core",
            status="implemented",
            description="Multidimensional competency profile distinguishing claimed skills from verified abilities.",
        ),
        SignatureModuleInfo(
            id="futurelab",
            number=3,
            name="FutureLab",
            subtitle="Interactive career what-if simulation",
            category="intelligence",
            target_phase="Phase 5",
            status="implemented",
            description="Simulate hypothetical skill improvements without altering persisted competency records.",
        ),
        SignatureModuleInfo(
            id="skillgenome",
            number=4,
            name="SkillGenome",
            subtitle="Interactive skill relationship graph",
            category="core_twin",
            target_phase="Phase 5",
            status="implemented",
            description="Graph mapping prerequisite skills, learning dependencies, and target role links.",
        ),
        SignatureModuleInfo(
            id="pathforge",
            number=5,
            name="PathForge",
            subtitle="Adaptive learning roadmap",
            category="intelligence",
            target_phase="Phase 5",
            status="implemented",
            description="Prerequisite-ordered learning plan adapting to assessment outcomes and available hours.",
        ),
        SignatureModuleInfo(
            id="proofvault",
            number=6,
            name="ProofVault",
            subtitle="Skill and project evidence management",
            category="core_twin",
            target_phase="Phase 3 Core",
            status="implemented",
            description="Structured ledger tracking evidence source, verification strength, and supporting artifacts.",
        ),
        SignatureModuleInfo(
            id="resumelens",
            number=7,
            name="ResumeLens",
            subtitle="AI-powered resume intelligence",
            category="career_prep",
            target_phase="Phase 4",
            status="implemented",
            description="Deterministic section extraction and explainable resume quality diagnostics.",
        ),
        SignatureModuleInfo(
            id="rolesync",
            number=8,
            name="RoleSync",
            subtitle="Job description compatibility analysis",
            category="career_prep",
            target_phase="Phase 4",
            status="implemented",
            description="Compare target job descriptions against verified Twin competencies.",
        ),
        SignatureModuleInfo(
            id="gapmatrix",
            number=9,
            name="GapMatrix",
            subtitle="Multidimensional skill gap analysis",
            category="intelligence",
            target_phase="Phase 3",
            status="implemented",
            description="Quantify competency gaps by role importance, prerequisite depth, and evidence.",
        ),
        SignatureModuleInfo(
            id="codearena",
            number=10,
            name="CodeArena",
            subtitle="Python coding assessment",
            category="assessment",
            target_phase="Practice Catalog (Sandbox Exec Disabled)",
            status="preview_active",
            description="Python problem-solving catalog and explanations; arbitrary server execution intentionally disabled.",
        ),
        SignatureModuleInfo(
            id="apticore",
            number=11,
            name="AptiCore",
            subtitle="Aptitude assessment intelligence",
            category="assessment",
            target_phase="Phase 6",
            status="implemented",
            description="Timed quantitative, logical, and verbal diagnostics feeding verified evidence.",
        ),
        SignatureModuleInfo(
            id="interviewlab",
            number=12,
            name="InterviewLab",
            subtitle="Adaptive AI interview preparation",
            category="career_prep",
            target_phase="Phase 6",
            status="implemented",
            description="Rubric-scored technical, behavioral, and HR mock interviews grounded in Twin data.",
        ),
        SignatureModuleInfo(
            id="growthpulse",
            number=13,
            name="GrowthPulse",
            subtitle="Advanced performance analytics",
            category="intelligence",
            target_phase="Phase 7",
            status="implemented",
            description="Weighted Career Readiness Index, coverage gating, and downloadable Twin reports.",
        ),
        SignatureModuleInfo(
            id="opportunity-radar",
            number=14,
            name="Opportunity Radar",
            subtitle="Career opportunity discovery",
            category="career_prep",
            target_phase="Phase 3",
            status="implemented",
            description="Explainable matching against a curated, documented dataset of engineering roles.",
        ),
        SignatureModuleInfo(
            id="nextmove-engine",
            number=15,
            name="NextMove Engine",
            subtitle="Prioritized learning action recommendations",
            category="intelligence",
            target_phase="Phase 3 Core",
            status="implemented",
            description="Ranks next actions using importance, gap, prerequisites, evidence strength, and effort.",
        ),
        SignatureModuleInfo(
            id="career-copilot",
            number=16,
            name="Career Copilot",
            subtitle="Context-aware AI career assistant",
            category="intelligence",
            target_phase="Phase 7",
            status="implemented",
            description="Explains deterministic Twin scores and guides decisions without fabricating metrics.",
        ),
        SignatureModuleInfo(
            id="institutional-intelligence",
            number=17,
            name="Institutional Intelligence",
            subtitle="Privacy-preserving placement training analytics",
            category="institutional",
            target_phase="Deferred (Post-Core)",
            status="planned",
            description="Aggregated cohort readiness and gap telemetry protecting individual student privacy.",
        ),
    ]

    return PlatformOverviewResponse(
        product_name="KHARIZENT AI",
        academic_title=(
            "KHARIZENT AI — An Explainable Human Potential Intelligence and "
            "Adaptive Career Evolution System"
        ),
        tagline="Your potential. Decoded.",
        core_concept="Personal Career Digital Twin",
        current_phase="Core Platform Complete (Phases 1–7)",
        feedback_loop=feedback_loop,
        modules=modules,
    )


def get_twin_demo_preview() -> TwinDemoPreviewResponse:
    """Return a clearly labeled Phase 1 demonstration dataset for the Kharizent Twin preview."""
    potential_dna: List[PotentialDNAAxis] = [
        PotentialDNAAxis(
            dimension="Python & Core CS",
            claimed_score=84,
            verified_score=74,
            target_role_benchmark=85,
            evidence_count=4,
        ),
        PotentialDNAAxis(
            dimension="Data Structures",
            claimed_score=76,
            verified_score=58,
            target_role_benchmark=82,
            evidence_count=2,
        ),
        PotentialDNAAxis(
            dimension="Backend APIs",
            claimed_score=72,
            verified_score=64,
            target_role_benchmark=80,
            evidence_count=3,
        ),
        PotentialDNAAxis(
            dimension="Databases & SQL",
            claimed_score=68,
            verified_score=46,
            target_role_benchmark=78,
            evidence_count=1,
        ),
        PotentialDNAAxis(
            dimension="System Testing",
            claimed_score=55,
            verified_score=40,
            target_role_benchmark=72,
            evidence_count=1,
        ),
        PotentialDNAAxis(
            dimension="Communication",
            claimed_score=78,
            verified_score=69,
            target_role_benchmark=75,
            evidence_count=2,
        ),
    ]

    raw_actions = [
        {
            "id": "nm-1",
            "skill": "Databases & SQL",
            "action_title": "Complete relational indexing & query optimization diagnostic",
            "importance": 0.90,
            "competency_gap": 0.41,
            "prerequisites_met": True,
            "evidence_strength": 0.25,
            "estimated_effort_hours": 6.0,
            "rationale": "High target-role importance with only resume-level evidence; prerequisites satisfied.",
        },
        {
            "id": "nm-2",
            "skill": "Data Structures",
            "action_title": "Solve 6 medium graph & tree benchmarks in CodeArena",
            "importance": 0.88,
            "competency_gap": 0.29,
            "prerequisites_met": True,
            "evidence_strength": 0.45,
            "estimated_effort_hours": 8.0,
            "rationale": "Closes a 24-point verified gap against the Backend Engineer target benchmark.",
        },
        {
            "id": "nm-3",
            "skill": "System Testing",
            "action_title": "Add automated API integration test suite to ProofVault project",
            "importance": 0.78,
            "competency_gap": 0.44,
            "prerequisites_met": True,
            "evidence_strength": 0.20,
            "estimated_effort_hours": 5.0,
            "rationale": "Low effort requirement to elevate claimed testing skill into project-supported proof.",
        },
        {
            "id": "nm-4",
            "skill": "Distributed Caching",
            "action_title": "Design cache invalidation module after Databases & SQL mastery",
            "importance": 0.72,
            "competency_gap": 0.65,
            "prerequisites_met": False,
            "evidence_strength": 0.10,
            "estimated_effort_hours": 10.0,
            "rationale": "Prerequisite Databases & SQL verification is still pending; ranked after blockers.",
        },
    ]

    next_moves: List[NextMoveAction] = sorted(
        [
            NextMoveAction(
                id=item["id"],
                skill=item["skill"],
                action_title=item["action_title"],
                importance=item["importance"],
                competency_gap=item["competency_gap"],
                prerequisites_met=item["prerequisites_met"],
                evidence_strength=item["evidence_strength"],
                estimated_effort_hours=item["estimated_effort_hours"],
                priority_score=calculate_next_move_priority(
                    importance=item["importance"],
                    competency_gap=item["competency_gap"],
                    prerequisites_met=item["prerequisites_met"],
                    evidence_strength=item["evidence_strength"],
                    estimated_effort_hours=item["estimated_effort_hours"],
                ),
                rationale=item["rationale"],
            )
            for item in raw_actions
        ],
        key=lambda action: action.priority_score,
        reverse=True,
    )

    proof_vault: List[ProofVaultEntry] = [
        ProofVaultEntry(
            id="pv-1",
            skill_name="Python 3",
            category="Programming",
            claimed_level=84,
            verified_level=74,
            evidence_source="Assessment-supported",
            evidence_strength="Strong",
            verification_status="Verified",
            last_updated="2026-12-10 (Demo)",
        ),
        ProofVaultEntry(
            id="pv-2",
            skill_name="REST API Design (FastAPI)",
            category="Backend",
            claimed_level=72,
            verified_level=64,
            evidence_source="Project-supported",
            evidence_strength="Moderate",
            verification_status="Partially Verified",
            last_updated="2026-12-08 (Demo)",
        ),
        ProofVaultEntry(
            id="pv-3",
            skill_name="Data Structures & Algorithms",
            category="Core CS",
            claimed_level=76,
            verified_level=58,
            evidence_source="Assessment-supported",
            evidence_strength="Moderate",
            verification_status="Partially Verified",
            last_updated="2026-12-06 (Demo)",
        ),
        ProofVaultEntry(
            id="pv-4",
            skill_name="MongoDB & SQL Modeling",
            category="Databases",
            claimed_level=68,
            verified_level=46,
            evidence_source="Resume-mentioned",
            evidence_strength="Low",
            verification_status="Unverified Claim",
            last_updated="2026-12-04 (Demo)",
        ),
        ProofVaultEntry(
            id="pv-5",
            skill_name="Automated Testing (Pytest)",
            category="Quality Engineering",
            claimed_level=55,
            verified_level=40,
            evidence_source="Self-reported",
            evidence_strength="Low",
            verification_status="Unverified Claim",
            last_updated="2026-12-02 (Demo)",
        ),
    ]

    skill_genome_nodes: List[SkillGenomeNode] = [
        SkillGenomeNode(
            id="py",
            label="Python Fundamentals",
            node_type="verified_skill",
            proficiency=74,
            required=75,
            category="Programming",
            x=40,
            y=110,
        ),
        SkillGenomeNode(
            id="dsa",
            label="Data Structures",
            node_type="partial_skill",
            proficiency=58,
            required=82,
            category="Core CS",
            x=280,
            y=40,
        ),
        SkillGenomeNode(
            id="api",
            label="Backend APIs (FastAPI)",
            node_type="partial_skill",
            proficiency=64,
            required=80,
            category="Backend",
            x=280,
            y=180,
        ),
        SkillGenomeNode(
            id="db",
            label="Databases & Indexing",
            node_type="missing_skill",
            proficiency=46,
            required=78,
            category="Databases",
            x=520,
            y=180,
        ),
        SkillGenomeNode(
            id="role-be",
            label="Target: Backend Engineer",
            node_type="target_role",
            proficiency=66,
            required=80,
            category="Opportunity Radar",
            x=760,
            y=110,
        ),
    ]

    skill_genome_edges: List[SkillGenomeEdge] = [
        SkillGenomeEdge(id="e1", source="py", target="dsa", relation="prerequisite"),
        SkillGenomeEdge(id="e2", source="py", target="api", relation="prerequisite"),
        SkillGenomeEdge(id="e3", source="api", target="db", relation="data_layer"),
        SkillGenomeEdge(id="e4", source="dsa", target="role-be", relation="required_competency"),
        SkillGenomeEdge(id="e5", source="db", target="role-be", relation="critical_gap"),
    ]

    verified_avg = sum(axis.verified_score for axis in potential_dna) / len(potential_dna)
    target_avg = sum(axis.target_role_benchmark for axis in potential_dna) / len(potential_dna)
    compatibility = round(min(100.0, (verified_avg / target_avg) * 100.0), 1)
    verified_items = sum(1 for item in proof_vault if item.verification_status == "Verified")
    verified_ratio = round((verified_items / len(proof_vault)) * 100.0, 1)

    summary = TwinSummaryMetrics(
        persona_label="Demonstration Twin Profile — Final-Year CS Candidate",
        target_role="Backend Software Engineer (Curated Baseline)",
        twin_readiness_index=round(verified_avg, 1),
        role_compatibility_score=compatibility,
        verified_skill_ratio=verified_ratio,
        evidence_items_count=len(proof_vault),
        readiness_assumptions_note=(
            "Internal preparation indicator using Phase 1 demonstration dataset and "
            "initial deterministic weights (Technical 30%, Coding 25%, Aptitude 15%, "
            "Interview 15%, Evidence 10%, Learning 5%). Not a hiring probability."
        ),
    )

    return TwinDemoPreviewResponse(
        is_demo_data=True,
        demo_notice=(
            "DEMO DATA: Values shown here are synthetic demonstration records served by "
            "the FastAPI preview engine until Phase 2 authentication and MongoDB persistence."
        ),
        algorithm_version="nextmove-v0.1-preview",
        summary=summary,
        potential_dna=potential_dna,
        next_moves=next_moves,
        proof_vault=proof_vault,
        skill_genome_nodes=skill_genome_nodes,
        skill_genome_edges=skill_genome_edges,
    )
