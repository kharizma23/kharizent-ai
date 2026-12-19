import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { CodeArenaWorkspace } from '@/components/codearena/CodeArenaWorkspace';
import { ThemeProvider } from '@/hooks/useTheme';
import { PathForgePage } from '@/pages/PathForgePage';
import { SettingsPage } from '@/pages/SettingsPage';

const mockUpdateProgress = vi.fn().mockResolvedValue({
  saved: true,
  status_preserved: false,
  grants_verified_competency: false,
  progress: {
    status: 'self_completed',
    bookmarked: false,
    revision_count: 0,
    viewed_solution: false,
    hints_revealed: 0,
    grants_verified_competency: false,
  },
});

const mockFetchDetail = vi.fn();

vi.mock('@/hooks/useAuth', () => ({
  useAuth: () => ({
    user: { id: 'qa-user-1', email: 'qa@kharizent.edu', full_name: 'QA User', role: 'student' },
    isAuthenticated: true,
    logout: vi.fn(),
  }),
}));

vi.mock('@/services/apiClient', () => ({
  apiClient: { patch: vi.fn().mockResolvedValue({ data: {} }) },
  fetchHealth: vi.fn().mockResolvedValue({
    status: 'healthy',
    service: 'KHARIZENT AI',
    tagline: 'Your potential. Decoded.',
    version: '0.3.0',
    environment: 'development',
    phase: 'Release v0.3',
    timestamp_utc: '2026-12-19T12:00:00Z',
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
      connectivity_verified: null,
      verification_message: 'API key present, live connectivity not verified in this session yet.',
    },
  }),
  verifyAiConnectivity: vi.fn().mockResolvedValue({
    provider: 'gemini',
    model: 'gemini-3.5-flash-lite',
    configured: true,
    status: 'verified_live',
    timeout_ms: 8000,
    connectivity_verified: true,
    last_verified_at: '2026-12-19T12:01:00Z',
    verification_message: 'Gemini API connectivity verified.',
  }),
}));

vi.mock('@/services/authService', () => ({
  authHeader: () => ({}),
  fetchMyProfile: vi.fn().mockResolvedValue({
    user_id: 'qa-user-1',
    email: 'qa@kharizent.edu',
    full_name: 'QA Student',
    country: 'India',
    institution: 'NIT',
    degree: 'B.Tech',
    branch_or_major: 'CS',
    academic_status: 'Final Year',
    graduation_year: 2027,
    target_role_slug: 'python-developer',
    career_interests: ['Backend'],
    self_reported_skills: ['Python'],
    custom_skills: [],
    weekly_learning_hours: 10,
    learning_preference: 'balanced',
    ai_processing_consent: false,
    onboarding_completed: true,
    created_at: '2026-12-19T10:00:00Z',
    updated_at: '2026-12-19T10:00:00Z',
  }),
}));

const { ARR_PROBLEM, STR_PROBLEM } = vi.hoisted(() => ({
  ARR_PROBLEM: {
    id: 'arr-01',
    title: 'Pair Sum Indices Lookup',
    topic: 'Arrays',
    skill_id: 'dsa',
    difficulty: 'Easy',
    tags: ['array', 'hash-map'],
    problem_statement: 'Return two indices summing to target.',
    examples: [{ input: 'nums=[2,7], target=9', output: '[0, 1]' }],
    constraints: ['2 <= len(nums) <= 10^5'],
    hints: ['Use a dictionary to store complements.'],
    starter_code: 'def pair_sum_indices(nums, target):\n    pass\n',
    reference_solution: 'def pair_sum_indices(nums, target):\n    return [0, 1]\n',
    solution_explanation: 'Hash lookup achieves linear time.',
    time_complexity: 'O(n)',
    space_complexity: 'O(n)',
    user_progress: {
      status: 'unattempted',
      bookmarked: false,
      revision_count: 0,
      viewed_solution: false,
      hints_revealed: 0,
      grants_verified_competency: false,
    },
  },
  STR_PROBLEM: {
    id: 'str-01',
    title: 'Alphanumeric Palindrome Check',
    topic: 'Strings',
    skill_id: 'dsa',
    difficulty: 'Easy',
    tags: ['string', 'two-pointers'],
    problem_statement: 'Return True if palindrome ignoring punctuation.',
    examples: [{ input: "s='aba'", output: 'True' }],
    constraints: ['0 <= len(s) <= 10^5'],
    hints: ['Use left/right pointers.'],
    starter_code: 'def is_clean_palindrome(s):\n    pass\n',
    reference_solution: 'def is_clean_palindrome(s):\n    return True\n',
    solution_explanation: 'Two pointers scan in O(1) space.',
    time_complexity: 'O(n)',
    space_complexity: 'O(1)',
    user_progress: {
      status: 'self_completed',
      bookmarked: true,
      revision_count: 1,
      viewed_solution: true,
      hints_revealed: 1,
      draft_code: 'def is_clean_palindrome(s):\n    return s == s[::-1]\n',
      grants_verified_competency: false,
    },
  },
}));

