import type { SkillGenomeEdge, SkillGenomeNode } from '@/types/platform';

export interface SkillCompetencyState {
  skill_id: string;
  skill_name: string;
  category: string;
  claimed_level: number;
  verified_level: number;
  verification_status:
    | 'Unverified Claim'
    | 'Assessed — Needs Practice'
    | 'Partially Verified'
    | 'Verified';
  evidence_count: number;
  verified_evidence_count?: number;
  unverified_evidence_count?: number;
  evidence_confidence?: number;
  confidence_label?: string;
  raw_assessment_accuracy?: number | null;
  distinct_questions_count?: number;
  is_assessed?: boolean;
  sources: string[];
}

export interface RoleSkillGapItem {
  skill_id: string;
  skill_name: string;
  category: string;
  current_verified: number;
  current_claimed: number;
  required_level: number;
  gap_magnitude: number;
  importance: number;
  prerequisites: string[];
  prerequisites_met: boolean;
}

export interface RoleCompatibilityItem {
  role_slug: string;
  role_title: string;
  category: string;
  compatibility_score: number;
  verified_coverage_pct: number;
  claimed_alignment_pct: number;
  interest_alignment_pct: number;
  matched_skills: string[];
  missing_skills: RoleSkillGapItem[];
  supporting_evidence_count: number;
  explanation: string;
  dataset_source: string;
}

export interface DecisionTraceItem {
  why_recommended: string;
  skill_gap_addressed: string;
  target_role: string;
  supporting_evidence: string[];
  expected_direction: string;
  how_to_verify: string;
}

export interface RankedLearningMove {
  skill_id: string;
  skill_name: string;
  action_title: string;
  importance: number;
  competency_gap: number;
  prerequisites_met: boolean;
  missing_prerequisites: string[];
  evidence_strength: number;
  estimated_effort_hours: number;
  priority_score: number;
  rationale: string;
  decision_trace?: DecisionTraceItem | null;
}

export interface LiveTwinResponse {
  user_id: string;
  target_role_slug: string;
  target_role_title: string;
  algorithm_version: string;
  has_verified_evidence: boolean;
  readiness_index: number | null;
  readiness_note: string;
  competencies: SkillCompetencyState[];
  role_benchmarks?: RoleSkillGapItem[];
  additional_assessed_skills?: SkillCompetencyState[];
  quarantined_unknown_skills?: string[];
  role_recommendations: RoleCompatibilityItem[];
  gap_matrix: RoleSkillGapItem[];
  next_moves: RankedLearningMove[];
  skill_genome_nodes: SkillGenomeNode[];
  skill_genome_edges: SkillGenomeEdge[];
  suggested_projects: string[];
}

export interface SkillEvidenceRecord {
  id: string;
  user_id: string;
  skill_id: string;
  skill_name: string;
  category: string;
  proficiency_score: number;
  evidence_source:
    | 'Self-reported'
    | 'Resume-mentioned'
    | 'Assessment-supported'
    | 'Project-supported'
    | 'Certification'
    | 'Interview-supported';
  evidence_strength: 'Low' | 'Moderate' | 'Strong';
  is_verified_source: boolean;
  verification_status?: string;
  score_label?: string;
  score_explanation?: string;
  proficiency_is_measured?: boolean;
  raw_accuracy_pct?: number | null;
  correct_count?: number | null;
  total_questions?: number | null;
  evidence_confidence?: number | null;
  confidence_label?: string | null;
  calibrated_proficiency?: number | null;
  applies_to_technical_competency?: boolean;
  is_canonical_skill?: boolean;
  artifact_title: string;
  artifact_url?: string | null;
  source_metadata?: Record<string, unknown> | null;
  notes?: string | null;
  created_at: string;
}

export type ManualEvidenceSource = 'Self-reported' | 'Project-supported' | 'Certification';

