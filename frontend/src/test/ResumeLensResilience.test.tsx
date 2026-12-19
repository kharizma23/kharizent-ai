import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AxiosError, AxiosHeaders } from 'axios';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { parseApiError } from '@/lib/apiErrors';
import { ResumeAndRoleSyncPage } from '@/pages/ResumeAndRoleSyncPage';

const mockUploadResume = vi.fn();
const mockRetryResumeAiSuggestions = vi.fn();
const mockConfirmSync = vi.fn();
const mockFetchClaimRetractionPreview = vi.fn();
const mockRetractClaims = vi.fn();
const mockFetchResumeHistory = vi.fn();
const mockFetchRoleSyncHistory = vi.fn();

vi.mock('@/services/twinService', () => ({
  uploadResume: (...args: unknown[]) => mockUploadResume(...args),
  retryResumeAiSuggestions: (...args: unknown[]) => mockRetryResumeAiSuggestions(...args),
  confirmResumeProofVaultSync: (...args: unknown[]) => mockConfirmSync(...args),
  fetchClaimRetractionPreview: (...args: unknown[]) => mockFetchClaimRetractionPreview(...args),
  retractResumeClaims: (...args: unknown[]) => mockRetractClaims(...args),
  fetchResumeHistory: () => mockFetchResumeHistory(),
  fetchRoleSyncHistory: () => mockFetchRoleSyncHistory(),
  deleteResumeRecord: vi.fn(),
  analyzeRoleSync: vi.fn(),
  deleteRoleSyncComparison: vi.fn(),
}));