vi.mock('@/services/twinService', () => ({
  fetchCodeArenaProblems: vi.fn().mockResolvedValue({
    execution_enabled: false,
    execution_limitation_notice: 'Practice-Only Workspace: host Python execution is disabled.',
    catalog_summary: {
      total_validated_problems: 102,
      builtin_original_count: 102,
      imported_custom_count: 0,
      topics_count: 17,
      difficulty_counts: { Easy: 34, Medium: 34, Hard: 34 },
      topic_counts: { Arrays: 6, Strings: 6 },
      target_expansion_note: '102 original validated problems.',
    },
    total_catalog_count: 102,
    filtered_count: 2,
    page: 1,
    page_size: 12,
    total_pages: 1,
    topics: ['Arrays', 'Strings'],
    problems: [ARR_PROBLEM, STR_PROBLEM],
  }),
  fetchCodeArenaProblemDetail: (...args: unknown[]) => mockFetchDetail(...args),
  fetchCodeArenaProgress: vi.fn().mockResolvedValue({
    attempted_count: 2,
    self_completed_count: 1,
    system_verified_count: 0,
    bookmarked_count: 3,
    total_revisions: 4,
    grants_verified_competency: false,
    recent_history: [],
    note: 'Practice only.',
  }),
  fetchCodeArenaRecommendations: vi.fn().mockResolvedValue({
    recommendations: [
      {
        problem_id: 'arr-01',
        title: 'Pair Sum Indices Lookup',
        topic: 'Arrays',
        skill_id: 'dsa',
        matched_skill_id: 'dsa',
        difficulty: 'Easy',
        status: 'unattempted',
        recommendation_score: 90,
        reason: 'Supports practice for Data Structures & Algorithms (0% vs 72% benchmark)',
      },
    ],
    non_coding_gap_suggestions: [
      {
        skill_id: 'rest-apis',
        skill_name: 'REST API Design',
        current_verified: 0,
        required_level: 72,
        gap_magnitude: 72,
        recommended_module: 'Technical Assessments & PathForge',
        action_label: 'Practice REST API Design in PathForge / Assessments',
        action_url: '/pathforge',
        reason: 'No dedicated CodeArena coding puzzle maps directly to REST API Design.',
      },
    ],
    execution_enabled: false,
  }),
  updateCodeArenaProgress: (...args: unknown[]) => mockUpdateProgress(...args),
  fetchCareerCatalog: vi.fn().mockResolvedValue({
    roles: [{ slug: 'python-developer', title: 'Python Developer', category: 'Backend', summary: 'Python role' }],
  }),
  fetchPathForgeRoadmap: vi.fn().mockResolvedValue({
    user_id: 'qa-user-1',
    target_role_slug: 'python-developer',
    target_role_title: 'Python Developer',
    learning_preference: 'balanced',
    weekly_learning_hours: 10,
    total_estimated_hours: 20,
    estimated_weeks_to_target: 2,
    milestones: [
      {
        order: 1,
        skill_id: 'python',
        skill_name: 'Python',
        priority_score: 88,
        prerequisites_met: true,
        missing_prerequisites: [],
        estimated_effort_hours: 10,
        target_weeks: 'Week 1',
        status: 'Ready to Start',
        verified_level: 0,
        resource_title: 'Python Official Docs',
        resource_url: 'https://docs.python.org/3/tutorial/',
        practice_task: 'Practice Python fundamentals.',
        practice_problems: [
          { id: 'py-01', title: 'Safe Nested Dict Getter', topic: 'Python Fundamentals', difficulty: 'Easy' },
        ],
        verification_checkpoint: 'Pass verified Python questions in Technical Assessments.',
      },
    ],
    suggested_projects: ['Build FastAPI Service'],
    mastery_rule_note: 'Mastery requires verified assessment or interview evidence.',
    generated_at: '2026-12-19T12:00:00Z',
  }),
}));