export interface FutureLabResponse {
  is_hypothetical: boolean;
  disclaimer: string;
  algorithm_version: string;
  target_role_slug: string;
  target_role_title: string;
  baseline_compatibility: number;
  simulated_compatibility: number;
  improvement_delta: number;
  estimated_learning_hours: number;
  effort_assumption_note: string;
  remaining_gaps: RoleSkillGapItem[];
  next_moves: RankedLearningMove[];
}

export interface DecisionScenarioInput {
  scenario_label?: string;
  skill_id: string;
  target_proficiency: number;
  estimated_learning_hours: number;
}

export interface DecisionScenarioResult {
  rank: number | null;
  is_tied_top: boolean;
  scenario_label: string;
  skill_id: string;
  skill_name: string;
  category: string;
  current_verified_proficiency: number;
  current_claimed_proficiency: number;
  has_verified_evidence: boolean;
  target_proficiency: number;
  estimated_learning_hours: number;
  current_role_compatibility: number;
  simulated_role_compatibility: number;
  compatibility_gain_pts: number;
  gain_per_hour: number | null;
  gain_per_hour_note: string;
  is_role_requirement: boolean;
  required_level: number | null;
  importance: number | null;
  prerequisites: string[];
  missing_prerequisites: string[];
  prerequisites_met: boolean;
  recommended_learning_action: string;
  recommended_assessment_action: string;
  pathforge_url: string;
  assessment_url: string;
  ranking_note: string;
}

export interface CareerDecisionCompareResponse {
  is_hypothetical: boolean;
  mutated_records: boolean;
  disclaimer: string;
  algorithm_version: string;
  target_role_slug: string;
  target_role_title: string;
  baseline_compatibility: number;
  baseline_verified_coverage_pct: number;
  has_verified_evidence: boolean;
  recommended_scenario_labels: string[];
  is_tie: boolean;
  decision_summary: string;
  explainable_reasoning: {
    why_ranked_first: string;
    requirements_addressed: string;
    prerequisite_considerations: string;
    validation_plan: string;
    simulation_limitation: string;
  };
  scenarios: DecisionScenarioResult[];
}

export interface ResumeExtractedSkill {
  skill_id: string;
  skill_name: string;
  matched_text?: string;
  normalized_skill_id?: string | null;
  normalized_skill_name?: string | null;
  is_mapped_to_twin?: boolean;
  category: string;
  match_type?: 'exact' | 'alias' | 'unmapped_explicit' | string;
  evidence_status?: string;
  source_section?: string;
  page_number?: number;
  source_snippet?: string;
}

export interface ResumeMappedCompetency {
  skill_id: string;
  skill_name: string;
  category: string;
  match_type: string;
  evidence_status: string;
  matched_terms: string[];
  source_sections: string[];
  page_numbers: number[];
  sources: Array<{
    explicit_skill: string;
    matched_text: string;
    match_type: string;
    source_section: string;
    page_number: number;
    source_snippet: string;
  }>;
}

export interface ResumeQualityBreakdown {
  section_completeness: {
    score: number;
    max_score: number;
    detected_sections: string[];
    missing_sections: string[];
    rule: string;
  };
  skill_density: {
    score: number;
    max_score: number;
    total_extracted_count: number;
    mapped_competency_count: number;
    unmapped_skill_count: number;
    rule: string;
  };
  action_verbs: {
    score: number;
    max_score: number;
    verbs_found: string[];
    rule: string;
  };
  quantified_outcomes: {
    score: number;
    max_score: number;
    metrics_count: number;
    rule: string;
  };
  disclaimer: string;
}

export interface ResumeAnalysisResult {
  id: string;
  filename: string;
  word_count: number;
  detected_sections: string[];
  missing_sections: string[];
  extracted_skills: ResumeExtractedSkill[];
  mapped_competencies?: ResumeMappedCompetency[];
  unmapped_skills?: ResumeExtractedSkill[];
  inferred_associations?: string[];
  synced_to_proofvault?: boolean;
  synced_skill_ids?: string[];
  action_verbs_found: string[];
  quantified_metrics_count: number;
  internal_quality_estimate: number;
  quality_breakdown?: ResumeQualityBreakdown;
  score_disclaimer: string;
  suggestions: string[];
  ai_status: string;
  ai_message?: string | null;
  ai_advice: {
    summary_feedback: string;
    bullet_improvements: string[];
    role_positioning_tip: string;
  } | null;
  created_at: string;
}

