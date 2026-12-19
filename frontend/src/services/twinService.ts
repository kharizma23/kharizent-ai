import { apiClient } from '@/services/apiClient';
import { authHeader } from '@/services/authService';
import type {
  AssessmentQuestion,
  AssessmentSubmissionResponse,
  CodingProblem,
  CompetencySnapshot,
  CopilotReply,
  FutureLabResponse,
  GrowthPulseResponse,
  InterviewSession,
  LiveTwinResponse,
  ManualEvidenceSource,
  PathForgeRoadmap,
  ResumeAnalysisResult,
  RoleSyncResult,
  SkillEvidenceRecord,
} from '@/types/modules';

export async function fetchMyTwin(targetRole?: string): Promise<LiveTwinResponse> {
  const { data } = await apiClient.get<LiveTwinResponse>('/twin/me', {
    headers: authHeader(),
    params: targetRole ? { target_role: targetRole } : undefined,
  });
  return data;
}

export async function fetchTwinHistory(): Promise<CompetencySnapshot[]> {
  const { data } = await apiClient.get<CompetencySnapshot[]>('/twin/history', {
    headers: authHeader(),
  });
  return data;
}

export interface CareerRoleCatalogItem {
  slug: string;
  title: string;
  category: string;
  summary: string;
  responsibilities?: string[];
  requirements?: Array<{ skill_id: string; required_level: number; importance: number }>;
}

export interface SkillCatalogItem {
  id: string;
  name: string;
  category: string;
  aliases: string[];
  prerequisites: string[];
}

export interface InstitutionCatalogItem {
  id: string;
  name: string;
  abbreviation: string;
  city: string;
  district: string;
  state: string;
  country: string;
  institution_type: string;
}

export interface InstitutionSearchResponse {
  items: InstitutionCatalogItem[];
  total: number;
  offset: number;
  limit: number;
  has_more: boolean;
  provenance: {
    source: string;
    coverage: string;
    updated_at: string;
  };
}

export interface QualificationsCatalogResponse {
  countries: string[];
  academic_statuses: string[];
  degrees: Array<{
    id: string;
    label: string;
    category: string;
    specializations: string[];
  }>;
}

export async function fetchCareerCatalog(): Promise<{
  roles: CareerRoleCatalogItem[];
}> {
  const { data } = await apiClient.get('/twin/catalog/roles');
  return data;
}

export async function fetchSkillCatalog(): Promise<{
  skills: SkillCatalogItem[];
  count: number;
}> {
  const { data } = await apiClient.get('/twin/catalog/skills');
  return data;
}

export async function searchInstitutions(params: {
  q?: string;
  country?: string;
  limit?: number;
  offset?: number;
}): Promise<InstitutionSearchResponse> {
  const { data } = await apiClient.get<InstitutionSearchResponse>('/twin/catalog/institutions', {
    params,
  });
  return data;
}

export async function fetchQualifications(): Promise<QualificationsCatalogResponse> {
  const { data } = await apiClient.get<QualificationsCatalogResponse>(
    '/twin/catalog/qualifications',
  );
  return data;
}

export async function fetchMyEvidence(): Promise<SkillEvidenceRecord[]> {
  const { data } = await apiClient.get<SkillEvidenceRecord[]>('/twin/evidence', {
    headers: authHeader(),
  });
  return data;
}

export async function addMyEvidence(payload: {
  skill_name: string;
  proficiency_score?: number;
  evidence_source: ManualEvidenceSource;
  artifact_title: string;
  artifact_url?: string;
  description?: string;
  issuing_organization?: string;
  notes?: string;
}): Promise<SkillEvidenceRecord> {
  const { data } = await apiClient.post<SkillEvidenceRecord>('/twin/evidence', payload, {
    headers: authHeader(),
  });
  return data;
}

export async function deleteMyEvidence(evidenceId: string): Promise<void> {
  await apiClient.delete(`/twin/evidence/${evidenceId}`, { headers: authHeader() });
}

export async function runFutureLab(payload: {
  target_role_slug: string;
  hypothetical_skills: Record<string, number>;
}): Promise<FutureLabResponse> {
  const { data } = await apiClient.post<FutureLabResponse>('/twin/futurelab/simulate', payload, {
    headers: authHeader(),
  });
  return data;
}

export async function compareFutureLabDecisions(payload: {
  target_role_slug: string;
  scenarios: import('@/types/modules').DecisionScenarioInput[];
}): Promise<import('@/types/modules').CareerDecisionCompareResponse> {
  const { data } = await apiClient.post('/twin/futurelab/compare', payload, {
    headers: authHeader(),
  });
  return data;
}

