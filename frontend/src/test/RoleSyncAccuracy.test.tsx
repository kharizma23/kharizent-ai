import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ResumeAndRoleSyncPage } from '@/pages/ResumeAndRoleSyncPage';

const mockAnalyzeRoleSync = vi.fn();
const mockFetchRoleSyncHistory = vi.fn();
const mockDeleteRoleSyncComparison = vi.fn();

vi.mock('@/services/twinService', () => ({
  analyzeRoleSync: (...args: unknown[]) => mockAnalyzeRoleSync(...args),
  fetchRoleSyncHistory: () => mockFetchRoleSyncHistory(),
  deleteRoleSyncComparison: (...args: unknown[]) => mockDeleteRoleSyncComparison(...args),
  fetchResumeHistory: vi.fn(async () => []),
  uploadResume: vi.fn(),
  retryResumeAiSuggestions: vi.fn(),
  confirmResumeProofVaultSync: vi.fn(),
  fetchClaimRetractionPreview: vi.fn(),
  retractResumeClaims: vi.fn(),
  deleteResumeRecord: vi.fn(),
}));

function renderRoleSync() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/career-prep?tab=rolesync']}>
        <ResumeAndRoleSyncPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const PYTHON_HIST_JD =
  'Required Qualifications: Strong Python and FastAPI or Flask API building. Preferred Qualifications: Terraform and Kubernetes experience.';

const CLOUD_HIST_JD =
  'Required Qualifications: Linux, Docker, AWS or Azure infrastructure automation with CI/CD pipelines.';

