import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { DashboardPage } from '@/pages/DashboardPage';
import { InterviewAndIntelligencePage } from '@/pages/InterviewAndIntelligencePage';
import { MyTwinPage } from '@/pages/MyTwinPage';
import { SettingsPage } from '@/pages/SettingsPage';
import { TwinCorePage } from '@/pages/TwinCorePage';

const mockFetchMyTwin = vi.fn();
const mockFetchTwinHistory = vi.fn();
const mockFetchMyEvidence = vi.fn();
const mockFetchGrowthPulse = vi.fn();
const mockFetchAssessmentHistory = vi.fn();
const mockFetchDashboardState = vi.fn();
const mockFetchMyProfile = vi.fn();
const mockFetchHealth = vi.fn();
const mockFetchCopilotHistory = vi.fn();
const mockAskCareerCopilot = vi.fn();
const mockClearCopilotHistory = vi.fn();

vi.mock('@/hooks/useAuth', () => ({
  useAuth: () => ({
    user: { id: 'u-1', full_name: 'Demo Student', email: 'demo@kharizent-demo.com', role: 'student' },
    isAuthenticated: true,
    isLoading: false,
  }),
}));

vi.mock('@/hooks/useTheme', () => ({
  useTheme: () => ({ theme: 'light', toggleTheme: vi.fn() }),
}));

vi.mock('@/services/authService', () => ({
  authHeader: () => ({}),
  fetchDashboardState: () => mockFetchDashboardState(),
  fetchMyProfile: () => mockFetchMyProfile(),
}));

vi.mock('@/services/apiClient', () => ({
  apiClient: { patch: vi.fn() },
  fetchHealth: () => mockFetchHealth(),
}));

vi.mock('@/services/twinService', () => ({
  addMyEvidence: vi.fn(),
  deleteMyEvidence: vi.fn(),
  fetchCareerCatalog: vi.fn(async () => ({
    roles: [{ slug: 'python-developer', title: 'Python Developer' }],
  })),
  fetchMyTwin: () => mockFetchMyTwin(),
  fetchTwinHistory: () => mockFetchTwinHistory(),
  fetchMyEvidence: () => mockFetchMyEvidence(),
  fetchGrowthPulse: () => mockFetchGrowthPulse(),
  fetchAssessmentHistory: () => mockFetchAssessmentHistory(),
  fetchInterviewHistory: vi.fn(async () => []),
  fetchCopilotHistory: () => mockFetchCopilotHistory(),
  askCareerCopilot: (...args: unknown[]) => mockAskCareerCopilot(...args),
  clearCopilotHistory: () => mockClearCopilotHistory(),
  downloadTwinReportPdf: vi.fn(async () => new Blob(['%PDF-1.4'])),
  downloadTwinReportMarkdown: vi.fn(async () => '# Report'),
  startInterviewSession: vi.fn(),
  submitInterviewAnswer: vi.fn(),
}));