export async function uploadResume(formData: FormData): Promise<{
  resume_id: string;
  synced_resume_claims_count: number;
  analysis: ResumeAnalysisResult;
}> {
  const { data } = await apiClient.post('/resumelens/upload', formData, {
    headers: {
      ...authHeader(),
      'Content-Type': 'multipart/form-data',
    },
    timeout: 25000,
  });
  return data;
}

export async function retryResumeAiSuggestions(resumeId: string): Promise<{
  resume_id: string;
  ai_status: string;
  ai_message: string | null;
  ai_advice: ResumeAnalysisResult['ai_advice'];
  analysis: ResumeAnalysisResult;
}> {
  const { data } = await apiClient.post(
    `/resumelens/${resumeId}/ai-suggestions`,
    {},
    {
      headers: authHeader(),
      timeout: 25000,
    },
  );
  return data;
}

export async function confirmResumeProofVaultSync(
  resumeId: string,
  selectedSkillIds: string[],
): Promise<{
  resume_id: string;
  synced_resume_claims_count: number;
  synced_skill_ids: string[];
  analysis: ResumeAnalysisResult;
}> {
  const { data } = await apiClient.post(
    `/resumelens/${resumeId}/sync-proofvault`,
    { selected_skill_ids: selectedSkillIds },
    { headers: authHeader() },
  );
  return data;
}

export async function fetchClaimRetractionPreview(resumeId?: string): Promise<
  import('@/types/modules').ClaimAuditPreviewResponse
> {
  const { data } = await apiClient.get('/resumelens/retract-preview', {
    headers: authHeader(),
    params: resumeId ? { resume_id: resumeId } : undefined,
  });
  return data;
}

export async function retractResumeClaims(payload: {
  resume_id?: string;
  skill_ids?: string[];
  evidence_ids?: string[];
}): Promise<import('@/types/modules').ClaimRetractionResult> {
  const { data } = await apiClient.post('/resumelens/retract-claims', payload, {
    headers: authHeader(),
  });
  return data;
}

export async function fetchResumeHistory(): Promise<
  Array<{ id: string; filename: string; analysis: ResumeAnalysisResult; created_at: string }>
> {
  const { data } = await apiClient.get('/resumelens/history', { headers: authHeader() });
  return data;
}

export async function deleteResumeRecord(resumeId: string): Promise<void> {
  await apiClient.delete(`/resumelens/${resumeId}`, { headers: authHeader() });
}

export async function fetchRoleSyncHistory(): Promise<RoleSyncResult[]> {
  const { data } = await apiClient.get<RoleSyncResult[]>('/rolesync/history', {
    headers: authHeader(),
  });
  return data;
}

export async function analyzeRoleSync(payload: {
  job_title: string;
  job_description: string;
}): Promise<RoleSyncResult> {
  const { data } = await apiClient.post<RoleSyncResult>('/rolesync/analyze', payload, {
    headers: authHeader(),
  });
  return data;
}

export async function deleteRoleSyncComparison(comparisonId: string): Promise<{
  deleted: boolean;
  comparison_id?: string;
  deleted_versions_count: number;
}> {
  const { data } = await apiClient.delete(`/rolesync/comparisons/${comparisonId}`, {
    headers: authHeader(),
  });
  return data;
}

export async function fetchPathForgeRoadmap(targetRole?: string): Promise<PathForgeRoadmap> {
  const { data } = await apiClient.get<PathForgeRoadmap>('/pathforge/roadmap', {
    headers: authHeader(),
    params: targetRole ? { target_role: targetRole } : undefined,
  });
  return data;
}

export async function fetchAssessmentBank(
  track: 'apticore' | 'technical',
): Promise<{ track: string; count: number; questions: AssessmentQuestion[] }> {
  const { data } = await apiClient.get('/assessments/bank', { params: { track } });
  return data;
}

export async function submitAssessmentAttempt(payload: {
  track: 'apticore' | 'technical';
  answers: Record<string, number>;
  duration_seconds: number;
}): Promise<AssessmentSubmissionResponse> {
  const { data } = await apiClient.post<AssessmentSubmissionResponse>(
    '/assessments/submit',
    payload,
    { headers: authHeader() },
  );
  return data;
}

export async function fetchAssessmentHistory(): Promise<
  Array<{
    id: string;
    track: string;
    accuracy_pct: number;
    correct_count: number;
    total_questions: number;
    created_at: string;
  }>
> {
  const { data } = await apiClient.get('/assessments/history', { headers: authHeader() });
  return data;
}

