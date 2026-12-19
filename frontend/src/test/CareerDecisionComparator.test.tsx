import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ThemeProvider } from '@/hooks/useTheme';
import { FutureLabPage } from '@/pages/FutureLabPage';

const defaultComparePayload = {
  is_hypothetical: true,
  mutated_records: false,
  disclaimer: 'HYPOTHETICAL SIMULATION: non-mutating and not a hiring probability.',
  algorithm_version: 'twin-compat-v0.3',
  target_role_slug: 'backend-engineer',
  target_role_title: 'Backend Software Engineer',
  baseline_compatibility: 30.0,
  baseline_verified_coverage_pct: 25.0,
  has_verified_evidence: true,
  recommended_scenario_labels: ['Scenario B'],
  is_tie: false,
  decision_summary: 'Top hypothetical option: Scenario B (REST API Design) — +14.0 pts over 10h (+1.400 pts/h).',
  explainable_reasoning: {
    why_ranked_first: 'Scenario B ranks #1 because it delivers the highest gain per user-estimated hour.',
    requirements_addressed: 'Addresses REST API Design (benchmark 75% with 20% role weight).',
    prerequisite_considerations: 'All mapped prerequisites are satisfied.',
    validation_plan: 'Validate via Technical Assessments or InterviewLab.',
    simulation_limitation: 'Simulated gains are not guaranteed actual progress or employment outcomes.',
  },
  scenarios: [
    {
      rank: 1,
      is_tied_top: true,
      scenario_label: 'Scenario B',
      skill_id: 'rest-apis',
      skill_name: 'REST API Design',
      category: 'Backend',
      current_verified_proficiency: 0,
      current_claimed_proficiency: 55,
      has_verified_evidence: false,
      target_proficiency: 80,
      estimated_learning_hours: 10,
      current_role_compatibility: 30.0,
      simulated_role_compatibility: 44.0,
      compatibility_gain_pts: 14.0,
      gain_per_hour: 1.4,
      gain_per_hour_note: '+1.400 compatibility pts per estimated learning hour.',
      is_role_requirement: true,
      required_level: 75,
      importance: 0.2,
      prerequisites: ['Python'],
      missing_prerequisites: [],
      prerequisites_met: true,
      recommended_learning_action: 'Study REST API Design via PathForge.',
      recommended_assessment_action: 'Take Technical Assessment.',
      pathforge_url: '/pathforge',
      assessment_url: '/assessments?tab=technical',
      ranking_note: 'Top efficiency.',
    },
    {
      rank: 2,
      is_tied_top: false,
      scenario_label: 'Scenario A',
      skill_id: 'dsa',
      skill_name: 'Data Structures & Algorithms',
      category: 'Core CS',
      current_verified_proficiency: 0,
      current_claimed_proficiency: 0,
      has_verified_evidence: false,
      target_proficiency: 75,
      estimated_learning_hours: 20,
      current_role_compatibility: 30.0,
      simulated_role_compatibility: 39.0,
      compatibility_gain_pts: 9.0,
      gain_per_hour: 0.45,
      gain_per_hour_note: '+0.450 pts/h.',
      is_role_requirement: true,
      required_level: 75,
      importance: 0.15,
      prerequisites: ['Python'],
      missing_prerequisites: ['Python'],
      prerequisites_met: false,
      recommended_learning_action: 'Complete Python first.',
      recommended_assessment_action: 'Take DSA Assessment.',
      pathforge_url: '/pathforge',
      assessment_url: '/assessments?tab=technical',
      ranking_note: 'Second rank.',
    },
  ],
};

const mockCompare = vi.fn();