export interface ClaimAuditItem {
  evidence_id: string;
  skill_id: string;
  skill_name: string;
  evidence_source: string;
  artifact_title: string;
  source_available: boolean;
  status: 'proposed_retraction' | 'preserved_valid' | 'manual_review_required';
  recommended_selected: boolean;
  reason: string;
  corrected_matched_terms: string[];
  is_suspected_legacy: boolean;
}

export interface ClaimAuditMetricsSnapshot {
  target_role_slug: string;
  target_role_title: string;
  readiness_index: number | null;
  role_compatibility_score: number;
  verified_skills_count: number;
  claimed_skills_count: number;
  resume_mentioned_count: number;
  gap_count: number;
}

export interface ClaimAuditPreviewResponse {
  user_id: string;
  summary: {
    total_resume_claims_inspected: number;
    proposed_retraction_count: number;
    preserved_valid_count: number;
    manual_review_count: number;
  };
  unaffected_records: {
    verified_assessment_project_interview_count: number;
    manual_self_reported_evidence_count: number;
    profile_self_reported_skills_count: number;
    uploaded_resumes_count: number;
    historical_snapshots_count: number;
  };
  before_metrics: ClaimAuditMetricsSnapshot;
  projected_after_metrics: ClaimAuditMetricsSnapshot;
  claims: ClaimAuditItem[];
}

export interface ClaimRetractionResult {
  retracted_count: number;
  retracted_evidence_ids: string[];
  retracted_skill_ids: string[];
  preserved_verified_count: number;
  preserved_resume_count: number;
  before_metrics: ClaimAuditMetricsSnapshot;
  after_metrics: ClaimAuditMetricsSnapshot;
}

export interface RoleSyncRequirementItem {
  skill_name: string;
  explicit_skill: string;
  skill_id?: string | null;
  matched_text: string;
  priority: 'required' | 'preferred' | 'unspecified' | string;
  status: 'verified' | 'claimed_only' | 'missing' | 'outside_catalog' | string;
  is_mapped: boolean;
  source_section: string;
  source_snippet: string;
}

export interface RoleSyncAlternativeGroup {
  label: string;
  options: string[];
  priority: string;
  status: string;
  satisfied_by?: string | null;
  has_unmapped_option: boolean;
  evaluation_limitation?: string | null;
  source_section: string;
  source_snippet: string;
}

export interface RoleSyncScoreBreakdown {
  verified_units_count: number;
  claimed_only_units_count: number;
  missing_units_count: number;
  evaluated_units_count: number;
  outside_catalog_count: number;
  verified_coverage_contribution_pct: number;
  claimed_coverage_contribution_pct: number;
  weighted_coverage_contribution: number;
  weighted_tfidf_contribution: number;
  overall_compatibility_score: number;
  preferred_and_unspecified_note: string;
  formula_explanation: string;
}

export interface RoleSyncResult {
  id: string;
  comparison_id?: string;
  version_id?: string;
  version_number?: number;
  version_count?: number;
  job_title: string;
  job_description?: string | null;
  job_description_fingerprint?: string | null;
  has_saved_job_description?: boolean;
  is_legacy?: boolean;
  extracted_jd_skills: string[];
  matched_verified_skills: string[];
  matched_claimed_only_skills: string[];
  missing_skills: string[];
  required_skills?: RoleSyncRequirementItem[];
  preferred_skills?: RoleSyncRequirementItem[];
  unspecified_skills?: RoleSyncRequirementItem[];
  outside_catalog_skills?: Array<{
    skill_name: string;
    matched_text: string;
    priority: string;
    source_section: string;
    source_snippet: string;
  }>;
  alternative_requirements?: RoleSyncAlternativeGroup[];
  requirement_traceability?: RoleSyncRequirementItem[];
  skill_coverage_pct: number;
  tfidf_text_similarity_pct: number;
  overall_compatibility_score: number;
  previous_compatibility_score?: number | null;
  score_delta?: number | null;
  score_breakdown?: RoleSyncScoreBreakdown;
  disclaimer: string;
  preparation_recommendations: string[];
  algorithm_version?: string | null;
  extraction_algorithm_version?: string | null;
  scoring_algorithm_version?: string | null;
  evaluation_input_fingerprint?: string | null;
  competency_snapshot_id?: string | null;
  deduplicated?: boolean;
  version_action?: string;
  first_evaluated_at?: string;
  last_evaluated_at?: string;
  versions?: RoleSyncResult[];
  created_at: string;
}

