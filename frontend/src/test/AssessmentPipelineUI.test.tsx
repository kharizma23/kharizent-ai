import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { TwinCorePage } from '@/pages/TwinCorePage';

const mockAddMyEvidence = vi.fn();
const mockDeleteMyEvidence = vi.fn();
const mockFetchMyEvidence = vi.fn();
const mockFetchMyTwin = vi.fn();
const mockFetchTwinHistory = vi.fn();

vi.mock('@/services/twinService', () => ({
  addMyEvidence: (...args: unknown[]) => mockAddMyEvidence(...args),
  deleteMyEvidence: (...args: unknown[]) => mockDeleteMyEvidence(...args),
  fetchMyEvidence: () => mockFetchMyEvidence(),
  fetchMyTwin: () => mockFetchMyTwin(),
  fetchTwinHistory: () => mockFetchTwinHistory(),
  fetchCareerCatalog: vi.fn(async () => ({
    roles: [{ slug: 'python-developer', title: 'Python Developer' }],
  })),
}));

function renderTwinCore(initialEntry = '/twin-core?tab=explorer') {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[initialEntry]}>
        <TwinCorePage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('Assessment-to-Competency Pipeline & ProofVault UI', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockFetchTwinHistory.mockResolvedValue([]);
    mockFetchMyTwin.mockResolvedValue({
      user_id: 'u-qa',
      target_role_slug: 'python-developer',
      target_role_title: 'Python Developer',
      algorithm_version: 'twin-compat-v0.3',
      has_verified_evidence: true,
      readiness_index: 41.2,
      readiness_note: 'Computed from confidence-calibrated ProofVault evidence.',
      competencies: [
        {
          skill_id: 'sql',
          skill_name: 'SQL & Relational Databases',
          category: 'Databases',
          claimed_level: 60,
          verified_level: 51,
          verification_status: 'Partially Verified',
          evidence_count: 2,
          verified_evidence_count: 1,
          unverified_evidence_count: 1,
          evidence_confidence: 0.25,
          confidence_label: 'Limited Coverage',
          raw_assessment_accuracy: 100,
          distinct_questions_count: 1,
          is_assessed: true,
          sources: ['Assessment-supported', 'Resume-mentioned'],
        },
        {
          skill_id: 'ml',
          skill_name: 'Machine Learning (Scikit-learn)',
          category: 'Data & AI',
          claimed_level: 0,
          verified_level: 51,
          verification_status: 'Partially Verified',
          evidence_count: 1,
          verified_evidence_count: 1,
          unverified_evidence_count: 0,
          evidence_confidence: 0.25,
          confidence_label: 'Limited Coverage',
          raw_assessment_accuracy: 100,
          distinct_questions_count: 1,
          is_assessed: true,
          sources: ['Assessment-supported'],
        },
      ],
      role_benchmarks: [
        { skill_id: 'python', skill_name: 'Python', category: 'Programming', current_verified: 32, current_claimed: 60, required_level: 85, gap_magnitude: 53, importance: 0.98, prerequisites: [], prerequisites_met: true },
        { skill_id: 'oop', skill_name: 'Object-Oriented Programming', category: 'Core CS', current_verified: 51, current_claimed: 60, required_level: 75, gap_magnitude: 24, importance: 0.85, prerequisites: ['python'], prerequisites_met: false },
        { skill_id: 'rest-apis', skill_name: 'REST API Design', category: 'Backend', current_verified: 0, current_claimed: 60, required_level: 72, gap_magnitude: 72, importance: 0.80, prerequisites: ['python'], prerequisites_met: false },
        { skill_id: 'testing', skill_name: 'Automated Software Testing', category: 'Quality Engineering', current_verified: 51, current_claimed: 0, required_level: 75, gap_magnitude: 24, importance: 0.80, prerequisites: ['python'], prerequisites_met: false },
        { skill_id: 'dsa', skill_name: 'Data Structures & Algorithms', category: 'Core CS', current_verified: 0, current_claimed: 55, required_level: 72, gap_magnitude: 72, importance: 0.78, prerequisites: ['python'], prerequisites_met: false },
        { skill_id: 'sql', skill_name: 'SQL & Relational Databases', category: 'Databases', current_verified: 51, current_claimed: 60, required_level: 70, gap_magnitude: 19, importance: 0.75, prerequisites: [], prerequisites_met: true },
        { skill_id: 'git', skill_name: 'Git & Version Control', category: 'Engineering Tools', current_verified: 51, current_claimed: 60, required_level: 72, gap_magnitude: 21, importance: 0.70, prerequisites: [], prerequisites_met: true },
      ],
      additional_assessed_skills: [
        {
          skill_id: 'ml',
          skill_name: 'Machine Learning (Scikit-learn)',
          category: 'Data & AI',
          claimed_level: 0,
          verified_level: 51,
          verification_status: 'Partially Verified',
          evidence_count: 1,
          evidence_confidence: 0.25,
          confidence_label: 'Limited Coverage',
          raw_assessment_accuracy: 100,
          sources: ['Assessment-supported'],
        },
      ],
      role_recommendations: [],
      gap_matrix: [],
      next_moves: [],
      skill_genome_nodes: [],
      skill_genome_edges: [],
      suggested_projects: [],
    });

    mockFetchMyEvidence.mockResolvedValue([
      {
        id: 'ev-sql-1',
        user_id: 'u-qa',
        skill_id: 'sql',
        skill_name: 'SQL & Relational Databases',
        category: 'Databases',
        proficiency_score: 51,
        evidence_source: 'Assessment-supported',
        evidence_strength: 'Moderate',
        is_verified_source: true,
        verification_status: 'Verified System Evidence',
        score_label: 'Measured assessment score',
        proficiency_is_measured: true,
        raw_accuracy_pct: 100,
        correct_count: 1,
        total_questions: 1,
        evidence_confidence: 0.25,
        confidence_label: 'Limited Coverage',
        calibrated_proficiency: 51,
        artifact_title: 'Technical Assessment (SQL & Relational Databases: 1/1)',
        created_at: '2026-12-16T19:19:03Z',
      },
      {
        id: 'ev-proj-1',
        user_id: 'u-qa',
        skill_id: 'python',
        skill_name: 'Python',
        category: 'Programming',
        proficiency_score: 55,
        evidence_source: 'Project-supported',
        evidence_strength: 'Moderate',
        is_verified_source: false,
        verification_status: 'Unverified Claim',
        score_label: 'Unverified project claim (self-submitted)',
        proficiency_is_measured: false,
        artifact_title: 'KHARIZENT AI — Personal Career Digital Twin',
        created_at: '2026-12-16T16:20:00Z',
      },
    ]);
  });

  it('keeps Python Developer benchmarks stable in Potential DNA Matrix and renders additional assessed skills separately', async () => {
    renderTwinCore('/twin-core?tab=explorer');

    expect(
      await screen.findByText(/Additional Assessed Competencies \(Outside Python Developer\)/i),
    ).toBeInTheDocument();
    expect(screen.getByText('Machine Learning (Scikit-learn)')).toBeInTheDocument();

    // Switch Potential DNA Radar -> Matrix and verify all 7 Python Developer benchmarks appear
    fireEvent.click(screen.getByRole('button', { name: /Matrix/i }));
    for (const dim of [
      'Python',
      'Object-Oriented Programming',
      'REST API Design',
      'Automated Software Testing',
      'Data Structures & Algorithms',
      'SQL & Relational Databases',
      'Git & Version Control',
    ]) {
      expect(screen.getByText(dim)).toBeInTheDocument();
    }
  });

  it('renders ProofVault calibrated vs raw accuracy, confidence coverage, counts, and confirmation-protected deletion', async () => {
    mockDeleteMyEvidence.mockResolvedValue(undefined);
    renderTwinCore('/twin-core?tab=proofvault');

    expect(await screen.findByText('Verified: 1')).toBeInTheDocument();
    expect(screen.getByText('Unverified Claims: 1')).toBeInTheDocument();
    expect(screen.getByText('SQL & Relational Databases')).toBeInTheDocument();
    expect(
      screen.getByText(/Calibrated Estimate: 51% • Raw Score: 100% \(1\/1\)/i),
    ).toBeInTheDocument();
    expect(screen.getByText(/Limited Coverage \(25%\)/i)).toBeInTheDocument();

    const delBtn = screen.getByRole('button', {
      name: /Delete Technical Assessment \(SQL & Relational Databases: 1\/1\)/i,
    });
    const recordCard = delBtn.closest('div.rounded-md') as HTMLElement;
    fireEvent.click(delBtn);
    expect(mockDeleteMyEvidence).not.toHaveBeenCalled();

    fireEvent.click(within(recordCard).getByRole('button', { name: /Confirm Delete/i }));
    await waitFor(() => {
      expect(mockDeleteMyEvidence).toHaveBeenCalledTimes(1);
    });
    expect(mockDeleteMyEvidence.mock.calls[0][0]).toBe('ev-sql-1');
  });
});