function renderResumeLens() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/career-prep']}>
        <Routes>
          <Route path="/career-prep" element={<ResumeAndRoleSyncPage />} />
          <Route path="/twin-core" element={<div>ProofVault Destination</div>} />
          <Route path="/my-twin" element={<div>My Career Twin Destination</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('ResumeLens Accuracy, Review Sync & Gemini Graceful Degradation', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockFetchResumeHistory.mockResolvedValue([]);
    mockFetchRoleSyncHistory.mockResolvedValue([]);
  });

  it('displays separate explicit vs mapped skills, traceability, review sync, and non-duplicating AI retry', async () => {
    const coreAnalysis = {
      id: 'res-123',
      filename: 'resume.pdf',
      word_count: 240,
      detected_sections: ['education', 'skills', 'projects'],
      missing_sections: ['experience'],
      extracted_skills: [
        {
          skill_id: 'python',
          skill_name: 'Python',
          matched_text: 'Python',
          normalized_skill_id: 'python',
          normalized_skill_name: 'Python',
          is_mapped_to_twin: true,
          category: 'Programming',
          match_type: 'exact',
          evidence_status: 'Resume-mentioned (Unverified)',
          source_section: 'Skills',
          page_number: 1,
          source_snippet: 'Skills: Python, Fast API, C#',
        },
        {
          skill_id: 'c#',
          skill_name: 'C#',
          matched_text: 'C#',
          normalized_skill_id: null,
          normalized_skill_name: null,
          is_mapped_to_twin: false,
          category: 'Programming',
          match_type: 'unmapped_explicit',
          evidence_status: 'Extracted Skill (Outside Twin Catalog)',
          source_section: 'Skills',
          page_number: 1,
          source_snippet: 'Skills: Python, Fast API, C#',
        },
      ],
      mapped_competencies: [
        {
          skill_id: 'python',
          skill_name: 'Python',
          category: 'Programming',
          match_type: 'exact',
          evidence_status: 'Resume-mentioned (Unverified)',
          matched_terms: ['Python'],
          source_sections: ['Skills'],
          page_numbers: [1],
          sources: [],
        },
      ],
      inferred_associations: ['MongoDB is categorized under Databases without inferring Cloud Fundamentals.'],
      synced_to_proofvault: false,
      synced_skill_ids: [],
      action_verbs_found: ['engineered'],
      quantified_metrics_count: 1,
      internal_quality_estimate: 68.5,
      quality_breakdown: {
        section_completeness: {
          score: 24,
          max_score: 40,
          detected_sections: ['education', 'skills', 'projects'],
          missing_sections: ['experience'],
          rule: 'Sections detected',
        },
        skill_density: {
          score: 5,
          max_score: 25,
          total_extracted_count: 2,
          mapped_competency_count: 1,
          unmapped_skill_count: 1,
          rule: '2.5 pts per skill',
        },
        action_verbs: { score: 4, max_score: 20, verbs_found: ['engineered'], rule: '4 pts per verb' },
        quantified_outcomes: { score: 5, max_score: 15, metrics_count: 1, rule: '5 pts per metric' },
        disclaimer: 'Internal rule-based rubric only — NOT an externally validated ATS score.',
      },
      score_disclaimer: 'Internal clarity estimate.',
      suggestions: ['Add clear headings for missing resume sections: experience.'],
      ai_status: 'unavailable',
      ai_message:
        'Your analysis is complete. AI-powered suggestions are temporarily unavailable. Please try again later.',
      ai_advice: null,
      created_at: '2026-12-16T12:00:00Z',
    };

    mockUploadResume.mockResolvedValue({
      resume_id: 'res-123',
      synced_resume_claims_count: 0,
      analysis: coreAnalysis,
    });

    mockConfirmSync.mockResolvedValue({
      resume_id: 'res-123',
      synced_resume_claims_count: 1,
      synced_skill_ids: ['python'],
      analysis: { ...coreAnalysis, synced_to_proofvault: true, synced_skill_ids: ['python'] },
    });

    mockRetryResumeAiSuggestions.mockResolvedValue({
      resume_id: 'res-123',
      ai_status: 'generated',
      ai_message: null,
      ai_advice: {
        summary_feedback: 'Clean technical summary.',
        bullet_improvements: ['Add benchmark timing to REST endpoint bullet.'],
        role_positioning_tip: 'Lead with Python backend deliverables.',
      },
      analysis: {
        ...coreAnalysis,
        ai_status: 'generated',
        ai_message: null,
        ai_advice: {
          summary_feedback: 'Clean technical summary.',
          bullet_improvements: ['Add benchmark timing to REST endpoint bullet.'],
          role_positioning_tip: 'Lead with Python backend deliverables.',
        },
      },
    });

    const { container } = renderResumeLens();

    const fileInput = container.querySelector('input[type="file"]') as HTMLInputElement;
    const pdfFile = new File(['%PDF-1.4 dummy'], 'resume.pdf', { type: 'application/pdf' });
    fireEvent.change(fileInput, { target: { files: [pdfFile] } });

    const aiCheckbox = screen.getByRole('checkbox', {
      name: /Request optional Gemini phrasing suggestions/i,
    });
    fireEvent.click(aiCheckbox);

    fireEvent.click(screen.getByRole('button', { name: /Analyze Resume/i }));

    expect(
      await screen.findByText(
        /Your analysis is complete\. AI-powered suggestions are temporarily unavailable\. Please try again later\./i,
      ),
    ).toBeInTheDocument();
    expect(screen.getByText(/A\. Skills Explicitly Mentioned in Resume/i)).toBeInTheDocument();
    expect(screen.getByText(/B\. Mapped Career Twin Competencies/i)).toBeInTheDocument();
    expect(screen.getByText(/C# \(Outside Catalog\)/i)).toBeInTheDocument();

    // Open expandable Score Breakdown & Evidence Traceability
    fireEvent.click(screen.getByRole('button', { name: /Score Breakdown/i }));
    expect(screen.getByText(/Not an External ATS Score/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Show Evidence Traceability/i }));
    expect(screen.getAllByText(/Skills: Python, Fast API, C#/i).length).toBeGreaterThan(0);

    // User confirms ProofVault sync (returns newly added & already synced split)
    mockConfirmSync.mockResolvedValue({
      resume_id: 'res-123',
      synced_resume_claims_count: 1,
      synced_skill_ids: ['python'],
      analysis: { ...coreAnalysis, synced_to_proofvault: true, synced_skill_ids: ['python'] },
    });

    fireEvent.click(screen.getByRole('button', { name: /Confirm & Sync/i }));
    await waitFor(() => {
      expect(mockConfirmSync).toHaveBeenCalledWith('res-123', ['python']);
    });

    expect(
      await screen.findByText(/ProofVault synchronized: 1 competency newly added as unverified resume claims\./i),
    ).toBeInTheDocument();
    expect(screen.getByText(/Newly Added: 1/i)).toBeInTheDocument();
    expect(screen.getByText(/Already Synced: 0/i)).toBeInTheDocument();

    // Repeated sync is prevented until a new unsynced skill is selected
    const syncedBtn = screen.getByRole('button', { name: /Selected Competencies Synced/i });
    expect(syncedBtn).toBeDisabled();
    expect(mockConfirmSync).toHaveBeenCalledTimes(1);

    // Existing traceability & analysis results remain visible on screen
    expect(screen.getAllByText(/Skills: Python, Fast API, C#/i).length).toBeGreaterThan(0);

    // Navigation buttons exist and route accurately
    expect(screen.getByRole('button', { name: /View ProofVault/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /View My Career Twin/i })).toBeInTheDocument();

    // Retry ONLY AI suggestions without calling uploadResume again
    fireEvent.click(screen.getByRole('button', { name: /Retry AI Suggestions/i }));
    await waitFor(() => {
      expect(mockRetryResumeAiSuggestions).toHaveBeenCalledWith('res-123', expect.anything());
    });
    expect(mockUploadResume).toHaveBeenCalledTimes(1);
    expect(await screen.findByText(/Clean technical summary\./i)).toBeInTheDocument();

    // Preview & selectively confirm retraction of unsupported legacy claims
    mockFetchClaimRetractionPreview.mockResolvedValue({
      user_id: 'u-1',
      summary: {
        total_resume_claims_inspected: 2,
        proposed_retraction_count: 1,
        preserved_valid_count: 1,
        manual_review_count: 0,
      },
      unaffected_records: {
        verified_assessment_project_interview_count: 1,
        manual_self_reported_evidence_count: 0,
        profile_self_reported_skills_count: 1,
        uploaded_resumes_count: 1,
        historical_snapshots_count: 2,
      },
      before_metrics: {
        target_role_slug: 'python-developer',
        target_role_title: 'Python Developer',
        readiness_index: null,
        role_compatibility_score: 12.0,
        verified_skills_count: 0,
        claimed_skills_count: 2,
        resume_mentioned_count: 2,
        gap_count: 6,
      },
      projected_after_metrics: {
        target_role_slug: 'python-developer',
        target_role_title: 'Python Developer',
        readiness_index: null,
        role_compatibility_score: 12.0,
        verified_skills_count: 0,
        claimed_skills_count: 1,
        resume_mentioned_count: 1,
        gap_count: 6,
      },
      claims: [
        {
          evidence_id: 'ev-bad',
          skill_id: 'communication',
          skill_name: 'Technical Communication & Analysis',
          evidence_source: 'Resume-mentioned',
          artifact_title: 'Resume upload: resume.pdf',
          source_available: true,
          status: 'proposed_retraction',
          recommended_selected: true,
          reason: "Triggered by 'Electronics and Communication'; not an explicit skill.",
          corrected_matched_terms: [],
          is_suspected_legacy: true,
        },
        {
          evidence_id: 'ev-ok',
          skill_id: 'python',
          skill_name: 'Python',
          evidence_source: 'Resume-mentioned',
          artifact_title: 'Resume upload: resume.pdf',
          source_available: true,
          status: 'preserved_valid',
          recommended_selected: false,
          reason: 'Validated in Skills.',
          corrected_matched_terms: ['Python'],
          is_suspected_legacy: false,
        },
      ],
    });
    mockRetractClaims.mockResolvedValue({
      retracted_count: 1,
      retracted_evidence_ids: ['ev-bad'],
      retracted_skill_ids: ['communication'],
      preserved_verified_count: 1,
      preserved_resume_count: 1,
    });

    fireEvent.click(screen.getByRole('button', { name: /Review & Retract Unsupported Claims/i }));
    expect(await screen.findByText(/Claim Cleanup Preview/i)).toBeInTheDocument();
    expect(screen.getByText(/Triggered by 'Electronics and Communication'/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Confirm Retraction of Selected \(1\)/i }));
    await waitFor(() => {
      expect(mockRetractClaims).toHaveBeenCalledWith({ evidence_ids: ['ev-bad'] });
    });
    expect(
      await screen.findByText(/Retracted 1 selected Resume-mentioned claim \(1 verified record and 1 valid resume claim preserved\)/i),
    ).toBeInTheDocument();

    // Test View ProofVault navigation route
    fireEvent.click(screen.getByRole('button', { name: /View ProofVault/i }));
    expect(await screen.findByText('ProofVault Destination')).toBeInTheDocument();
  });

  it('distinguishes Axios request timeouts from MongoDB 503 unavailability', () => {
    const timeoutErr = new AxiosError(
      'timeout of 25000ms exceeded',
      'ECONNABORTED',
      { headers: new AxiosHeaders() },
    );
    const parsedTimeout = parseApiError(timeoutErr);
    expect(parsedTimeout.isDatabaseUnavailable).toBe(false);
    expect(parsedTimeout.isRetryable).toBe(true);

    const mongo503Err = new AxiosError('Service Unavailable', 'ERR_BAD_RESPONSE', undefined, undefined, {
      status: 503,
      statusText: 'Service Unavailable',
      headers: {},
      config: { headers: new AxiosHeaders() },
      data: { error: 'database_unavailable', detail: 'MongoDB unreachable', retryable: true },
    });
    const parsedDb = parseApiError(mongo503Err);
    expect(parsedDb.isDatabaseUnavailable).toBe(true);
    expect(parsedDb.isRetryable).toBe(true);
  });
});