vi.mock('@/services/twinService', () => ({
  fetchCareerCatalog: vi.fn().mockResolvedValue({
    roles: [{ slug: 'backend-engineer', title: 'Backend Software Engineer', category: 'Backend', summary: 'API' }],
  }),
  fetchSkillCatalog: vi.fn().mockResolvedValue({
    skills: [
      { id: 'rest-apis', name: 'REST API Design', category: 'Backend', aliases: [], prerequisites: ['python'] },
      { id: 'dsa', name: 'Data Structures & Algorithms', category: 'Core CS', aliases: [], prerequisites: ['python'] },
      { id: 'sql', name: 'SQL & Relational Databases', category: 'Databases', aliases: [], prerequisites: [] },
    ],
    count: 3,
  }),
  fetchMyTwin: vi.fn().mockResolvedValue({
    user_id: 'u1',
    target_role_slug: 'backend-engineer',
    target_role_title: 'Backend Software Engineer',
    algorithm_version: 'twin-compat-v0.3',
    has_verified_evidence: true,
    readiness_index: 30.0,
    readiness_note: 'Note',
    competencies: [
      {
        skill_id: 'rest-apis',
        skill_name: 'REST API Design',
        category: 'Backend',
        claimed_level: 55,
        verified_level: 0,
        verification_status: 'Unverified Claim',
        evidence_count: 1,
        is_assessed: false,
        sources: [],
      },
    ],
    role_recommendations: [
      {
        role_slug: 'backend-engineer',
        role_title: 'Backend Software Engineer',
        category: 'Backend',
        compatibility_score: 30.0,
        verified_coverage_pct: 25.0,
        claimed_alignment_pct: 40.0,
        interest_alignment_pct: 100.0,
        matched_skills: [],
        missing_skills: [],
        supporting_evidence_count: 1,
        explanation: 'Sample',
        dataset_source: 'curated',
      },
    ],
    gap_matrix: [
      {
        skill_id: 'rest-apis',
        skill_name: 'REST API Design',
        category: 'Backend',
        current_verified: 0,
        current_claimed: 55,
        required_level: 75,
        gap_magnitude: 75,
        importance: 0.2,
        prerequisites: ['python'],
        prerequisites_met: true,
      },
      {
        skill_id: 'dsa',
        skill_name: 'Data Structures & Algorithms',
        category: 'Core CS',
        current_verified: 0,
        current_claimed: 0,
        required_level: 75,
        gap_magnitude: 75,
        importance: 0.15,
        prerequisites: ['python'],
        prerequisites_met: false,
      },
      {
        skill_id: 'sql',
        skill_name: 'SQL & Relational Databases',
        category: 'Databases',
        current_verified: 0,
        current_claimed: 0,
        required_level: 70,
        gap_magnitude: 70,
        importance: 0.15,
        prerequisites: [],
        prerequisites_met: true,
      },
    ],
    next_moves: [],
    skill_genome_nodes: [],
    skill_genome_edges: [],
    suggested_projects: [],
  }),
  runFutureLab: vi.fn().mockResolvedValue({}),
  compareFutureLabDecisions: (...args: unknown[]) => mockCompare(...args),
}));