export interface PathForgeRoadmap {
  user_id: string;
  target_role_slug: string;
  target_role_title: string;
  learning_preference: string;
  weekly_learning_hours: number;
  total_estimated_hours: number;
  estimated_weeks_to_target: number;
  milestones: Array<{
    order: number;
    skill_id: string;
    skill_name: string;
    priority_score: number;
    prerequisites_met: boolean;
    missing_prerequisites: string[];
    estimated_effort_hours: number;
    target_weeks: string;
    status: string;
    verified_level: number;
    resource_title: string;
    resource_url: string;
    practice_task: string;
    practice_problems?: Array<{
      id: string;
      title: string;
      topic: string;
      difficulty: string;
    }>;
    verification_checkpoint: string;
  }>;
  suggested_projects: string[];
  mastery_rule_note: string;
  generated_at: string;
}

export interface AssessmentQuestion {
  id: string;
  track: 'apticore' | 'technical';
  topic: string;
  skill_id: string;
  difficulty: string;
  question: string;
  options: string[];
}

export interface AssessmentSubmissionResponse {
  attempt: {
    id: string;
    track: string;
    total_questions: number;
    correct_count: number;
    accuracy_pct: number;
    duration_seconds: number;
    weak_topics: string[];
    domain_breakdown?: Record<
      string,
      { correct: number; total: number; accuracy_pct: number }
    >;
    created_at: string;
  };
  review: Array<{
    question_id: string;
    topic: string;
    selected_index: number;
    correct_index: number;
    is_correct: boolean;
    explanation: string;
  }>;
  weak_topics: string[];
  proofvault_updated: string[];
}

export interface CodeArenaExample {
  input: string;
  output: string;
  explanation?: string | null;
}

export interface CodeArenaUserProgress {
  status: 'unattempted' | 'attempted' | 'self_completed' | 'system_verified';
  bookmarked: boolean;
  revision_count: number;
  viewed_solution: boolean;
  hints_revealed: number;
  draft_code?: string | null;
  notes?: string;
  last_practiced_at?: string | null;
  history?: Array<{ event: string; timestamp: string }>;
  grants_verified_competency: boolean;
}

export interface CodingProblem {
  id: string;
  slug?: string;
  title: string;
  topic: string;
  skill_id: string;
  difficulty: 'Easy' | 'Medium' | 'Hard' | string;
  tags?: string[];
  problem_statement: string;
  examples: Array<string | CodeArenaExample>;
  constraints: string[];
  hints: string[];
  entry_function?: string;
  reference_solution?: string;
  solution_explanation: string;
  time_complexity?: string;
  space_complexity?: string;
  starter_code: string;
  source?: string;
  license?: string;
  user_progress?: CodeArenaUserProgress;
}

export interface CodeArenaCatalogResponse {
  execution_enabled: boolean;
  execution_limitation_notice: string;
  catalog_summary?: {
    total_validated_problems: number;
    builtin_original_count: number;
    imported_custom_count: number;
    topics_count: number;
    difficulty_counts: { Easy: number; Medium: number; Hard: number };
    topic_counts: Record<string, number>;
    target_expansion_note: string;
  };
  total_catalog_count: number;
  filtered_count: number;
  page: number;
  page_size: number;
  total_pages: number;
  topics: string[];
  problems: CodingProblem[];
}