export async function fetchCodeArenaProblems(params?: {
  q?: string;
  difficulty?: string;
  topic?: string;
  skill_id?: string;
  status?: string;
  bookmarked_only?: boolean;
  sort?: 'recommended' | 'title_asc' | 'difficulty_asc' | 'difficulty_desc' | 'topic' | 'recent';
  page?: number;
  page_size?: number;
}): Promise<import('@/types/modules').CodeArenaCatalogResponse> {
  const { data } = await apiClient.get('/codearena/problems', {
    headers: authHeader(),
    params,
  });
  return data;
}

export async function fetchCodeArenaProblemDetail(problemId: string): Promise<{
  execution_enabled: boolean;
  execution_limitation_notice: string;
  problem: CodingProblem;
}> {
  const { data } = await apiClient.get(`/codearena/problems/${problemId}`, {
    headers: authHeader(),
  });
  return data;
}

export async function fetchCodeArenaProgress(): Promise<
  import('@/types/modules').CodeArenaProgressSummary
> {
  const { data } = await apiClient.get('/codearena/progress', {
    headers: authHeader(),
  });
  return data;
}

export async function fetchCodeArenaRecommendations(limit = 6): Promise<{
  recommendations: import('@/types/modules').CodeArenaRecommendation[];
  non_coding_gap_suggestions?: import('@/types/modules').CodeArenaNonCodingGapSuggestion[];
  execution_enabled: boolean;
}> {
  const { data } = await apiClient.get('/codearena/recommendations', {
    headers: authHeader(),
    params: { limit },
  });
  return data;
}

export async function updateCodeArenaProgress(
  problemId: string,
  payload: {
    draft_code?: string;
    bookmarked?: boolean;
    status?: 'unattempted' | 'attempted' | 'self_completed';
    hints_revealed?: number;
    viewed_solution?: boolean;
    notes?: string;
    increment_revision?: boolean;
    action_label?: string;
  },
): Promise<{
  saved: boolean;
  status_preserved?: boolean;
  grants_verified_competency: boolean;
  progress: import('@/types/modules').CodeArenaUserProgress & {
    problem_id?: string;
    problem_title?: string;
  };
}> {
  const { data } = await apiClient.put(`/codearena/problems/${problemId}/progress`, payload, {
    headers: authHeader(),
  });
  return data;
}

export async function startInterviewSession(payload: {
  interview_type: 'technical' | 'behavioral' | 'hr';
  target_role_slug: string;
}): Promise<InterviewSession> {
  const { data } = await apiClient.post<InterviewSession>('/interviews/start', payload, {
    headers: authHeader(),
  });
  return data;
}

export async function submitInterviewAnswer(
  sessionId: string,
  payload: { question_index: number; answer_text: string },
) {
  const { data } = await apiClient.post(`/interviews/${sessionId}/answer`, payload, {
    headers: authHeader(),
    timeout: 25000,
  });
  return data;
}

export async function fetchInterviewHistory(): Promise<InterviewSession[]> {
  const { data } = await apiClient.get<InterviewSession[]>('/interviews/history', {
    headers: authHeader(),
  });
  return data;
}

export async function fetchGrowthPulse(): Promise<GrowthPulseResponse> {
  const { data } = await apiClient.get<GrowthPulseResponse>('/intelligence/growthpulse', {
    headers: authHeader(),
  });
  return data;
}

export async function fetchCopilotHistory(sessionId?: string): Promise<{
  messages: import('@/types/modules').CopilotHistoryItem[];
  count: number;
}> {
  const { data } = await apiClient.get('/intelligence/copilot/history', {
    headers: authHeader(),
    params: sessionId ? { session_id: sessionId } : undefined,
  });
  return data;
}

export async function clearCopilotHistory(sessionId?: string): Promise<{
  cleared: boolean;
  deleted_count: number;
}> {
  const { data } = await apiClient.delete('/intelligence/copilot/history', {
    headers: authHeader(),
    params: sessionId ? { session_id: sessionId } : undefined,
  });
  return data;
}

export async function askCareerCopilot(
  question: string,
  sessionId = 'default',
): Promise<CopilotReply> {
  const { data } = await apiClient.post<CopilotReply>(
    '/intelligence/copilot',
    { question, session_id: sessionId },
    { headers: authHeader(), timeout: 25000 },
  );
  return data;
}

export async function downloadTwinReportMarkdown(): Promise<string> {
  const { data } = await apiClient.get<string>('/intelligence/report', {
    headers: authHeader(),
    responseType: 'text',
  });
  return data;
}

export async function downloadTwinReportPdf(): Promise<Blob> {
  const { data } = await apiClient.get<Blob>('/intelligence/report/pdf', {
    headers: authHeader(),
    responseType: 'blob',
    timeout: 20000,
  });
  return data;
}