function wrap(ui: React.ReactElement, route = '/') {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('Release Differentiators & Diagnostics UI', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockFetchDashboardState.mockResolvedValue({
      onboarding_completed: true,
      full_name: 'Demo Student',
      target_role_slug: 'python-developer',
      target_role_title: 'Python Developer',
      claimed_skills_count: 3,
      verified_skills_count: 1,
      resumes_count: 1,
      assessments_completed: 1,
      interviews_completed: 0,
      has_sufficient_evidence: true,
      empty_state_guidance: [],
    });
    mockFetchMyProfile.mockResolvedValue({
      email: 'demo.student@kharizent-demo.com',
      onboarding_completed: true,
      country: 'India',
      institution: 'Sample Institute',
      degree: 'B.Tech',
      branch: 'Computer Science',
      branch_or_major: 'Computer Science',
      academic_status: 'Final Year',
      graduation_year: 2027,
      target_role_slug: 'python-developer',
      career_interests: ['python-developer'],
      self_reported_skills: ['Python'],
      custom_skills: [],
      weekly_learning_hours: 10,
      learning_preference: 'balanced',
      ai_consent: true,
      ai_processing_consent: true,
    });
    mockFetchGrowthPulse.mockResolvedValue({
      user_id: 'u-1',
      has_verified_evidence: true,
      overall_readiness_index: 54.0,
      evidence_coverage_pct: 25.0,
      verified_skills_count: 1,
      claimed_skills_count: 2,
      weights_assumption_note: 'Deterministic rubric weights.',
      components: [],
      assessment_summary: {
        total_attempts: 1,
        technical_attempts: 1,
        aptitude_attempts: 0,
        latest_technical_accuracy: 80.0,
        latest_aptitude_accuracy: null,
      },
      twin_snapshot: {
        readiness_index: 54.0,
        has_verified_evidence: true,
      },
    });
    mockFetchAssessmentHistory.mockResolvedValue([]);
    mockFetchMyTwin.mockResolvedValue({
      user_id: 'u-1',
      target_role_slug: 'python-developer',
      target_role_title: 'Python Developer',
      algorithm_version: 'twin-compat-v0.3',
      has_verified_evidence: true,
      readiness_index: 54.0,
      readiness_note: 'Based on verified assessments.',
      competencies: [
        {
          skill_id: 'python',
          skill_name: 'Python',
          category: 'Programming',
          claimed_level: 70,
          verified_level: 65,
          verification_status: 'Partially Verified',
          evidence_count: 1,
          verified_evidence_count: 1,
          unverified_evidence_count: 0,
          evidence_confidence: 0.65,
          confidence_label: 'Moderate Confidence',
          sources: ['Assessment-supported'],
        },
      ],
      role_recommendations: [
        {
          role_slug: 'python-developer',
          role_title: 'Python Developer',
          category: 'Software Engineering',
          compatibility_score: 48.0,
          verified_coverage_pct: 40.0,
          claimed_alignment_pct: 60.0,
          interest_alignment_pct: 100.0,
          matched_skills: ['Python'],
          missing_skills: [
            {
              skill_id: 'fastapi',
              skill_name: 'FastAPI',
              category: 'Backend',
              current_verified: 0,
              current_claimed: 0,
              required_level: 70,
              gap_magnitude: 70,
              importance: 0.85,
              prerequisites: ['python'],
              prerequisites_met: true,
            },
          ],
          supporting_evidence_count: 1,
          explanation: 'Strong Python baseline; build FastAPI evidence.',
          dataset_source: 'curated',
        },
      ],
      gap_matrix: [],
      role_benchmarks: [],
      next_moves: [
        {
          skill_id: 'fastapi',
          skill_name: 'FastAPI',
          action_title: 'Build verified FastAPI proof',
          importance: 0.85,
          competency_gap: 0.7,
          prerequisites_met: true,
          missing_prerequisites: [],
          evidence_strength: 0.0,
          estimated_effort_hours: 12,
          priority_score: 82.4,
          rationale: 'Closes key Python Developer backend gap.',
          decision_trace: {
            why_recommended: 'FastAPI accounts for 85% weight in Python Developer benchmark.',
            skill_gap_addressed: 'Verified proficiency 0% vs benchmark 70% (70pt gap)',
            target_role: 'Python Developer',
            supporting_evidence: ['Prerequisites met: Python verified at 65%'],
            expected_direction: 'Improves Python Developer compatibility up to ~12%',
            how_to_verify: 'Complete Technical Assessment items for FastAPI or InterviewLab.',
          },
        },
      ],
      skill_genome_nodes: [],
      skill_genome_edges: [],
    });
    mockFetchTwinHistory.mockResolvedValue([
      {
        id: 'snap-1',
        trigger_event: 'onboarding',
        event_summary: 'Completed guided student onboarding baseline',
        target_role_slug: 'python-developer',
        target_role_title: 'Python Developer',
        compatibility_score: 18.0,
        verified_skills_count: 0,
        created_at: '2026-12-18T10:00:00Z',
        compatibility_delta: null,
        role_changed_from_previous: false,
      },
      {
        id: 'snap-2',
        trigger_event: 'assessment:technical',
        event_summary: 'Completed Technical Assessment (updated ProofVault)',
        target_role_slug: 'python-developer',
        target_role_title: 'Python Developer',
        compatibility_score: 48.0,
        previous_compatibility_score: 18.0,
        verified_skills_count: 1,
        previous_verified_skills_count: 0,
        created_at: '2026-12-18T12:00:00Z',
        compatibility_delta: 30.0,
        verified_count_delta: 1,
        role_changed_from_previous: false,
      },
      {
        id: 'snap-3',
        trigger_event: 'profile:role-switch',
        event_summary: 'Switched target career benchmark',
        target_role_slug: 'data-analyst',
        target_role_title: 'Data Analyst',
        compatibility_score: 26.5,
        previous_compatibility_score: 48.0,
        verified_skills_count: 1,
        previous_verified_skills_count: 1,
        created_at: '2026-12-18T13:00:00Z',
        compatibility_delta: null,
        verified_count_delta: 0,
        role_changed_from_previous: true,
      },
    ]);
    mockFetchMyEvidence.mockResolvedValue([
      {
        id: 'ev-1',
        user_id: 'u-1',
        skill_id: 'python',
        skill_name: 'Python',
        category: 'Programming',
        proficiency_score: 65,
        evidence_source: 'Assessment-supported',
        evidence_strength: 'Strong',
        is_verified_source: true,
        verification_status: 'Verified System Evidence',
        score_label: 'Assessed — Moderate confidence',
        artifact_title: 'Technical Diagnostic #1',
        created_at: '2026-12-18T12:00:00Z',
      },
    ]);
    mockFetchHealth.mockResolvedValue({
      status: 'healthy',
      service: 'KHARIZENT AI',
      tagline: 'Your potential. Decoded.',
      version: '0.3.0',
      environment: 'development',
      phase: 'Release v0.3',
      timestamp_utc: '2026-12-18T17:00:00Z',
      database: {
        provider: 'mongodb',
        mode: 'local',
        configured: true,
        connected: true,
        database_name: 'kharizent_ai',
        status: 'connected',
        message: 'Local MongoDB connection verified via ping.',
      },
      ai: {
        provider: 'gemini',
        model: 'gemini-3.5-flash-lite',
        configured: true,
        status: 'configured',
        timeout_ms: 8000,
      },
    });
    mockFetchCopilotHistory.mockResolvedValue({
      count: 1,
      messages: [
        {
          id: 'cp-1',
          question: 'How is my readiness score calculated?',
          detected_intents: ['score_calculation'],
          mode: 'deterministic_grounded',
          ai_status: 'consent_required',
          ai_message: 'AI processing consent is disabled.',
          reply: {
            answer: 'Scoring Calculation Breakdown: Technical Competency (30%), Coding (25%)...',
            referenced_metrics: ['GrowthPulse Readiness: 54.0% (Pillar Coverage 25.0%)'],
            recommended_next_step: 'Complete Technical Assessment items for FastAPI',
          },
          suggested_links: [{ label: 'View GrowthPulse Breakdown', to: '/intelligence?tab=growthpulse' }],
          created_at: '2026-12-19T10:00:00Z',
        },
      ],
    });
    mockAskCareerCopilot.mockResolvedValue({
      id: 'cp-2',
      mode: 'deterministic_grounded',
      answer: 'Priority Skill Gaps: FastAPI (0% vs 70%).',
      referenced_metrics: ['GapMatrix: FastAPI (0%/70%)'],
      recommended_next_step: 'Build FastAPI API service',
    });
    mockClearCopilotHistory.mockResolvedValue({ cleared: true, deleted_count: 1 });
  });

  it('expands Career Decision Trace on Dashboard NextMove cards', async () => {
    wrap(<DashboardPage />, '/dashboard');

    await waitFor(() => {
      expect(screen.getByText(/Build verified FastAPI proof/i)).toBeInTheDocument();
    });

    const toggle = screen.getByRole('button', { name: /why recommended/i });
    fireEvent.click(toggle);

    expect(
      screen.getByText(/Verified proficiency 0% vs benchmark 70%/i),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Improves Python Developer compatibility up to ~12%/i),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Complete Technical Assessment items for FastAPI/i),
    ).toBeInTheDocument();
  });

  it('renders Career Proof Portfolio on TwinCorePage', async () => {
    wrap(<TwinCorePage />, '/twin-core?tab=proofvault');

    await waitFor(() => {
      expect(screen.getByText(/Career Proof Portfolio/i)).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: /Print Portfolio View/i })).toBeInTheDocument();
    expect(screen.getByText(/not an externally accredited certificate/i)).toBeInTheDocument();
  });

  it('renders Twin Evolution Replay on MyTwinPage (/my-twin) with events, scores, skill changes, and role-safe deltas', async () => {
    wrap(<MyTwinPage />, '/my-twin');

    await waitFor(() => {
      expect(screen.getByText(/Twin Evolution Replay/i)).toBeInTheDocument();
    });
    expect(screen.getByText('3 snapshot(s)')).toBeInTheDocument();
    expect(screen.getByText('Completed guided student onboarding baseline')).toBeInTheDocument();
    expect(screen.getByText('Completed Technical Assessment (updated ProofVault)')).toBeInTheDocument();
    expect(screen.getByText(/Compatibility: 18% → 48%/i)).toBeInTheDocument();
    expect(screen.getByText(/\+1 verified/i)).toBeInTheDocument();
    expect(screen.getByText('+30%')).toBeInTheDocument();
    expect(screen.getByText('Role switched — delta withheld')).toBeInTheDocument();
  });

  it('renders database mode and AI service diagnostics in Settings About tab', async () => {
    wrap(<SettingsPage />, '/settings?tab=about');

    await waitFor(() => {
      expect(screen.getByText('Local MongoDB')).toBeInTheDocument();
    });
    expect(screen.getByText(/gemini-3\.5-flash-lite/i)).toBeInTheDocument();
    expect(screen.getByText(/Timeout: 8000ms/i)).toBeInTheDocument();
  });

  it('renders conversational Career Copilot with persisted chat, suggestions, copy, module links, and New Chat', async () => {
    wrap(<InterviewAndIntelligencePage />, '/intelligence?tab=copilot');

    await waitFor(() => {
      expect(screen.getByText(/Scoring Calculation Breakdown/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/View GrowthPulse Breakdown/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /What are my top 3 skill gaps\?/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Copy/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /What are my top 3 skill gaps\?/i }));
    await waitFor(() => {
      expect(mockAskCareerCopilot).toHaveBeenCalledWith('What are my top 3 skill gaps?');
    });

    fireEvent.click(screen.getByRole('button', { name: /New Chat/i }));
    await waitFor(() => {
      expect(mockClearCopilotHistory).toHaveBeenCalled();
    });
  });

  it('renders Career Intelligence Reports section list and PDF/MD export buttons', async () => {
    wrap(<InterviewAndIntelligencePage />, '/intelligence?tab=reports');

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Career Intelligence Reports' })).toBeInTheDocument();
    });
    expect(screen.getByText(/Twin Evolution Replay Trend & Deltas/i)).toBeInTheDocument();
    expect(screen.getByText(/Career Proof Portfolio \(0% vs Verified Proof\)/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Download PDF Report/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Download Markdown/i })).toBeInTheDocument();
  });
});
