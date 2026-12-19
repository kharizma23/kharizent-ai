import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { TwinCorePage } from '@/pages/TwinCorePage';

const mockAddMyEvidence = vi.fn();
const mockFetchMyEvidence = vi.fn();
const mockFetchMyTwin = vi.fn();
const mockFetchTwinHistory = vi.fn();

vi.mock('@/services/twinService', () => ({
  addMyEvidence: (...args: unknown[]) => mockAddMyEvidence(...args),
  deleteMyEvidence: vi.fn(),
  fetchMyEvidence: () => mockFetchMyEvidence(),
  fetchMyTwin: () => mockFetchMyTwin(),
  fetchTwinHistory: () => mockFetchTwinHistory(),
  fetchCareerCatalog: vi.fn(async () => ({ roles: [] })),
}));

function renderProofVault() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/twin-core?tab=proofvault']}>
        <TwinCorePage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('ProofVault Integrity & Presentation', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockFetchMyTwin.mockResolvedValue({
      user_id: 'u-1',
      target_role_slug: 'backend-engineer',
      target_role_title: 'Backend Engineer',
      algorithm_version: 'twin-compat-v0.2',
      has_verified_evidence: true,
      readiness_index: 64.0,
      competencies: [],
      role_recommendations: [],
      gap_matrix: [],
      next_moves: [],
      skill_genome_nodes: [],
      skill_genome_edges: [],
    });
    mockFetchTwinHistory.mockResolvedValue([]);
    mockFetchMyEvidence.mockResolvedValue([
      {
        id: 'ev-resume-1',
        user_id: 'u-1',
        skill_id: 'python',
        skill_name: 'Python',
        category: 'Programming',
        proficiency_score: 60,
        evidence_source: 'Resume-mentioned',
        evidence_strength: 'Moderate',
        is_verified_source: false,
        verification_status: 'Unverified Claim',
        score_label: 'Resume-mentioned — Proficiency not assessed',
        score_explanation:
          'Internal unverified claim baseline weight (60) used for secondary alignment only; proficiency has not been measured.',
        proficiency_is_measured: false,
        artifact_title: 'Resume upload: cv.pdf',
        created_at: '2026-12-16T12:00:00Z',
      },
      {
        id: 'ev-assess-1',
        user_id: 'u-1',
        skill_id: 'sql',
        skill_name: 'SQL & Relational Databases',
        category: 'Databases',
        proficiency_score: 85,
        evidence_source: 'Assessment-supported',
        evidence_strength: 'Strong',
        is_verified_source: true,
        verification_status: 'Verified System Evidence',
        score_label: 'Measured assessment score',
        proficiency_is_measured: true,
        artifact_title: 'Technical Assessment (SQL: 4/5)',
        created_at: '2026-12-16T12:10:00Z',
      },
    ]);
    mockAddMyEvidence.mockResolvedValue({ id: 'new-ev-1' });
  });

  it('prevents manual selection of Assessment/Interview sources, adapts fields, and avoids raw 60% on resume mentions', async () => {
    renderProofVault();

    // Wait for form & records
    const sourceSelect = (await screen.findByLabelText(/Evidence Category/i)) as HTMLSelectElement;
    const optionValues = Array.from(sourceSelect.options).map((o) => o.value);
    expect(optionValues).toEqual(['Project-supported', 'Certification', 'Self-reported']);
    expect(optionValues).not.toContain('Assessment-supported');
    expect(optionValues).not.toContain('Interview-supported');
    expect(optionValues).not.toContain('Resume-mentioned');

    // Resume-mentioned MUST show "Proficiency not assessed" instead of raw "60%"
    expect(
      screen.getByText(/Resume-mentioned — Proficiency not assessed/i),
    ).toBeInTheDocument();
    expect(screen.queryByText(/^60%$/)).not.toBeInTheDocument();

    // Assessment-supported shows measured score
    expect(screen.getByText(/85% — Measured assessment score/i)).toBeInTheDocument();

    // Default Project evidence requires Project Title + Project Description
    fireEvent.change(screen.getByLabelText(/Project Title/i), {
      target: { value: 'FastAPI Auth Microservice' },
    });
    fireEvent.change(screen.getByLabelText(/Project Description/i), {
      target: { value: 'Implemented JWT refresh rotation and Pytest test suite.' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Record Unverified Claim/i }));

    await waitFor(() => {
      expect(mockAddMyEvidence).toHaveBeenCalledWith(
        expect.objectContaining({
          evidence_source: 'Project-supported',
          artifact_title: 'FastAPI Auth Microservice',
          description: 'Implemented JWT refresh rotation and Pytest test suite.',
        }),
        expect.anything(),
      );
    });

    // Switch to Certification -> shows Issuing Organization field
    fireEvent.change(sourceSelect, { target: { value: 'Certification' } });
    expect(await screen.findByLabelText(/Issuing Organization/i)).toBeInTheDocument();

    // Switch to Self-reported -> shows explicitly labeled unverified slider
    fireEvent.change(sourceSelect, { target: { value: 'Self-reported' } });
    expect(
      await screen.findByLabelText(/Self-Assessed Proficiency — Unverified/i),
    ).toBeInTheDocument();
  });
});