describe('FutureLab Career Decision Comparator UI', () => {
  beforeEach(() => {
    mockCompare.mockReset();
    mockCompare.mockResolvedValue(defaultComparePayload);
  });

  it('renders baseline, three editable scenarios, runs comparison, and shows explainable ranking & links', async () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <ThemeProvider>
          <MemoryRouter initialEntries={['/futurelab?tab=comparator']}>
            <FutureLabPage />
          </MemoryRouter>
        </ThemeProvider>
      </QueryClientProvider>,
    );

    expect(await screen.findByText(/Current Compatibility Baseline/i)).toBeInTheDocument();
    expect(await screen.findByText('30%')).toBeInTheDocument();
    expect(screen.getByLabelText('Scenario A skill')).toBeInTheDocument();
    expect(screen.getByLabelText('Scenario B skill')).toBeInTheDocument();
    expect(screen.getByLabelText('Scenario C skill')).toBeInTheDocument();

    const compareBtn = screen.getByRole('button', { name: /Compare Scenarios/i });
    await waitFor(() => expect(compareBtn).not.toBeDisabled());
    fireEvent.click(compareBtn);
    await waitFor(() => expect(mockCompare).toHaveBeenCalledTimes(1));

    expect(await screen.findByText(/Recommended Hypothetical Focus/i)).toBeInTheDocument();
    expect(screen.getByText(/Why Ranked First/i)).toBeInTheDocument();
    expect(screen.getAllByText(/1\.400 pts\/h/i).length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText(/Missing: Python/i)).toBeInTheDocument();
    expect(screen.getAllByText(/PathForge/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Non-Mutating • Hypothetical Only/i)).toBeInTheDocument();
  });

  it('allows zero learning hours, shows N/A (0h) and excluded rank, and rejects blank/negative hours', async () => {
    mockCompare.mockResolvedValueOnce({
      ...defaultComparePayload,
      recommended_scenario_labels: [],
      is_tie: false,
      decision_summary:
        'All scenarios have 0 estimated learning hours. Positive study-hour estimates are required for efficiency (gain/hour) ranking.',
      explainable_reasoning: {
        ...defaultComparePayload.explainable_reasoning,
        why_ranked_first:
          'Efficiency ranking is unavailable because positive study-hour estimates are required.',
      },
      scenarios: [
        {
          ...defaultComparePayload.scenarios[0],
          rank: null,
          is_tied_top: false,
          estimated_learning_hours: 0,
          gain_per_hour: null,
          ranking_note: 'Excluded from gain-per-hour ranking because 0 learning hours were entered.',
        },
        {
          ...defaultComparePayload.scenarios[1],
          rank: null,
          is_tied_top: false,
          estimated_learning_hours: 0,
          gain_per_hour: null,
          ranking_note: 'Excluded from gain-per-hour ranking because 0 learning hours were entered.',
        },
      ],
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <ThemeProvider>
          <MemoryRouter initialEntries={['/futurelab?tab=comparator']}>
            <FutureLabPage />
          </MemoryRouter>
        </ThemeProvider>
      </QueryClientProvider>,
    );

    const hoursA = await screen.findByLabelText('Scenario A estimated learning hours');
    const hoursB = screen.getByLabelText('Scenario B estimated learning hours');
    const hoursC = screen.getByLabelText('Scenario C estimated learning hours');
    const compareBtn = screen.getByRole('button', { name: /Compare Scenarios/i });
    await waitFor(() => expect(compareBtn).not.toBeDisabled());

    // Negative hours rejected locally
    fireEvent.change(hoursA, { target: { value: '-2' } });
    fireEvent.click(compareBtn);
    expect(await screen.findByRole('alert')).toHaveTextContent(
      /must be a finite number between 0 and 500/i,
    );
    expect(mockCompare).not.toHaveBeenCalled();

    // Blank/missing hours rejected locally (must not silently coerce to 0)
    fireEvent.change(hoursA, { target: { value: '' } });
    fireEvent.click(compareBtn);
    expect(await screen.findByRole('alert')).toHaveTextContent(/is required/i);
    expect(mockCompare).not.toHaveBeenCalled();

    // Entering 0 on all scenarios submits cleanly and renders excluded / N/A (0h) state
    fireEvent.change(hoursA, { target: { value: '0' } });
    fireEvent.change(hoursB, { target: { value: '0' } });
    fireEvent.change(hoursC, { target: { value: '0' } });
    expect(
      screen.getAllByText(/0h allowed for compatibility simulation; excluded from gain\/hour ranking/i)
        .length,
    ).toBe(3);

    fireEvent.click(compareBtn);
    await waitFor(() => expect(mockCompare).toHaveBeenCalledTimes(1));
    expect(mockCompare.mock.calls[0][0].scenarios.every((s: { estimated_learning_hours: number }) => s.estimated_learning_hours === 0)).toBe(true);

    expect(
      await screen.findByText(/Positive Study Hours Required for Ranking/i),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Positive study-hour estimates are required for efficiency/i),
    ).toBeInTheDocument();
    expect(screen.getAllByText('N/A (0h)').length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText('Excluded (0h)').length).toBeGreaterThanOrEqual(2);
  });
});
