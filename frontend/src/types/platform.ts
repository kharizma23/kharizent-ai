export interface DatabaseHealth {
  provider: string;
  mode?: 'local' | 'atlas' | 'unconfigured';
  configured: boolean;
  connected: boolean;
  database_name: string;
  status: 'connected' | 'not_configured' | 'unreachable';
  message: string;
  guidance?: string | null;
  retryable?: boolean;
  consecutive_failures?: number;
}

export interface AiServiceHealth {
  provider: string;
  model: string;
  configured: boolean;
  status: 'configured' | 'not_configured' | 'verified_live' | 'verification_failed';
  timeout_ms: number;
  connectivity_verified?: boolean | null;
  last_verified_at?: string | null;
  verification_message?: string | null;
}

export interface HealthResponse {
  status: 'healthy' | 'degraded';
  service: string;
  tagline: string;
  version: string;
  environment: string;
  phase: string;
  timestamp_utc: string;
  database: DatabaseHealth;
  ai?: AiServiceHealth | null;
}

export interface FeedbackLoopStep {
  step: number;
  title: string;
  module: string;
  summary: string;
}

export type ModuleCategory =
  | 'core_twin'
  | 'intelligence'
  | 'assessment'
  | 'career_prep'
  | 'institutional';

export interface SignatureModuleInfo {
  id: string;
  number: number;
  name: string;
  subtitle: string;
  category: ModuleCategory;
  target_phase: string;
  status: 'implemented' | 'preview_active' | 'planned';
  description: string;
}

export interface PlatformOverviewResponse {
  product_name: string;
  academic_title: string;
  tagline: string;
  core_concept: string;
  current_phase: string;
  feedback_loop: FeedbackLoopStep[];
  modules: SignatureModuleInfo[];
}

export interface PotentialDNAAxis {
  dimension: string;
  claimed_score: number;
  verified_score: number;
  target_role_benchmark: number;
  evidence_count: number;
}

export interface NextMoveAction {
  id: string;
  skill: string;
  action_title: string;
  importance: number;
  competency_gap: number;
  prerequisites_met: boolean;
  evidence_strength: number;
  estimated_effort_hours: number;
  priority_score: number;
  rationale: string;
}

export interface ProofVaultEntry {
  id: string;
  skill_name: string;
  category: string;
  claimed_level: number;
  verified_level: number;
  evidence_source:
    | 'Self-reported'
    | 'Resume-mentioned'
    | 'Assessment-supported'
    | 'Project-supported'
    | 'Interview-supported';
  evidence_strength: 'Low' | 'Moderate' | 'Strong';
  verification_status: 'Unverified Claim' | 'Partially Verified' | 'Verified';
  last_updated: string;
}

export interface SkillGenomeNode {
  id: string;
  label: string;
  node_type: 'verified_skill' | 'partial_skill' | 'missing_skill' | 'target_role';
  proficiency: number;
  required: number;
  category: string;
  x: number;
  y: number;
}

export interface SkillGenomeEdge {
  id: string;
  source: string;
  target: string;
  relation: string;
}

export interface TwinSummaryMetrics {
  persona_label: string;
  target_role: string;
  twin_readiness_index: number;
  role_compatibility_score: number;
  verified_skill_ratio: number;
  evidence_items_count: number;
  readiness_assumptions_note: string;
}

export interface TwinDemoPreviewResponse {
  is_demo_data: boolean;
  demo_notice: string;
  algorithm_version: string;
  summary: TwinSummaryMetrics;
  potential_dna: PotentialDNAAxis[];
  next_moves: NextMoveAction[];
  proof_vault: ProofVaultEntry[];
  skill_genome_nodes: SkillGenomeNode[];
  skill_genome_edges: SkillGenomeEdge[];
}