export interface CodeArenaRecommendation {
  problem_id: string;
  title: string;
  topic: string;
  skill_id: string;
  matched_skill_id?: string;
  difficulty: string;
  status: string;
  recommendation_score: number;
  reason: string;
}

export interface CodeArenaNonCodingGapSuggestion {
  skill_id: string;
  skill_name: string;
  current_verified: number;
  required_level: number;
  gap_magnitude: number;
  recommended_module: string;
  action_label: string;
  action_url: string;
  reason: string;
}

export interface CodeArenaProgressSummary {
  attempted_count: number;
  self_completed_count: number;
  system_verified_count: number;
  bookmarked_count: number;
  total_revisions: number;
  grants_verified_competency: boolean;
  recent_history: Array<{
    problem_id: string;
    problem_title: string;
    topic: string;
    difficulty: string;
    status: string;
    bookmarked?: boolean;
    revision_count?: number;
    last_practiced_at?: string;
  }>;
  note: string;
}

export interface InterviewSession {
  id: string;
  interview_type: string;
  target_role_slug: string;
  target_role_title: string;
  questions: Array<{ prompt: string; skill_id: string; skill_name: string }>;
  responses: Array<{
    question_index: number;
    question_prompt: string;
    answer_text: string;
    evaluation: {
      evaluation_mode: string;
      ai_status?: string;
      ai_message?: string | null;
      overall_score: number;
      rubric: Record<string, number>;
      strengths: string[];
      gaps: string[];
      improved_answer_tip: string;
      adaptive_followup_question: string;
    };
  }>;
  overall_score: number | null;
  status: string;
  created_at: string;
}

export interface CompetencySnapshot {
  id: string;
  trigger_event: string;
  event_summary?: string;
  algorithm_version?: string;
  target_role_slug: string;
  target_role_title: string;
  compatibility_score: number;
  previous_compatibility_score?: number | null;
  compatibility_delta?: number | null;
  role_changed_from_previous?: boolean;
  verified_coverage_pct: number;
  verified_skills_count: number;
  previous_verified_skills_count?: number | null;
  verified_count_delta?: number | null;
  claimed_skills_count: number;
  avg_verified_level: number;
  created_at: string;
}

export interface GrowthPulseResponse {
  user_id: string;
  target_role_title: string;
  overall_readiness_index: number | null;
  evidence_coverage_pct: number;
  skill_verification_coverage_pct?: number;
  sufficient_for_overall_score: boolean;
  missing_categories: string[];
  components: Array<{
    key: string;
    label: string;
    weight_pct: number;
    score: number | null;
  }>;
  pillar_notes?: Record<string, string>;
  unique_verified_skills_count?: number;
  unique_project_claims_count?: number;
  raw_project_claims_count?: number;
  apticore_domains?: Record<
    string,
    { correct: number; total: number; accuracy_pct: number }
  >;
  weights_assumption_note: string;
  assessment_trend: Array<{ label: string; score: number }>;
  readiness_history: Array<{ id: string; readiness_index: number; created_at: string }>;
  competency_history?: CompetencySnapshot[];
}

export interface CopilotSuggestedLink {
  label: string;
  to: string;
}

export interface CopilotReply {
  id?: string;
  session_id?: string;
  mode: string;
  ai_status?: string;
  ai_message?: string | null;
  answer: string;
  referenced_metrics: string[];
  recommended_next_step: string;
  detected_intents?: string[];
  suggested_links?: CopilotSuggestedLink[];
  created_at?: string;
}

export interface CopilotHistoryItem {
  id: string;
  session_id?: string;
  question: string;
  detected_intents?: string[];
  mode: string;
  ai_status?: string;
  ai_message?: string | null;
  reply: {
    answer: string;
    referenced_metrics: string[];
    recommended_next_step: string;
  };
  suggested_links?: CopilotSuggestedLink[];
  created_at: string;
}