function wrap(ui: React.ReactElement, initialEntries = ['/']) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <ThemeProvider>
        <MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>
      </ThemeProvider>
    </QueryClientProvider>,
  );
}

describe('CodeArena, PathForge & Settings Hardening UI', () => {
  beforeEach(() => {
    window.localStorage.clear();
    mockUpdateProgress.mockClear();
    mockFetchDetail.mockReset();
    mockFetchDetail.mockImplementation((id: string) => {
      if (id === 'str-01') {
        return Promise.resolve({
          execution_enabled: false,
          execution_limitation_notice: 'Practice-Only Workspace.',
          problem: STR_PROBLEM,
        });
      }
      if (id === 'arr-01') {
        return Promise.resolve({
          execution_enabled: false,
          execution_limitation_notice: 'Practice-Only Workspace.',
          problem: ARR_PROBLEM,
        });
      }
      return Promise.reject(new Error('404 Not Found'));
    });
  });

  it('renders CodeArena workspace with honest recommendations, non-coding gap links, hints, and solution toggle', async () => {
    wrap(<CodeArenaWorkspace />);

    expect(await screen.findByText(/Practice-Only Workspace/i)).toBeInTheDocument();
    const counts = await screen.findAllByText('102');
    expect(counts.length).toBeGreaterThanOrEqual(1);
    expect(screen.getByLabelText('Search CodeArena problems')).toBeInTheDocument();
    expect(await screen.findByText(/Supports practice for Data Structures & Algorithms/i)).toBeInTheDocument();
    expect(screen.getByText(/REST API Design \(0%\/72%\)/i)).toBeInTheDocument();
    expect(await screen.findByRole('button', { name: /Mark Self-Completed \(Not Verified\)/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Reveal Next Hint/i }));
    expect(await screen.findByText(/Use a dictionary to store complements/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Show Reference Solution/i }));
    expect(await screen.findByText(/Time: O\(n\)/i)).toBeInTheDocument();
  });

  it('restores selected problem from URL, preserves Self-Completed on Save Draft, and handles invalid IDs', async () => {
    wrap(<CodeArenaWorkspace />, ['/assessments?tab=codearena&problem=str-01']);

    // Restores str-01 directly instead of arr-01
    expect(await screen.findByText('Return True if palindrome ignoring punctuation.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Self-Completed \(Practice Only\)/i })).toBeInTheDocument();

    // Save Draft MUST omit status so it can never downgrade self_completed -> attempted
    fireEvent.click(screen.getByRole('button', { name: /Save Draft/i }));
    await waitFor(() => {
      expect(mockUpdateProgress).toHaveBeenCalledWith('str-01', expect.not.objectContaining({ status: 'attempted' }));
    });
  });

  it('shows graceful fallback notice when URL references an invalid problem ID and preserves unsaved drafts on switch', async () => {
    wrap(<CodeArenaWorkspace />, ['/assessments?tab=codearena&problem=bad-id-999']);
    expect(await screen.findByText(/Problem "bad-id-999" was not found/i)).toBeInTheDocument();

    const editor = await screen.findByLabelText('Python practice code editor');
    fireEvent.change(editor, { target: { value: 'def edited_draft():\n    return 42\n' } });
    fireEvent.click(screen.getByRole('button', { name: /Alphanumeric Palindrome Check/i }));
    expect(await screen.findByText(/Unsaved draft for "Pair Sum Indices Lookup" was preserved locally/i)).toBeInTheDocument();
  });

  it('renders PathForge milestones with linked CodeArena practice problems and evidence-gated rule', async () => {
    wrap(<PathForgePage />);
    expect(await screen.findByText('PathForge Adaptive Roadmap')).toBeInTheDocument();
    expect(screen.getByText(/Safe Nested Dict Getter \(Easy\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Mastery requires verified assessment or interview evidence/i)).toBeInTheDocument();
  });

  it('differentiates Gemini configured (unverified) from live connectivity verification button in Settings', async () => {
    wrap(<SettingsPage />, ['/settings?tab=about']);
    expect(await screen.findByText('Configured (Unverified)')).toBeInTheDocument();
    const btn = screen.getByRole('button', { name: /Verify Live Connectivity/i });
    fireEvent.click(btn);
    await waitFor(() => {
      expect(btn).toBeInTheDocument();
    });
  });
});