describe('RoleSync Functional Accuracy & Historical Restoration', () => {
  beforeEach(() => {
    window.sessionStorage.clear();
    vi.clearAllMocks();
    mockFetchRoleSyncHistory.mockResolvedValue([
      {
        id: 'hist-cloud',
        job_title: 'Cloud & DevOps Engineer',
        job_description: CLOUD_HIST_JD,
        has_saved_job_description: true,
        extracted_jd_skills: ['Linux & Operating Systems', 'Docker & Containers', 'Cloud Fundamentals'],
        matched_verified_skills: [],
        matched_claimed_only_skills: ['Cloud Fundamentals'],
        missing_skills: ['Linux & Operating Systems', 'Docker & Containers'],
        skill_coverage_pct: 13.3,
        tfidf_text_similarity_pct: 18.0,
        overall_compatibility_score: 14.5,
        disclaimer: 'Internal career preparation metric only.',
        preparation_recommendations: ['Verify Cloud Fundamentals via assessments.'],
        created_at: '2026-12-16T10:00:00Z',
      },
      {
        id: 'hist-py-v2',
        comparison_id: 'hist-py',
        version_id: 'hist-py-v2',
        version_number: 2,
        version_count: 2,
        score_delta: 1.9,
        job_title: 'Junior Python Developer',
        job_description: PYTHON_HIST_JD,
        has_saved_job_description: true,
        extracted_jd_skills: ['Python', 'FastAPI'],
        matched_verified_skills: [],
        matched_claimed_only_skills: ['Python', 'FastAPI'],
        missing_skills: [],
        required_skills: [
          {
            skill_name: 'Python',
            explicit_skill: 'Python',
            matched_text: 'Python',
            priority: 'required',
            status: 'claimed_only',
            is_mapped: true,
            source_section: 'Required Qualifications',
            source_snippet: 'Required Qualifications: Strong Python and FastAPI or Flask...',
          },
        ],
        preferred_skills: [
          {
            skill_name: 'Terraform',
            explicit_skill: 'Terraform',
            matched_text: 'Terraform',
            priority: 'preferred',
            status: 'outside_catalog',
            is_mapped: false,
            source_section: 'Preferred Qualifications',
            source_snippet: 'Preferred Qualifications: Terraform and Kubernetes...',
          },
        ],
        unspecified_skills: [],
        outside_catalog_skills: [
          {
            skill_name: 'Flask',
            matched_text: 'Flask',
            priority: 'required',
            source_section: 'Required Qualifications',
            source_snippet: 'FastAPI or Flask',
          },
          {
            skill_name: 'Terraform',
            matched_text: 'Terraform',
            priority: 'preferred',
            source_section: 'Preferred Qualifications',
            source_snippet: 'Terraform and Kubernetes',
          },
        ],
        alternative_requirements: [
          {
            label: 'FastAPI or Flask',
            options: ['FastAPI', 'Flask'],
            priority: 'required',
            status: 'claimed_only',
            satisfied_by: 'FastAPI',
            has_unmapped_option: true,
            evaluation_limitation: 'Alternative option Flask is outside the 27-skill Twin catalog.',
            source_section: 'Required Qualifications',
            source_snippet: 'FastAPI or Flask',
          },
        ],
        requirement_traceability: [
          {
            skill_name: 'Python',
            explicit_skill: 'Python',
            matched_text: 'Python',
            priority: 'required',
            status: 'claimed_only',
            is_mapped: true,
            source_section: 'Required Qualifications',
            source_snippet: 'Strong Python',
          },
        ],
        score_breakdown: {
          verified_units_count: 0,
          claimed_only_units_count: 2,
          missing_units_count: 0,
          evaluated_units_count: 2,
          outside_catalog_count: 2,
          verified_coverage_contribution_pct: 0,
          claimed_coverage_contribution_pct: 40,
          weighted_coverage_contribution: 30,
          weighted_tfidf_contribution: 5.4,
          overall_compatibility_score: 27.9,
          preferred_and_unspecified_note: 'Priority labels displayed for ordering.',
          formula_explanation: 'Compatibility (27.9%) = 75% × Skill Coverage + 25% × TF-IDF.',
        },
        skill_coverage_pct: 30.0,
        tfidf_text_similarity_pct: 21.4,
        overall_compatibility_score: 27.9,
        disclaimer: 'Internal career preparation metric only.',
        preparation_recommendations: [
          'Verify claimed JD skills via AptiCore/Technical Assessments or InterviewLab evaluations.',
        ],
        versions: [
          {
            id: 'hist-py-v2',
            version_id: 'hist-py-v2',
            version_number: 2,
            score_delta: 1.9,
            job_title: 'Junior Python Developer',
            job_description: PYTHON_HIST_JD,
            has_saved_job_description: true,
            extracted_jd_skills: ['Python', 'FastAPI'],
            matched_verified_skills: [],
            matched_claimed_only_skills: ['Python', 'FastAPI'],
            missing_skills: [],
            outside_catalog_skills: [
              {
                skill_name: 'Flask',
                matched_text: 'Flask',
                priority: 'required',
                source_section: 'Required Qualifications',
                source_snippet: 'FastAPI or Flask',
              },
              {
                skill_name: 'Terraform',
                matched_text: 'Terraform',
                priority: 'preferred',
                source_section: 'Preferred Qualifications',
                source_snippet: 'Terraform and Kubernetes',
              },
            ],
            alternative_requirements: [
              {
                label: 'FastAPI or Flask',
                options: ['FastAPI', 'Flask'],
                priority: 'required',
                status: 'claimed_only',
                satisfied_by: 'FastAPI',
                has_unmapped_option: true,
                evaluation_limitation: 'Alternative option Flask is outside the 27-skill Twin catalog.',
                source_section: 'Required Qualifications',
                source_snippet: 'FastAPI or Flask',
              },
            ],
            skill_coverage_pct: 30.0,
            tfidf_text_similarity_pct: 21.4,
            overall_compatibility_score: 27.9,
            disclaimer: 'Internal career preparation metric only.',
            preparation_recommendations: [
              'Verify claimed JD skills via AptiCore/Technical Assessments or InterviewLab evaluations.',
            ],
            created_at: '2026-12-16T09:05:00Z',
          },
          {
            id: 'hist-py-v1',
            version_id: 'hist-py-v1',
            version_number: 1,
            score_delta: null,
            job_title: 'Junior Python Developer',
            job_description: PYTHON_HIST_JD,
            has_saved_job_description: true,
            extracted_jd_skills: ['Python'],
            matched_verified_skills: [],
            matched_claimed_only_skills: ['Python'],
            missing_skills: ['FastAPI'],
            skill_coverage_pct: 25.0,
            tfidf_text_similarity_pct: 21.4,
            overall_compatibility_score: 26.0,
            disclaimer: 'Internal career preparation metric only.',
            preparation_recommendations: [],
            created_at: '2026-12-16T09:00:00Z',
          },
        ],
        created_at: '2026-12-16T09:05:00Z',
        last_evaluated_at: '2026-12-16T09:05:00Z',
      },
      {
        id: 'hist-legacy',
        job_title: 'Legacy Systems Engineer',
        job_description: null,
        has_saved_job_description: false,
        extracted_jd_skills: ['SQL'],
        matched_verified_skills: [],
        matched_claimed_only_skills: ['SQL'],
        missing_skills: [],
        skill_coverage_pct: 40.0,
        tfidf_text_similarity_pct: 10.0,
        overall_compatibility_score: 32.5,
        disclaimer: 'Legacy summary.',
        preparation_recommendations: ['Verify SQL via assessments.'],
        created_at: '2026-12-10T09:00:00Z',
      },
    ]);
  });

  it('atomically restores historical title & JD, keeps inputs editable, distinguishes historical vs recalculated, and renders accuracy details', async () => {
    const { unmount } = renderRoleSync();

    const titleInput = (await screen.findByLabelText(/Target Job Title/i)) as HTMLInputElement;
    const jdInput = screen.getByLabelText(/Paste Job Description/i) as HTMLTextAreaElement;

    // 1. Whitespace-only description rejected without calling API
    fireEvent.change(jdInput, { target: { value: '     \n   ' } });
    fireEvent.click(screen.getByRole('button', { name: /Run RoleSync Match/i }));
    expect(
      await screen.findByText(/Paste at least 40 non-whitespace characters/i),
    ).toBeInTheDocument();
    expect(mockAnalyzeRoleSync).not.toHaveBeenCalled();

    // 2. Click "View Comparison" on Junior Python Developer -> restores title, description, scores, alternatives, outside-catalog, without API POST
    const pyHeading = await screen.findByText('Junior Python Developer');
    const pyCard = pyHeading.closest('div.rounded-md') as HTMLElement;
    expect(pyCard).toBeTruthy();
    const { within } = await import('@testing-library/react');
    fireEvent.click(within(pyCard).getByRole('button', { name: /View Comparison/i }));

    expect(titleInput.value).toBe('Junior Python Developer');
    expect(jdInput.value).toBe(PYTHON_HIST_JD);
    expect(screen.getByText(/Saved Historical Comparison/i)).toBeInTheDocument();
    expect(screen.getByText(/Alternative Skill Requirements/i)).toBeInTheDocument();
    expect(screen.getByText(/FastAPI claimed — proficiency not verified/i)).toBeInTheDocument();
    expect(screen.queryByText(/Satisfied via FastAPI \(claimed_only\)/i)).not.toBeInTheDocument();
    expect(screen.getByText(/Additional Job Requirements — Outside Twin Catalog/i)).toBeInTheDocument();
    expect(screen.getByText('FastAPI or Flask')).toBeInTheDocument();
    expect(mockAnalyzeRoleSync).not.toHaveBeenCalled();

    // Expand Evaluation History (2) -> switch to v1 (26%)
    fireEvent.click(within(pyCard).getByRole('button', { name: /Evaluation History \(2\)/i }));
    expect(await within(pyCard).findByText('26%')).toBeInTheDocument();
    fireEvent.click(within(pyCard).getByRole('button', { name: /View v1/i }));
    expect(screen.getByText(/Saved Historical Comparison \(v1\)/i)).toBeInTheDocument();

    // Title & JD remain interactive/editable
    expect(titleInput).not.toBeDisabled();
    fireEvent.change(titleInput, { target: { value: 'Junior Python API Engineer' } });
    expect(titleInput.value).toBe('Junior Python API Engineer');

    // 3. Switch to Cloud & DevOps Engineer -> updates atomically
    const cloudCard = screen.getByText('Cloud & DevOps Engineer').closest('div.rounded-md') as HTMLElement;
    fireEvent.click(within(cloudCard).getByRole('button', { name: /View Comparison/i }));
    expect(titleInput.value).toBe('Cloud & DevOps Engineer');
    expect(jdInput.value).toBe(CLOUD_HIST_JD);

    // 4. Switch to Legacy record lacking JD -> clears JD text & displays historical limitation
    const legacyCard = screen.getByText('Legacy Systems Engineer').closest('div.rounded-md') as HTMLElement;
    fireEvent.click(within(legacyCard).getByRole('button', { name: /View Comparison/i }));
    expect(titleInput.value).toBe('Legacy Systems Engineer');
    expect(jdInput.value).toBe('');
    expect(await screen.findByText(/Historical Data Limitation:/i)).toBeInTheDocument();
    const legacyResultPanel = screen.getByText(/Saved Historical Comparison/i).closest('div.border-t') as HTMLElement;
    expect(
      within(legacyResultPanel).queryByRole('button', { name: /Recalculate with Current Twin/i }),
    ).not.toBeInTheDocument();

    // 5. Switch back to Junior Python Developer, verify browser refresh restores selected result
    const pyCardAgain = screen.getByText('Junior Python Developer').closest('div.rounded-md') as HTMLElement;
    fireEvent.click(within(pyCardAgain).getByRole('button', { name: /View Comparison/i }));
    unmount();
    renderRoleSync();
    expect(await screen.findByText(/Saved Historical Comparison/i)).toBeInTheDocument();
    expect(((await screen.findByLabelText(/Target Job Title/i)) as HTMLInputElement).value).toBe(
      'Junior Python Developer',
    );

    // Delete Comparison requires inline confirmation before invoking API
    mockDeleteRoleSyncComparison.mockResolvedValue({
      deleted: true,
      comparison_id: 'hist-legacy',
      deleted_versions_count: 1,
    });
    const legacyCardDel = (await screen.findByText('Legacy Systems Engineer')).closest(
      'div.rounded-md',
    ) as HTMLElement;
    fireEvent.click(within(legacyCardDel).getByRole('button', { name: /Delete Comparison/i }));
    expect(mockDeleteRoleSyncComparison).not.toHaveBeenCalled();
    fireEvent.click(within(legacyCardDel).getByRole('button', { name: /Confirm Delete/i }));
    await waitFor(() => {
      expect(mockDeleteRoleSyncComparison).toHaveBeenCalledTimes(1);
    });
    expect(mockDeleteRoleSyncComparison.mock.calls[0][0]).toBe('hist-legacy');

    // 6. Click Recalculate with Current Twin -> calls analyzeRoleSync and switches badge to Newly Calculated
    mockAnalyzeRoleSync.mockResolvedValue({
      id: 'recalc-1',
      job_title: 'Junior Python Developer',
      job_description: PYTHON_HIST_JD,
      has_saved_job_description: true,
      extracted_jd_skills: ['Python', 'FastAPI'],
      matched_verified_skills: ['Python'],
      matched_claimed_only_skills: ['FastAPI'],
      missing_skills: [],
      skill_coverage_pct: 70.0,
      tfidf_text_similarity_pct: 25.0,
      overall_compatibility_score: 58.8,
      disclaimer: 'Internal career preparation metric only.',
      preparation_recommendations: ['Verify FastAPI via Technical Assessment.'],
      created_at: '2026-12-17T00:05:00Z',
    });

    const resultPanel = screen.getByText(/Saved Historical Comparison/i).closest('div.border-t') as HTMLElement;
    fireEvent.click(within(resultPanel).getByRole('button', { name: /Recalculate with Current Twin/i }));
    await waitFor(() => {
      expect(mockAnalyzeRoleSync).toHaveBeenCalledTimes(1);
      expect(mockAnalyzeRoleSync.mock.calls[0][0]).toEqual({
        job_title: 'Junior Python Developer',
        job_description: PYTHON_HIST_JD,
      });
    });
    expect(await screen.findByText('Newly Calculated Comparison')).toBeInTheDocument();
  });

  it('renders all 15 extracted requirements across Required, Preferred, Outside Catalog, and Alternative groups', async () => {
    const suppliedJd = `Required Qualifications:
- Knowledge of Python programming and Object-Oriented Programming.
- Experience with FastAPI or Flask.
- Knowledge of SQL and MongoDB.
- Familiarity with Git and REST APIs.
- Understanding of automated software testing using Pytest.

Preferred Qualifications:
- Experience with Docker and Kubernetes.
- Familiarity with Terraform and PostgreSQL.
- Basic knowledge of Java and C#.`;

    mockAnalyzeRoleSync.mockResolvedValue({
      id: 'multi-15-res',
      job_title: 'Backend Engineer',
      job_description: suppliedJd,
      has_saved_job_description: true,
      extracted_jd_skills: [
        'Automated Software Testing',
        'Docker & Containers',
        'FastAPI',
        'Git & Version Control',
        'MongoDB & NoSQL',
        'Object-Oriented Programming',
        'Python',
        'REST API Design',
        'SQL & Relational Databases',
      ],
      matched_verified_skills: [],
      matched_claimed_only_skills: ['Python'],
      missing_skills: [
        'Automated Software Testing',
        'Docker & Containers',
        'FastAPI',
        'Git & Version Control',
        'MongoDB & NoSQL',
        'Object-Oriented Programming',
        'REST API Design',
        'SQL & Relational Databases',
      ],
      required_skills: [
        { skill_name: 'Automated Software Testing', explicit_skill: 'Automated Software Testing', matched_text: 'automated software testing, Pytest', priority: 'required', status: 'missing', is_mapped: true, source_section: 'Required Qualifications', source_snippet: 'Understanding of automated software testing using Pytest.' },
        { skill_name: 'FastAPI', explicit_skill: 'FastAPI', matched_text: 'FastAPI', priority: 'required', status: 'missing', is_mapped: true, source_section: 'Required Qualifications', source_snippet: 'Experience with FastAPI or Flask.' },
        { skill_name: 'Flask', explicit_skill: 'Flask', matched_text: 'Flask', priority: 'required', status: 'outside_catalog', is_mapped: false, source_section: 'Required Qualifications', source_snippet: 'Experience with FastAPI or Flask.' },
        { skill_name: 'Git & Version Control', explicit_skill: 'Git', matched_text: 'Git', priority: 'required', status: 'missing', is_mapped: true, source_section: 'Required Qualifications', source_snippet: 'Familiarity with Git and REST APIs.' },
        { skill_name: 'MongoDB & NoSQL', explicit_skill: 'MongoDB', matched_text: 'MongoDB', priority: 'required', status: 'missing', is_mapped: true, source_section: 'Required Qualifications', source_snippet: 'Knowledge of SQL and MongoDB.' },
        { skill_name: 'Object-Oriented Programming', explicit_skill: 'Object-Oriented Programming', matched_text: 'Object-Oriented Programming', priority: 'required', status: 'missing', is_mapped: true, source_section: 'Required Qualifications', source_snippet: 'Knowledge of Python programming and Object-Oriented Programming.' },
        { skill_name: 'Python', explicit_skill: 'Python', matched_text: 'Python', priority: 'required', status: 'claimed_only', is_mapped: true, source_section: 'Required Qualifications', source_snippet: 'Knowledge of Python programming and Object-Oriented Programming.' },
        { skill_name: 'REST API Design', explicit_skill: 'REST API', matched_text: 'REST APIs', priority: 'required', status: 'missing', is_mapped: true, source_section: 'Required Qualifications', source_snippet: 'Familiarity with Git and REST APIs.' },
        { skill_name: 'SQL & Relational Databases', explicit_skill: 'SQL', matched_text: 'SQL', priority: 'required', status: 'missing', is_mapped: true, source_section: 'Required Qualifications', source_snippet: 'Knowledge of SQL and MongoDB.' },
      ],
      preferred_skills: [
        { skill_name: 'C#', explicit_skill: 'C#', matched_text: 'C#', priority: 'preferred', status: 'outside_catalog', is_mapped: false, source_section: 'Preferred Qualifications', source_snippet: 'Basic knowledge of Java and C#.' },
        { skill_name: 'Docker & Containers', explicit_skill: 'Docker', matched_text: 'Docker', priority: 'preferred', status: 'missing', is_mapped: true, source_section: 'Preferred Qualifications', source_snippet: 'Experience with Docker and Kubernetes.' },
        { skill_name: 'Java', explicit_skill: 'Java', matched_text: 'Java', priority: 'preferred', status: 'outside_catalog', is_mapped: false, source_section: 'Preferred Qualifications', source_snippet: 'Basic knowledge of Java and C#.' },
        { skill_name: 'Kubernetes', explicit_skill: 'Kubernetes', matched_text: 'Kubernetes', priority: 'preferred', status: 'outside_catalog', is_mapped: false, source_section: 'Preferred Qualifications', source_snippet: 'Experience with Docker and Kubernetes.' },
        { skill_name: 'PostgreSQL', explicit_skill: 'PostgreSQL', matched_text: 'PostgreSQL', priority: 'preferred', status: 'outside_catalog', is_mapped: false, source_section: 'Preferred Qualifications', source_snippet: 'Familiarity with Terraform and PostgreSQL.' },
        { skill_name: 'Terraform', explicit_skill: 'Terraform', matched_text: 'Terraform', priority: 'preferred', status: 'outside_catalog', is_mapped: false, source_section: 'Preferred Qualifications', source_snippet: 'Familiarity with Terraform and PostgreSQL.' },
      ],
      unspecified_skills: [],
      outside_catalog_skills: [
        { skill_name: 'C#', matched_text: 'C#', priority: 'preferred', source_section: 'Preferred Qualifications', source_snippet: 'Basic knowledge of Java and C#.' },
        { skill_name: 'Flask', matched_text: 'Flask', priority: 'required', source_section: 'Required Qualifications', source_snippet: 'Experience with FastAPI or Flask.' },
        { skill_name: 'Java', matched_text: 'Java', priority: 'preferred', source_section: 'Preferred Qualifications', source_snippet: 'Basic knowledge of Java and C#.' },
        { skill_name: 'Kubernetes', matched_text: 'Kubernetes', priority: 'preferred', source_section: 'Preferred Qualifications', source_snippet: 'Experience with Docker and Kubernetes.' },
        { skill_name: 'PostgreSQL', matched_text: 'PostgreSQL', priority: 'preferred', source_section: 'Preferred Qualifications', source_snippet: 'Familiarity with Terraform and PostgreSQL.' },
        { skill_name: 'Terraform', matched_text: 'Terraform', priority: 'preferred', source_section: 'Preferred Qualifications', source_snippet: 'Familiarity with Terraform and PostgreSQL.' },
      ],
      alternative_requirements: [
        {
          label: 'FastAPI or Flask',
          options: ['FastAPI', 'Flask'],
          priority: 'required',
          status: 'missing',
          satisfied_by: null,
          has_unmapped_option: true,
          evaluation_limitation: 'Alternative option Flask is outside the 27-skill Twin catalog and cannot be evaluated automatically.',
          source_section: 'Required Qualifications',
          source_snippet: 'Experience with FastAPI or Flask.',
        },
      ],
      requirement_traceability: [],
      skill_coverage_pct: 4.4,
      tfidf_text_similarity_pct: 20.0,
      overall_compatibility_score: 8.3,
      disclaimer: 'Internal career preparation metric only.',
      preparation_recommendations: ['Verify Python via AptiCore/Technical Assessments.'],
      created_at: '2026-12-17T00:18:00Z',
    });

    renderRoleSync();
    const titleInput = (await screen.findByLabelText(/Target Job Title/i)) as HTMLInputElement;
    const jdInput = screen.getByLabelText(/Paste Job Description/i) as HTMLTextAreaElement;

    fireEvent.change(titleInput, { target: { value: 'Backend Engineer' } });
    fireEvent.change(jdInput, { target: { value: suppliedJd } });
    fireEvent.click(screen.getByRole('button', { name: /Run RoleSync Match/i }));

    expect(await screen.findByText('Required (9)')).toBeInTheDocument();
    expect(screen.getByText('Preferred / Nice-to-Have (6)')).toBeInTheDocument();
    expect(screen.getByText('Unspecified Priority (0)')).toBeInTheDocument();
    expect(screen.getByText('FastAPI or Flask')).toBeInTheDocument();
    expect(screen.getByText('Additional Job Requirements — Outside Twin Catalog (6)')).toBeInTheDocument();
    for (const label of [
      'Object-Oriented Programming',
      'Flask',
      'MongoDB',
      'REST APIs',
      'automated software testing, Pytest',
      'Kubernetes',
      'PostgreSQL',
      'C#',
      'Terraform',
      'Java',
      'Docker',
    ]) {
      expect(screen.getByText(label)).toBeInTheDocument();
    }
  });
});
