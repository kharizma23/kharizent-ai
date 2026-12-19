import { useEffect, useMemo, useState, type FormEvent } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertCircle,
  ArrowRight,
  Briefcase,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  FileUp,
  History,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { parseApiError } from '@/lib/apiErrors';
import {
  analyzeRoleSync,
  confirmResumeProofVaultSync,
  deleteResumeRecord,
  deleteRoleSyncComparison,
  fetchClaimRetractionPreview,
  fetchResumeHistory,
  fetchRoleSyncHistory,
  retractResumeClaims,
  retryResumeAiSuggestions,
  uploadResume,
} from '@/services/twinService';
import type {
  ClaimAuditPreviewResponse,
  ResumeAnalysisResult,
  ResumeMappedCompetency,
  RoleSyncResult,
} from '@/types/modules';

export function ResumeAndRoleSyncPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab = searchParams.get('tab') === 'rolesync' ? 'rolesync' : 'resumelens';
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [useAiSuggestions, setUseAiSuggestions] = useState(false);
  const [resumeError, setResumeError] = useState<string | null>(null);
  const [aiRetryError, setAiRetryError] = useState<string | null>(null);
  const [syncSummary, setSyncSummary] = useState<{
    resumeId: string;
    newlyAddedCount: number;
    alreadySyncedCount: number;
    totalSyncedCount: number;
  } | null>(null);
  const [syncError, setSyncError] = useState<string | null>(null);
  const [retractMessage, setRetractMessage] = useState<string | null>(null);
  const [retractPreview, setRetractPreview] = useState<ClaimAuditPreviewResponse | null>(null);
  const [selectedRetractIds, setSelectedRetractIds] = useState<string[]>([]);
  const [showTraceability, setShowTraceability] = useState(false);
  const [showQualityBreakdown, setShowQualityBreakdown] = useState(false);
  const [selectedSkillIds, setSelectedSkillIds] = useState<string[]>([]);
  const [latestResume, setLatestResume] = useState<ResumeAnalysisResult | null>(null);

  const [jobTitle, setJobTitle] = useState(
    () => window.sessionStorage.getItem('kharizent_jd_title') || 'Backend Software Engineer',
  );
  const [jdText, setJdText] = useState(
    () => window.sessionStorage.getItem('kharizent_jd_text') || '',
  );
  const [jdResult, setJdResult] = useState<RoleSyncResult | null>(() => {
    try {
      const raw = window.sessionStorage.getItem('kharizent_rolesync_active_result');
      return raw ? (JSON.parse(raw) as RoleSyncResult) : null;
    } catch {
      return null;
    }
  });
  const [isHistoricalResult, setIsHistoricalResult] = useState<boolean>(
    () => window.sessionStorage.getItem('kharizent_rolesync_is_historical') === 'true',
  );
  const [showJdBreakdown, setShowJdBreakdown] = useState(false);
  const [showJdTraceability, setShowJdTraceability] = useState(false);
  const [jdError, setJdError] = useState<string | null>(null);
  const [jdRetryable, setJdRetryable] = useState(false);
  const [roleSyncNotice, setRoleSyncNotice] = useState<string | null>(null);
  const [expandedHistoryIds, setExpandedHistoryIds] = useState<Record<string, boolean>>({});
  const [confirmDeleteComparisonId, setConfirmDeleteComparisonId] = useState<string | null>(null);

  useEffect(() => {
    window.sessionStorage.setItem('kharizent_jd_title', jobTitle);
    window.sessionStorage.setItem('kharizent_jd_text', jdText);
  }, [jobTitle, jdText]);

  useEffect(() => {
    try {
      if (jdResult) {
        window.sessionStorage.setItem('kharizent_rolesync_active_result', JSON.stringify(jdResult));
        window.sessionStorage.setItem(
          'kharizent_rolesync_is_historical',
          String(isHistoricalResult),
        );
      }
    } catch {
      // Ignore storage quota issues
    }
  }, [jdResult, isHistoricalResult]);

  const historyQuery = useQuery({
    queryKey: ['resume-history'],
    queryFn: fetchResumeHistory,
  });

  const roleSyncHistoryQuery = useQuery({
    queryKey: ['rolesync-history'],
    queryFn: fetchRoleSyncHistory,
  });

  const deleteMutation = useMutation({
    mutationFn: deleteResumeRecord,
    onSuccess: () => {
      setLatestResume(null);
      setSyncSummary(null);
      void queryClient.invalidateQueries({ queryKey: ['resume-history'] });
      void queryClient.invalidateQueries({ queryKey: ['my-dashboard-state'] });
    },
  });

  const uploadMutation = useMutation({
    mutationFn: uploadResume,
    onSuccess: (res) => {
      setLatestResume(res.analysis);
      setResumeError(null);
      setAiRetryError(null);
      setSyncSummary(null);
      setSyncError(null);
      setRetractMessage(null);
      void queryClient.invalidateQueries({ queryKey: ['resume-history'] });
      void queryClient.invalidateQueries({ queryKey: ['my-live-twin'] });
      void queryClient.invalidateQueries({ queryKey: ['my-evidence'] });
    },
    onError: (err) => {
      setResumeError(parseApiError(err, 'Resume analysis failed.').message);
    },
  });

  const syncProofVaultMutation = useMutation({
    mutationFn: (vars: { resumeId: string; skillIds: string[] }) =>
      confirmResumeProofVaultSync(vars.resumeId, vars.skillIds),
    onSuccess: (res, vars) => {
      const newlyAddedCount = res.synced_resume_claims_count;
      const alreadySyncedCount = Math.max(0, vars.skillIds.length - newlyAddedCount);
      setLatestResume(res.analysis);
      setSyncError(null);
      setSyncSummary({
        resumeId: res.resume_id,
        newlyAddedCount,
        alreadySyncedCount,
        totalSyncedCount: res.synced_skill_ids.length,
      });
      void queryClient.invalidateQueries({ queryKey: ['resume-history'] });
      void queryClient.invalidateQueries({ queryKey: ['my-live-twin'] });
      void queryClient.invalidateQueries({ queryKey: ['my-evidence'] });
      void queryClient.invalidateQueries({ queryKey: ['my-dashboard-state'] });
    },
    onError: (err) => {
      setSyncError(parseApiError(err, 'Could not sync confirmed skills to ProofVault.').message);
    },
  });

  const previewRetractMutation = useMutation({
    mutationFn: (resumeId: string) => fetchClaimRetractionPreview(resumeId),
    onSuccess: (preview) => {
      setSyncError(null);
      setRetractPreview(preview);
      setSelectedRetractIds(
        preview.claims.filter((c) => c.recommended_selected).map((c) => c.evidence_id),
      );
    },
    onError: (err) => {
      setSyncError(parseApiError(err, 'Could not load claim audit preview.').message);
    },
  });

  const retractClaimsMutation = useMutation({
    mutationFn: (evidenceIds: string[]) => retractResumeClaims({ evidence_ids: evidenceIds }),
    onSuccess: (res) => {
      setRetractPreview(null);
      setSelectedRetractIds([]);
      setRetractMessage(
        res.retracted_count > 0
          ? `Retracted ${res.retracted_count} selected Resume-mentioned ${res.retracted_count === 1 ? 'claim' : 'claims'} (${res.preserved_verified_count} verified ${res.preserved_verified_count === 1 ? 'record' : 'records'} and ${res.preserved_resume_count} valid resume ${res.preserved_resume_count === 1 ? 'claim' : 'claims'} preserved). Career Digital Twin and dashboard metrics have been recalculated.`
          : 'No claims were retracted. All existing ProofVault records remain unchanged.',
      );
      void queryClient.invalidateQueries({ queryKey: ['my-live-twin'] });
      void queryClient.invalidateQueries({ queryKey: ['my-twin-history'] });
      void queryClient.invalidateQueries({ queryKey: ['my-evidence'] });
      void queryClient.invalidateQueries({ queryKey: ['my-dashboard-state'] });
      void queryClient.invalidateQueries({ queryKey: ['pathforge-roadmap'] });
      void queryClient.invalidateQueries({ queryKey: ['growthpulse'] });
      void queryClient.invalidateQueries({ queryKey: ['resume-history'] });
      void queryClient.invalidateQueries({ queryKey: ['rolesync-history'] });
    },
    onError: (err) => {
      setSyncError(parseApiError(err, 'Could not retract selected claims.').message);
    },
  });

  const retryAiMutation = useMutation({
    mutationFn: retryResumeAiSuggestions,
    onSuccess: (res) => {
      setLatestResume(res.analysis);
      setAiRetryError(null);
      void queryClient.invalidateQueries({ queryKey: ['resume-history'] });
    },
    onError: (err) => {
      setAiRetryError(
        parseApiError(err, 'Unable to reach AI suggestion retry endpoint.').message,
      );
    },
  });

  const roleSyncMutation = useMutation({
    mutationFn: analyzeRoleSync,
    onSuccess: (res) => {
      setJdResult(res);
      setIsHistoricalResult(false);
      setJobTitle(res.job_title);
      if (typeof res.job_description === 'string') {
        setJdText(res.job_description);
      }
      setJdError(null);
      setJdRetryable(false);
      if (res.version_action === 'reused_existing') {
        setRoleSyncNotice(
          `Evaluation inputs are unchanged — showing existing v${res.version_number ?? 1} without creating a duplicate entry.`,
        );
      } else if (res.version_action === 'appended_version') {
        setRoleSyncNotice(
          `Saved as Evaluation v${res.version_number ?? 1} under existing comparison (${res.version_count ?? res.version_number ?? 1} versions).`,
        );
      } else {
        setRoleSyncNotice(null);
      }
      void queryClient.invalidateQueries({ queryKey: ['rolesync-history'] });
    },
    onError: (err) => {
      const parsed = parseApiError(err, 'RoleSync analysis failed.');
      setJdError(parsed.message);
      setJdRetryable(parsed.isRetryable);
    },
  });

  const deleteRoleSyncMutation = useMutation({
    mutationFn: deleteRoleSyncComparison,
    onSuccess: (_res, deletedId) => {
      setConfirmDeleteComparisonId(null);
      if (
        jdResult &&
        (jdResult.comparison_id === deletedId || jdResult.id === deletedId)
      ) {
        setJdResult(null);
        setIsHistoricalResult(false);
        window.sessionStorage.removeItem('kharizent_rolesync_active_result');
        window.sessionStorage.removeItem('kharizent_rolesync_is_historical');
      }
      setRoleSyncNotice('Comparison and its evaluation versions were deleted.');
      void queryClient.invalidateQueries({ queryKey: ['rolesync-history'] });
    },
    onError: (err) => {
      setConfirmDeleteComparisonId(null);
      setJdError(parseApiError(err, 'Could not delete comparison.').message);
    },
  });

  const handleSelectHistoryComparison = (
    item: RoleSyncResult,
    parentContext?: RoleSyncResult,
  ) => {
    const restoredTitle = parentContext?.job_title ?? item.job_title;
    const restoredJd = parentContext?.job_description ?? item.job_description ?? null;
    const restoredHasJd = Boolean(
      typeof restoredJd === 'string' && restoredJd.trim().length > 0,
    );
    setJdResult({
      ...item,
      comparison_id: parentContext?.comparison_id ?? item.comparison_id ?? parentContext?.id ?? item.id,
      job_title: restoredTitle,
      job_description: restoredJd,
      has_saved_job_description: restoredHasJd,
      version_count: parentContext?.version_count ?? item.version_count,
    });
    setIsHistoricalResult(true);
    setJobTitle(restoredTitle);
    setJdText(typeof restoredJd === 'string' ? restoredJd : '');
    setJdError(null);
    setJdRetryable(false);
    setRoleSyncNotice(null);
  };

  const handleUpload = (e: FormEvent) => {
    e.preventDefault();
    if (!selectedFile) {
      setResumeError('Select a PDF or DOCX resume file first.');
      return;
    }
    const form = new FormData();
    form.append('file', selectedFile);
    form.append('use_ai_suggestions', String(useAiSuggestions));
    // Require explicit user review & confirmation before syncing extracted claims to ProofVault
    form.append('sync_claims_to_proofvault', 'false');
    uploadMutation.mutate(form);
  };

  const handleRoleSync = (e: FormEvent) => {
    e.preventDefault();
    if (roleSyncMutation.isPending) return;
    const trimmedTitle = jobTitle.trim();
    const trimmedJd = jdText.trim();
    if (trimmedTitle.length < 2) {
      setJdError('Enter a target job title (at least 2 non-whitespace characters).');
      return;
    }
    if (trimmedJd.length < 40) {
      setJdError('Paste at least 40 non-whitespace characters of a job description.');
      return;
    }
    setRoleSyncNotice(null);
    roleSyncMutation.mutate({ job_title: trimmedTitle, job_description: trimmedJd });
  };

  const activeAnalysis = latestResume ?? historyQuery.data?.[0]?.analysis ?? null;

  const activeMappedCompetencies: ResumeMappedCompetency[] = useMemo(() => {
    if (!activeAnalysis) return [];
    if (activeAnalysis.mapped_competencies) return activeAnalysis.mapped_competencies;
    return activeAnalysis.extracted_skills.map((s) => ({
      skill_id: s.skill_id,
      skill_name: s.normalized_skill_name || s.skill_name,
      category: s.category,
      match_type: s.match_type || 'exact',
      evidence_status: s.evidence_status || 'Resume-mentioned (Unverified)',
      matched_terms: [s.matched_text || s.skill_name],
      source_sections: s.source_section ? [s.source_section] : [],
      page_numbers: s.page_number ? [s.page_number] : [],
      sources: [],
    }));
  }, [activeAnalysis]);

  useEffect(() => {
    if (!activeAnalysis) {
      setSelectedSkillIds([]);
      return;
    }
    if (activeAnalysis.synced_skill_ids && activeAnalysis.synced_skill_ids.length > 0) {
      setSelectedSkillIds(activeAnalysis.synced_skill_ids);
    } else {
      setSelectedSkillIds(activeMappedCompetencies.map((c) => c.skill_id));
    }
  }, [activeAnalysis, activeMappedCompetencies]);

  const toggleSyncSkill = (skillId: string) => {
    setSelectedSkillIds((prev) =>
      prev.includes(skillId) ? prev.filter((id) => id !== skillId) : [...prev, skillId],
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight">
            {activeTab === 'rolesync'
              ? 'RoleSync — Job Description Compatibility'
              : 'ResumeLens — Resume Intelligence'}
          </h1>
          <p className="mt-1 text-xs text-muted-foreground sm:text-sm">
            Extract skills safely from PDF/DOCX resumes as unverified claims and evaluate job
            description compatibility against your Career Digital Twin.
          </p>
        </div>

        <div className="inline-flex rounded-md border border-border bg-muted/50 p-1">
          <Button
            type="button"
            size="sm"
            variant={activeTab === 'resumelens' ? 'default' : 'ghost'}
            onClick={() => setSearchParams({ tab: 'resumelens' })}
            className="h-7 text-xs"
          >
            ResumeLens
          </Button>
          <Button
            type="button"
            size="sm"
            variant={activeTab === 'rolesync' ? 'default' : 'ghost'}
            onClick={() => setSearchParams({ tab: 'rolesync' })}
            className="h-7 text-xs"
          >
            RoleSync
          </Button>
        </div>
      </div>

      <div className="grid gap-6">
        {activeTab === 'resumelens' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <FileUp className="h-4 w-4 text-primary" />
              ResumeLens — PDF / DOCX Analyzer
            </CardTitle>
            <CardDescription>
              Max 5 MB. Skills found in resumes are logged as{' '}
              <strong>Resume-mentioned</strong> claims until verified by assessments or projects.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-xs">
            <form onSubmit={handleUpload} className="space-y-3">
              <input
                type="file"
                accept=".pdf,.docx"
                onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
                className="block w-full rounded-md border border-dashed border-border bg-muted/30 p-3 text-xs file:mr-3 file:rounded file:border-0 file:bg-primary file:px-3 file:py-1 file:text-xs file:font-medium file:text-primary-foreground"
              />
              <p className="text-[11px] text-muted-foreground">
                Uploads are analyzed deterministically first so you can review exact evidence before
                confirming ProofVault claims.
              </p>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={useAiSuggestions}
                  onChange={(e) => setUseAiSuggestions(e.target.checked)}
                  className="accent-primary"
                />
                <Sparkles className="h-3.5 w-3.5 text-primary" />
                Request optional Gemini phrasing suggestions (requires AI consent)
              </label>

              {resumeError && (
                <div className="flex items-center gap-1.5 text-red-600">
                  <AlertCircle className="h-3.5 w-3.5" />
                  {resumeError}
                </div>
              )}

              <Button type="submit" disabled={uploadMutation.isPending}>
                {uploadMutation.isPending ? 'Extracting & Analyzing...' : 'Analyze Resume'}
              </Button>
            </form>

            {activeAnalysis && (
              <div className="space-y-4 border-t border-border pt-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-foreground">{activeAnalysis.filename}</span>
                  <div className="flex items-center gap-1.5">
                    <Badge variant="default">
                      Internal Quality: {activeAnalysis.internal_quality_estimate}%
                    </Badge>
                    {activeAnalysis.quality_breakdown && (
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => setShowQualityBreakdown((prev) => !prev)}
                        className="h-7 text-[11px]"
                      >
                        {showQualityBreakdown ? (
                          <>
                            <ChevronUp className="mr-1 h-3 w-3" /> Hide Score Breakdown
                          </>
                        ) : (
                          <>
                            <ChevronDown className="mr-1 h-3 w-3" /> Score Breakdown
                          </>
                        )}
                      </Button>
                    )}
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      aria-label="Delete resume"
                      title="Delete resume"
                      onClick={() => deleteMutation.mutate(activeAnalysis.id)}
                    >
                      <Trash2 className="h-3.5 w-3.5 text-muted-foreground hover:text-red-500" />
                    </Button>
                  </div>
                </div>
                <p className="text-[11px] text-muted-foreground">{activeAnalysis.score_disclaimer}</p>

                {showQualityBreakdown && activeAnalysis.quality_breakdown && (
                  <div className="rounded-md border border-border bg-muted/30 p-3 space-y-2">
                    <div className="font-semibold text-foreground">
                      Rule-Based Quality Breakdown (Not an External ATS Score)
                    </div>
                    <div className="grid gap-2 sm:grid-cols-2">
                      <div className="rounded border border-border bg-card p-2">
                        <div className="flex justify-between font-medium">
                          <span>Section Completeness</span>
                          <span>
                            {activeAnalysis.quality_breakdown.section_completeness.score} /{' '}
                            {activeAnalysis.quality_breakdown.section_completeness.max_score}
                          </span>
                        </div>
                        <p className="mt-0.5 text-[11px] text-muted-foreground">
                          Detected:{' '}
                          {activeAnalysis.quality_breakdown.section_completeness.detected_sections.join(
                            ', ',
                          ) || 'None'}
                        </p>
                      </div>
                      <div className="rounded border border-border bg-card p-2">
                        <div className="flex justify-between font-medium">
                          <span>Skill Density</span>
                          <span>
                            {activeAnalysis.quality_breakdown.skill_density.score} /{' '}
                            {activeAnalysis.quality_breakdown.skill_density.max_score}
                          </span>
                        </div>
                        <p className="mt-0.5 text-[11px] text-muted-foreground">
                          {activeAnalysis.quality_breakdown.skill_density.total_extracted_count}{' '}
                          explicit skills ({activeAnalysis.quality_breakdown.skill_density.mapped_competency_count}{' '}
                          mapped to Twin, {activeAnalysis.quality_breakdown.skill_density.unmapped_skill_count}{' '}
                          outside catalog)
                        </p>
                      </div>
                      <div className="rounded border border-border bg-card p-2">
                        <div className="flex justify-between font-medium">
                          <span>Action Verbs</span>
                          <span>
                            {activeAnalysis.quality_breakdown.action_verbs.score} /{' '}
                            {activeAnalysis.quality_breakdown.action_verbs.max_score}
                          </span>
                        </div>
                        <p className="mt-0.5 text-[11px] text-muted-foreground">
                          Found:{' '}
                          {activeAnalysis.quality_breakdown.action_verbs.verbs_found.join(', ') ||
                            'None'}
                        </p>
                      </div>
                      <div className="rounded border border-border bg-card p-2">
                        <div className="flex justify-between font-medium">
                          <span>Quantified Outcomes</span>
                          <span>
                            {activeAnalysis.quality_breakdown.quantified_outcomes.score} /{' '}
                            {activeAnalysis.quality_breakdown.quantified_outcomes.max_score}
                          </span>
                        </div>
                        <p className="mt-0.5 text-[11px] text-muted-foreground">
                          Metrics matched: {activeAnalysis.quality_breakdown.quantified_outcomes.metrics_count}
                        </p>
                      </div>
                    </div>
                    <p className="text-[11px] text-muted-foreground">
                      {activeAnalysis.quality_breakdown.disclaimer}
                    </p>
                  </div>
                )}

                {/* Section A: Explicitly Extracted Skills */}
                <div className="space-y-2 rounded-md border border-border p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="font-semibold text-foreground">
                        A. Skills Explicitly Mentioned in Resume ({activeAnalysis.extracted_skills.length})
                      </div>
                      <p className="text-[11px] text-muted-foreground">
                        Includes unmapped tools & frameworks outside the 27-skill Twin catalog (preserved
                        for visibility without affecting Twin scoring).
                      </p>
                    </div>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setShowTraceability((prev) => !prev)}
                      className="h-7 text-[11px]"
                    >
                      {showTraceability ? (
                        <>
                          <ChevronUp className="mr-1 h-3 w-3" /> Hide Evidence Traceability
                        </>
                      ) : (
                        <>
                          <ChevronDown className="mr-1 h-3 w-3" /> Show Evidence Traceability
                        </>
                      )}
                    </Button>
                  </div>

                  {activeAnalysis.extracted_skills.length === 0 ? (
                    <p className="text-muted-foreground">No explicit technical skills matched.</p>
                  ) : (
                    <div className="flex flex-wrap gap-1.5">
                      {activeAnalysis.extracted_skills.map((s) => (
                        <Badge
                          key={`${s.skill_name}-${s.source_section || 'gen'}`}
                          variant={s.is_mapped_to_twin === false ? 'neutral' : 'warning'}
                        >
                          {s.skill_name}
                          {s.is_mapped_to_twin === false
                            ? ' (Outside Catalog)'
                            : ` (${s.match_type === 'alias' ? 'Alias' : 'Exact'})`}
                        </Badge>
                      ))}
                    </div>
                  )}

                  {showTraceability && activeAnalysis.extracted_skills.length > 0 && (
                    <div className="mt-2 overflow-x-auto rounded border border-border">
                      <table className="w-full text-left text-[11px]">
                        <thead className="bg-muted/60 text-muted-foreground">
                          <tr>
                            <th className="px-2.5 py-1.5 font-medium">Extracted Skill</th>
                            <th className="px-2.5 py-1.5 font-medium">Matched Text</th>
                            <th className="px-2.5 py-1.5 font-medium">Mapped Twin Competency</th>
                            <th className="px-2.5 py-1.5 font-medium">Source</th>
                            <th className="px-2.5 py-1.5 font-medium">Match / Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-border">
                          {activeAnalysis.extracted_skills.map((s) => (
                            <tr key={`trace-${s.skill_name}`}>
                              <td className="px-2.5 py-1.5 font-medium text-foreground">
                                {s.skill_name}
                              </td>
                              <td className="px-2.5 py-1.5 font-mono text-primary">
                                {s.matched_text || s.skill_name}
                              </td>
                              <td className="px-2.5 py-1.5">
                                {s.normalized_skill_name || (
                                  <span className="text-muted-foreground">Not mapped to Twin</span>
                                )}
                              </td>
                              <td className="px-2.5 py-1.5 text-muted-foreground">
                                <div>
                                  {s.source_section || 'General'}
                                  {s.page_number ? ` • p.${s.page_number}` : ''}
                                </div>
                                {s.source_snippet && (
                                  <div className="max-w-[240px] truncate text-[10px] opacity-80">
                                    “{s.source_snippet}”
                                  </div>
                                )}
                              </td>
                              <td className="px-2.5 py-1.5 text-muted-foreground">
                                {s.match_type || 'exact'} •{' '}
                                {s.evidence_status || 'Resume-mentioned'}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>

                {/* Section B: Mapped Career Twin Competencies + User Review Before ProofVault Sync */}
                <div className="space-y-2.5 rounded-md border border-border p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="font-semibold text-foreground">
                        B. Mapped Career Twin Competencies ({activeMappedCompetencies.length})
                      </div>
                      <p className="text-[11px] text-muted-foreground">
                        Select which source-supported competencies to synchronize into ProofVault as{' '}
                        <strong>unverified Resume-mentioned claims</strong>.
                      </p>
                    </div>
                    {activeAnalysis.synced_to_proofvault && (
                      <Badge variant="success">ProofVault Synced</Badge>
                    )}
                  </div>

                  {activeMappedCompetencies.length === 0 ? (
                    <p className="text-muted-foreground">
                      No skills from this resume mapped directly into the normalized Career Twin
                      competency taxonomy.
                    </p>
                  ) : (
                    <div className="grid gap-1.5 sm:grid-cols-2">
                      {activeMappedCompetencies.map((comp) => {
                        const checked = selectedSkillIds.includes(comp.skill_id);
                        const isSynced = (activeAnalysis.synced_skill_ids ?? []).includes(
                          comp.skill_id,
                        );
                        return (
                          <label
                            key={comp.skill_id}
                            className="flex cursor-pointer items-start gap-2 rounded border border-border bg-background/60 p-2 hover:bg-muted/40"
                          >
                            <input
                              type="checkbox"
                              checked={checked}
                              onChange={() => toggleSyncSkill(comp.skill_id)}
                              className="mt-0.5 accent-primary"
                            />
                            <div className="min-w-0 flex-1">
                              <div className="flex flex-wrap items-center gap-1.5 font-medium text-foreground">
                                <span>{comp.skill_name}</span>
                                <Badge variant="neutral" className="text-[10px]">
                                  {comp.match_type === 'alias' ? 'Alias Match' : 'Exact Match'}
                                </Badge>
                                {isSynced && (
                                  <Badge variant="success" className="text-[10px]">
                                    Synced
                                  </Badge>
                                )}
                              </div>
                              <div className="mt-0.5 text-[11px] text-muted-foreground">
                                Matched: “{comp.matched_terms.join('”, “')}”
                                {comp.source_sections.length > 0
                                  ? ` • ${comp.source_sections.join(', ')}`
                                  : ''}
                                {comp.page_numbers.length > 0
                                  ? ` • p.${comp.page_numbers.join(',')}`
                                  : ''}
                              </div>
                            </div>
                          </label>
                        );
                      })}
                    </div>
                  )}

                  {activeAnalysis.inferred_associations &&
                    activeAnalysis.inferred_associations.length > 0 && (
                      <div className="rounded border border-border/80 bg-muted/20 p-2.5 text-[11px] text-muted-foreground space-y-1">
                        <div className="font-medium text-foreground">
                          Associations Not Auto-Claimed (Advisory Only):
                        </div>
                        <ul className="list-disc pl-4 space-y-0.5">
                          {activeAnalysis.inferred_associations.map((note, idx) => (
                            <li key={idx}>{note}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                  <div className="flex flex-wrap items-center gap-2 pt-1">
                    {(() => {
                      const syncedIdSet = new Set(activeAnalysis.synced_skill_ids ?? []);
                      const unsyncedSelectedCount = selectedSkillIds.filter(
                        (id) => !syncedIdSet.has(id),
                      ).length;
                      const allSelectedSynced =
                        selectedSkillIds.length > 0 && unsyncedSelectedCount === 0;
                      return (
                        <Button
                          type="button"
                          size="sm"
                          disabled={
                            syncProofVaultMutation.isPending ||
                            selectedSkillIds.length === 0 ||
                            allSelectedSynced
                          }
                          onClick={() =>
                            syncProofVaultMutation.mutate({
                              resumeId: activeAnalysis.id,
                              skillIds: selectedSkillIds,
                            })
                          }
                        >
                          {syncProofVaultMutation.isPending
                            ? 'Syncing Confirmed Skills...'
                            : allSelectedSynced
                              ? 'Selected Competencies Synced'
                              : `Confirm & Sync (${unsyncedSelectedCount} New) to ProofVault`}
                        </Button>
                      );
                    })()}
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={previewRetractMutation.isPending || retractClaimsMutation.isPending}
                      onClick={() => previewRetractMutation.mutate(activeAnalysis.id)}
                    >
                      <ShieldAlert className="mr-1 h-3.5 w-3.5" />
                      {previewRetractMutation.isPending
                        ? 'Auditing Claims...'
                        : 'Review & Retract Unsupported Claims'}
                    </Button>
                  </div>

                  {retractPreview && (
                    <div className="mt-2 space-y-3 rounded-md border border-amber-500/40 bg-amber-500/5 p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <div className="font-semibold text-foreground">
                            Claim Cleanup Preview ({retractPreview.summary.total_resume_claims_inspected}{' '}
                            Resume-mentioned claims audited)
                          </div>
                          <p className="text-[11px] text-muted-foreground">
                            Preserves {retractPreview.unaffected_records.verified_assessment_project_interview_count}{' '}
                            verified assessment/project/interview records,{' '}
                            {retractPreview.unaffected_records.profile_self_reported_skills_count}{' '}
                            manual profile skills, and{' '}
                            {retractPreview.unaffected_records.historical_snapshots_count} history snapshots.
                          </p>
                        </div>
                        <Badge variant="neutral">
                          Claimed Skills: {retractPreview.before_metrics.claimed_skills_count} →{' '}
                          {retractPreview.projected_after_metrics.claimed_skills_count}
                        </Badge>
                      </div>

                      {retractPreview.claims.length === 0 ? (
                        <p className="text-[11px] text-muted-foreground">
                          No synced Resume-mentioned claims exist in ProofVault yet.
                        </p>
                      ) : (
                        <div className="space-y-1.5">
                          {retractPreview.claims.map((claim) => {
                            const checked = selectedRetractIds.includes(claim.evidence_id);
                            return (
                              <label
                                key={claim.evidence_id}
                                className="flex cursor-pointer items-start gap-2 rounded border border-border bg-card p-2 text-[11px]"
                              >
                                <input
                                  type="checkbox"
                                  checked={checked}
                                  onChange={() =>
                                    setSelectedRetractIds((prev) =>
                                      prev.includes(claim.evidence_id)
                                        ? prev.filter((id) => id !== claim.evidence_id)
                                        : [...prev, claim.evidence_id],
                                    )
                                  }
                                  className="mt-0.5 accent-primary"
                                />
                                <div className="min-w-0 flex-1 space-y-0.5">
                                  <div className="flex flex-wrap items-center gap-1.5 font-medium text-foreground">
                                    <span>{claim.skill_name}</span>
                                    <Badge
                                      variant={
                                        claim.status === 'proposed_retraction'
                                          ? 'danger'
                                          : claim.status === 'manual_review_required'
                                            ? 'warning'
                                            : 'success'
                                      }
                                    >
                                      {claim.status === 'proposed_retraction'
                                        ? 'Unsupported — Proposed Retraction'
                                        : claim.status === 'manual_review_required'
                                          ? 'Manual Review Required'
                                          : 'Valid — Preserved'}
                                    </Badge>
                                  </div>
                                  <div className="text-muted-foreground">
                                    Source: {claim.artifact_title}
                                  </div>
                                  <div className="text-foreground/90">{claim.reason}</div>
                                </div>
                              </label>
                            );
                          })}
                        </div>
                      )}

                      <div className="flex flex-wrap items-center gap-2">
                        <Button
                          type="button"
                          size="sm"
                          variant="default"
                          className="bg-red-600 text-white hover:bg-red-700"
                          disabled={
                            retractClaimsMutation.isPending || selectedRetractIds.length === 0
                          }
                          onClick={() => retractClaimsMutation.mutate(selectedRetractIds)}
                        >
                          {retractClaimsMutation.isPending
                            ? 'Retracting Selected...'
                            : `Confirm Retraction of Selected (${selectedRetractIds.length})`}
                        </Button>
                        <Button
                          type="button"
                          size="sm"
                          variant="ghost"
                          onClick={() => setRetractPreview(null)}
                        >
                          Cancel
                        </Button>
                      </div>
                    </div>
                  )}

                  {syncSummary && syncSummary.resumeId === activeAnalysis.id && (
                    <div
                      role="status"
                      className="rounded-md border border-emerald-500/35 bg-emerald-500/10 p-3 space-y-2.5"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="flex items-start gap-2">
                          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
                          <div className="space-y-1">
                            <p className="font-semibold text-foreground">
                              {syncSummary.newlyAddedCount > 0 && syncSummary.alreadySyncedCount > 0
                                ? `ProofVault synchronized: ${syncSummary.newlyAddedCount} ${syncSummary.newlyAddedCount === 1 ? 'competency' : 'competencies'} newly added and ${syncSummary.alreadySyncedCount} already synced.`
                                : syncSummary.newlyAddedCount > 0
                                  ? `ProofVault synchronized: ${syncSummary.newlyAddedCount} ${syncSummary.newlyAddedCount === 1 ? 'competency' : 'competencies'} newly added as unverified resume claims.`
                                  : `ProofVault is already up to date: ${syncSummary.alreadySyncedCount} selected ${syncSummary.alreadySyncedCount === 1 ? 'competency was' : 'competencies were'} already synced.`}
                            </p>
                            <div className="flex flex-wrap gap-1.5 text-[11px]">
                              <Badge variant="success">
                                Newly Added: {syncSummary.newlyAddedCount}
                              </Badge>
                              <Badge variant="neutral">
                                Already Synced: {syncSummary.alreadySyncedCount}
                              </Badge>
                            </div>
                          </div>
                        </div>
                      </div>
                      <div className="flex flex-wrap items-center gap-2 pt-0.5">
                        <Button
                          type="button"
                          size="sm"
                          onClick={() => navigate('/twin-core?tab=proofvault')}
                        >
                          View ProofVault
                          <ArrowRight className="ml-1.5 h-3.5 w-3.5" />
                        </Button>
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          onClick={() => navigate('/my-twin')}
                        >
                          View My Career Twin
                        </Button>
                      </div>
                    </div>
                  )}
                  {retractMessage && (
                    <p className="text-[11px] text-primary">{retractMessage}</p>
                  )}
                  {syncError && (
                    <p className="text-[11px] text-red-600 dark:text-red-400">{syncError}</p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <div className="flex items-center gap-1.5 font-medium text-foreground">
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
                    <span>Rule-Based Resume Diagnostics</span>
                  </div>
                  <ul className="list-disc space-y-1 pl-4 text-muted-foreground">
                    {activeAnalysis.suggestions.map((tip, i) => (
                      <li key={i}>{tip}</li>
                    ))}
                  </ul>
                </div>

                {activeAnalysis.ai_advice && (
                  <div className="rounded-md border border-primary/30 bg-primary/5 p-3 space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-primary">
                        Gemini Writing Advice (Optional AI)
                      </span>
                      <Badge variant="info">AI Generated</Badge>
                    </div>
                    <p className="text-foreground">{activeAnalysis.ai_advice.summary_feedback}</p>
                    {activeAnalysis.ai_advice.bullet_improvements?.length > 0 && (
                      <ul className="list-disc space-y-1 pl-4 text-muted-foreground">
                        {activeAnalysis.ai_advice.bullet_improvements.map((b, idx) => (
                          <li key={idx}>{b}</li>
                        ))}
                      </ul>
                    )}
                    <p className="text-[11px] text-muted-foreground">
                      {activeAnalysis.ai_advice.role_positioning_tip}
                    </p>
                  </div>
                )}

                {!activeAnalysis.ai_advice && activeAnalysis.ai_status !== 'not_requested' && (
                  <div className="rounded-md border border-amber-500/35 bg-amber-500/10 p-3 space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-start gap-2 text-foreground">
                        <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600 dark:text-amber-400" />
                        <span>
                          {activeAnalysis.ai_message ||
                            'Your analysis is complete. AI-powered suggestions are temporarily unavailable. Please try again later.'}
                        </span>
                      </div>
                      {activeAnalysis.ai_status !== 'consent_required' && (
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          disabled={retryAiMutation.isPending}
                          onClick={() => retryAiMutation.mutate(activeAnalysis.id)}
                          className="h-7 shrink-0 text-xs"
                        >
                          <RefreshCw
                            className={`h-3 w-3 ${retryAiMutation.isPending ? 'animate-spin' : ''}`}
                          />
                          {retryAiMutation.isPending ? 'Retrying AI...' : 'Retry AI Suggestions'}
                        </Button>
                      )}
                    </div>
                    {aiRetryError && (
                      <p className="text-[11px] text-red-600 dark:text-red-400">{aiRetryError}</p>
                    )}
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>
        )}

        {activeTab === 'rolesync' && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Briefcase className="h-4 w-4 text-primary" />
              RoleSync — Job Description Compatibility
            </CardTitle>
            <CardDescription>
              Matches JD requirements against your Kharizent Twin using deterministic skill
              coverage + TF-IDF similarity.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-xs">
            <form onSubmit={handleRoleSync} className="space-y-3">
              <div className="space-y-1">
                <label htmlFor="jdTitle" className="font-medium">
                  Target Job Title
                </label>
                <input
                  id="jdTitle"
                  required
                  value={jobTitle}
                  onChange={(e) => setJobTitle(e.target.value)}
                  className="h-8 w-full rounded-md border border-input bg-background px-2.5"
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="jdBody" className="font-medium">
                  Paste Job Description
                </label>
                <textarea
                  id="jdBody"
                  rows={5}
                  required
                  value={jdText}
                  onChange={(e) => setJdText(e.target.value)}
                  placeholder="Paste responsibilities and required technical skills (e.g., Python, FastAPI, SQL, MongoDB, Pytest, Git)..."
                  className="w-full rounded-md border border-input bg-background p-2.5"
                />
              </div>
              {jdError && (
                <div className="flex flex-col gap-1.5 text-red-600 dark:text-red-400">
                  <div className="flex items-center gap-1.5">
                    <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                    <span>{jdError}</span>
                  </div>
                  {jdRetryable && (
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={() =>
                        roleSyncMutation.mutate({
                          job_title: jobTitle.trim(),
                          job_description: jdText.trim(),
                        })
                      }
                      className="h-7 self-start text-xs"
                    >
                      <RefreshCw className="h-3 w-3" />
                      Retry Analysis (Draft Preserved)
                    </Button>
                  )}
                </div>
              )}
              <Button type="submit" disabled={roleSyncMutation.isPending}>
                {roleSyncMutation.isPending ? 'Evaluating Compatibility...' : 'Run RoleSync Match'}
              </Button>
            </form>

            {jdResult && (
              <div className="space-y-4 border-t border-border pt-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="space-y-0.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-sm text-foreground">
                        {jdResult.job_title}
                      </span>
                      <Badge variant={isHistoricalResult ? 'neutral' : 'info'}>
                        {isHistoricalResult
                          ? `Saved Historical Comparison${jdResult.version_number ? ` (v${jdResult.version_number})` : ''}`
                          : 'Newly Calculated Comparison'}
                      </Badge>
                      {jdResult.deduplicated && !isHistoricalResult && (
                        <Badge variant="neutral">Existing Evaluation Reused</Badge>
                      )}
                      {typeof jdResult.score_delta === 'number' && (
                        <Badge
                          variant={
                            jdResult.score_delta > 0
                              ? 'success'
                              : jdResult.score_delta < 0
                                ? 'warning'
                                : 'neutral'
                          }
                        >
                          {jdResult.score_delta > 0
                            ? `+${jdResult.score_delta} pts`
                            : `${jdResult.score_delta} pts`}
                        </Badge>
                      )}
                    </div>
                    <div className="text-[11px] text-muted-foreground">
                      Evaluated: {new Date(jdResult.created_at).toLocaleString()}
                      {jdResult.algorithm_version
                        ? ` • Engine: ${jdResult.algorithm_version}`
                        : isHistoricalResult
                          ? ' • Pre-versioned evaluation (algorithm metadata unavailable)'
                          : ''}
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {roleSyncNotice && (
                  <div
                    role="status"
                    className="rounded-md border border-primary/30 bg-primary/5 p-2.5 text-[11px] text-foreground"
                  >
                    {roleSyncNotice}
                  </div>
                )}

                {isHistoricalResult &&
                      Boolean(
                        (jdResult.job_description && jdResult.job_description.trim().length >= 40) ||
                          jdText.trim().length >= 40,
                      ) && (
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          disabled={roleSyncMutation.isPending}
                          onClick={() =>
                            roleSyncMutation.mutate({
                              job_title: (jobTitle.trim() || jdResult.job_title).trim(),
                              job_description: (
                                jdText.trim() ||
                                jdResult.job_description ||
                                ''
                              ).trim(),
                            })
                          }
                          className="h-7 text-[11px]"
                        >
                          <RefreshCw
                            className={`mr-1 h-3 w-3 ${roleSyncMutation.isPending ? 'animate-spin' : ''}`}
                          />
                          Recalculate with Current Twin
                        </Button>
                      )}
                    {jdResult.score_breakdown && (
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => setShowJdBreakdown((p) => !p)}
                        className="h-7 text-[11px]"
                      >
                        {showJdBreakdown ? 'Hide Score Math' : 'Score Breakdown'}
                      </Button>
                    )}
                    {(jdResult.requirement_traceability?.length ?? 0) > 0 && (
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => setShowJdTraceability((p) => !p)}
                        className="h-7 text-[11px]"
                      >
                        {showJdTraceability ? 'Hide Traceability' : 'Show Traceability'}
                      </Button>
                    )}
                  </div>
                </div>

                {roleSyncNotice && (
                  <div
                    role="status"
                    className="rounded-md border border-primary/30 bg-primary/5 p-2.5 text-[11px] text-foreground"
                  >
                    {roleSyncNotice}
                  </div>
                )}

                {isHistoricalResult &&
                  !(
                    typeof jdResult.job_description === 'string' &&
                    jdResult.job_description.trim().length > 0
                  ) && (
                    <div
                      role="note"
                      className="rounded-md border border-amber-500/35 bg-amber-500/10 p-2.5 text-[11px] text-foreground"
                    >
                      <strong>Historical Data Limitation:</strong> This older comparison was saved
                      before complete job description text storage was added. Original scores and
                      classifications are shown below; paste the original description above if you
                      wish to recalculate with your current Twin.
                    </div>
                  )}

                <div className="grid grid-cols-3 gap-2">
                  <div className="rounded border border-border p-2.5">
                    <div className="text-[10px] text-muted-foreground">Compatibility</div>
                    <div className="font-mono text-lg font-bold text-primary">
                      {jdResult.overall_compatibility_score}%
                    </div>
                  </div>
                  <div className="rounded border border-border p-2.5">
                    <div className="text-[10px] text-muted-foreground">Skill Coverage (75%)</div>
                    <div className="font-mono text-lg font-bold">{jdResult.skill_coverage_pct}%</div>
                  </div>
                  <div className="rounded border border-border p-2.5">
                    <div className="text-[10px] text-muted-foreground">TF-IDF Fit (25%)</div>
                    <div className="font-mono text-lg font-bold">
                      {jdResult.tfidf_text_similarity_pct}%
                    </div>
                  </div>
                </div>

                {showJdBreakdown && jdResult.score_breakdown && (
                  <div className="rounded-md border border-border bg-muted/30 p-3 space-y-1.5 text-[11px]">
                    <div className="font-semibold text-foreground">
                      Deterministic RoleSync Calculation
                    </div>
                    <p className="text-foreground/90">
                      {jdResult.score_breakdown.formula_explanation}
                    </p>
                    <div className="flex flex-wrap gap-3 text-muted-foreground">
                      <span>
                        Verified units (1.0 credit):{' '}
                        <strong>{jdResult.score_breakdown.verified_units_count}</strong>
                      </span>
                      <span>
                        Claimed-only units (0.4 credit):{' '}
                        <strong>{jdResult.score_breakdown.claimed_only_units_count}</strong>
                      </span>
                      <span>
                        Missing units: <strong>{jdResult.score_breakdown.missing_units_count}</strong>
                      </span>
                      <span>
                        Outside-catalog (excluded):{' '}
                        <strong>{jdResult.score_breakdown.outside_catalog_count}</strong>
                      </span>
                    </div>
                    <p className="text-muted-foreground">
                      {jdResult.score_breakdown.preferred_and_unspecified_note}
                    </p>
                  </div>
                )}

                <p className="text-[11px] text-muted-foreground">{jdResult.disclaimer}</p>

                <div className="flex flex-wrap gap-1.5">
                  {jdResult.matched_verified_skills.map((s) => (
                    <Badge key={s} variant="success">
                      {s} (Verified)
                    </Badge>
                  ))}
                  {jdResult.matched_claimed_only_skills.map((s) => (
                    <Badge key={s} variant="warning">
                      {s} (Claimed Only)
                    </Badge>
                  ))}
                  {jdResult.missing_skills.map((s) => (
                    <Badge key={s} variant="danger">
                      {s} (Missing)
                    </Badge>
                  ))}
                </div>

                {/* Required / Preferred / Unspecified Priority Breakdown */}
                {((jdResult.required_skills?.length ?? 0) > 0 ||
                  (jdResult.preferred_skills?.length ?? 0) > 0 ||
                  (jdResult.unspecified_skills?.length ?? 0) > 0) && (
                  <div className="grid gap-2.5 sm:grid-cols-3">
                    <div className="rounded border border-border p-2.5 space-y-1.5">
                      <div className="font-semibold text-foreground">
                        Required ({jdResult.required_skills?.length ?? 0})
                      </div>
                      {(jdResult.required_skills ?? []).length === 0 ? (
                        <p className="text-[11px] text-muted-foreground">None explicitly marked.</p>
                      ) : (
                        <div className="flex flex-wrap gap-1">
                          {(jdResult.required_skills ?? []).map((r, i) => (
                            <Badge
                              key={`${r.matched_text}-${i}`}
                              title={`${r.skill_name} • ${r.source_section}`}
                              variant={
                                r.status === 'verified'
                                  ? 'success'
                                  : r.status === 'claimed_only'
                                    ? 'warning'
                                    : r.status === 'outside_catalog'
                                      ? 'neutral'
                                      : 'danger'
                              }
                            >
                              {r.matched_text}
                            </Badge>
                          ))}
                        </div>
                      )}
                    </div>
                    <div className="rounded border border-border p-2.5 space-y-1.5">
                      <div className="font-semibold text-foreground">
                        Preferred / Nice-to-Have ({jdResult.preferred_skills?.length ?? 0})
                      </div>
                      {(jdResult.preferred_skills ?? []).length === 0 ? (
                        <p className="text-[11px] text-muted-foreground">None explicitly marked.</p>
                      ) : (
                        <div className="flex flex-wrap gap-1">
                          {(jdResult.preferred_skills ?? []).map((r, i) => (
                            <Badge
                              key={`${r.matched_text}-${i}`}
                              title={`${r.skill_name} • ${r.source_section}`}
                              variant={
                                r.status === 'verified'
                                  ? 'success'
                                  : r.status === 'claimed_only'
                                    ? 'warning'
                                    : r.status === 'outside_catalog'
                                      ? 'neutral'
                                      : 'danger'
                              }
                            >
                              {r.matched_text}
                            </Badge>
                          ))}
                        </div>
                      )}
                    </div>
                    <div className="rounded border border-border p-2.5 space-y-1.5">
                      <div className="font-semibold text-foreground">
                        Unspecified Priority ({jdResult.unspecified_skills?.length ?? 0})
                      </div>
                      {(jdResult.unspecified_skills ?? []).length === 0 ? (
                        <p className="text-[11px] text-muted-foreground">None unlabeled.</p>
                      ) : (
                        <div className="flex flex-wrap gap-1">
                          {(jdResult.unspecified_skills ?? []).map((r, i) => (
                            <Badge
                              key={`${r.matched_text}-${i}`}
                              title={`${r.skill_name} • ${r.source_section}`}
                              variant={
                                r.status === 'verified'
                                  ? 'success'
                                  : r.status === 'claimed_only'
                                    ? 'warning'
                                    : r.status === 'outside_catalog'
                                      ? 'neutral'
                                      : 'danger'
                              }
                            >
                              {r.matched_text}
                            </Badge>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* Alternative Requirements */}
                {(jdResult.alternative_requirements?.length ?? 0) > 0 && (
                  <div className="rounded-md border border-border p-3 space-y-1.5">
                    <div className="font-semibold text-foreground">
                      Alternative Skill Requirements ({jdResult.alternative_requirements?.length})
                    </div>
                    <div className="space-y-1.5">
                      {jdResult.alternative_requirements?.map((alt, idx) => (
                        <div key={idx} className="rounded border border-border/70 bg-muted/20 p-2 text-[11px]">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-medium text-foreground">{alt.label}</span>
                            <Badge
                              variant={
                                alt.status === 'verified'
                                  ? 'success'
                                  : alt.status === 'claimed_only'
                                    ? 'warning'
                                    : alt.status === 'outside_catalog'
                                      ? 'neutral'
                                      : 'danger'
                              }
                            >
                              {alt.status === 'verified' && alt.satisfied_by
                                ? `${alt.satisfied_by} verified`
                                : alt.status === 'claimed_only' && alt.satisfied_by
                                  ? `${alt.satisfied_by} claimed — proficiency not verified`
                                  : alt.status === 'outside_catalog'
                                    ? 'Outside Twin Catalog (not scored)'
                                    : 'Missing — not yet evidenced'}
                            </Badge>
                          </div>
                          {alt.evaluation_limitation && (
                            <p className="mt-1 text-muted-foreground">{alt.evaluation_limitation}</p>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Additional Requirements Outside Twin Catalog */}
                {(jdResult.outside_catalog_skills?.length ?? 0) > 0 && (
                  <div className="rounded-md border border-border p-3 space-y-1.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-semibold text-foreground">
                        Additional Job Requirements — Outside Twin Catalog (
                        {jdResult.outside_catalog_skills?.length})
                      </span>
                      <Badge variant="neutral">Not Scored by 27-Skill Model</Badge>
                    </div>
                    <p className="text-[11px] text-muted-foreground">
                      Preserved from the job description for transparency. These skills lie outside
                      the normalized 27-skill Twin taxonomy and are excluded from deterministic
                      scoring.
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {jdResult.outside_catalog_skills?.map((o, i) => (
                        <Badge key={`${o.skill_name}-${i}`} variant="neutral">
                          {o.skill_name} ({o.priority})
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}

                {showJdTraceability && (jdResult.requirement_traceability?.length ?? 0) > 0 && (
                  <div className="overflow-x-auto rounded border border-border">
                    <table className="w-full text-left text-[11px]">
                      <thead className="bg-muted/60 text-muted-foreground">
                        <tr>
                          <th className="px-2.5 py-1.5 font-medium">Matched Text</th>
                          <th className="px-2.5 py-1.5 font-medium">Twin Mapping</th>
                          <th className="px-2.5 py-1.5 font-medium">Priority</th>
                          <th className="px-2.5 py-1.5 font-medium">JD Section</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border">
                        {jdResult.requirement_traceability?.map((row, idx) => (
                          <tr key={`${row.matched_text}-${idx}`}>
                            <td className="px-2.5 py-1.5 font-mono text-primary">
                              {row.matched_text}
                            </td>
                            <td className="px-2.5 py-1.5">
                              {row.is_mapped ? row.skill_name : 'Outside Twin Catalog'}
                            </td>
                            <td className="px-2.5 py-1.5 capitalize">{row.priority}</td>
                            <td className="px-2.5 py-1.5 text-muted-foreground">
                              <div>{row.source_section}</div>
                              <div className="max-w-[240px] truncate text-[10px] opacity-80">
                                “{row.source_snippet}”
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                <ul className="list-disc space-y-1 pl-4 text-muted-foreground">
                  {jdResult.preparation_recommendations.map((rec, i) => (
                    <li key={i}>{rec}</li>
                  ))}
                </ul>
              </div>
            )}

            {(roleSyncHistoryQuery.data ?? []).length > 0 && (
              <div className="space-y-2.5 border-t border-border pt-3">
                <div className="flex items-center justify-between gap-2">
                  <div className="font-semibold text-foreground">Past Job Comparisons</div>
                  <span className="text-[11px] text-muted-foreground">
                    Grouped by job identity &amp; JD fingerprint
                  </span>
                </div>
                <div className="space-y-2">
                  {(roleSyncHistoryQuery.data ?? []).map((item) => {
                    const compId = item.comparison_id ?? item.id;
                    const isActiveGroup =
                      jdResult !== null &&
                      (jdResult.comparison_id === compId || jdResult.id === item.id);
                    const hasDesc = Boolean(
                      typeof item.job_description === 'string' && item.job_description.trim(),
                    );
                    const versions =
                      item.versions && item.versions.length > 0 ? item.versions : [item];
                    const versionCount = item.version_count ?? versions.length;
                    const isExpanded = Boolean(expandedHistoryIds[compId]);
                    const isConfirmingDelete = confirmDeleteComparisonId === compId;

                    return (
                      <div
                        key={compId}
                        className={`rounded-md border p-2.5 space-y-2 transition-colors ${
                          isActiveGroup ? 'border-primary bg-primary/5' : 'border-border'
                        }`}
                      >
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div className="min-w-0 space-y-1">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span className="font-medium text-foreground">{item.job_title}</span>
                              <Badge variant="neutral">
                                {versionCount} {versionCount === 1 ? 'version' : 'versions'}
                              </Badge>
                              <Badge variant={hasDesc ? 'info' : 'warning'}>
                                {hasDesc ? 'Full JD saved' : 'Legacy summary only'}
                              </Badge>
                            </div>
                            <div className="text-[10px] text-muted-foreground">
                              Last evaluated:{' '}
                              {new Date(
                                item.last_evaluated_at || item.created_at,
                              ).toLocaleString()}
                            </div>
                          </div>
                          <div className="flex items-center gap-1.5 shrink-0">
                            {typeof item.score_delta === 'number' && (
                              <Badge
                                variant={
                                  item.score_delta > 0
                                    ? 'success'
                                    : item.score_delta < 0
                                      ? 'warning'
                                      : 'neutral'
                                }
                              >
                                {item.score_delta > 0
                                  ? `+${item.score_delta} pts`
                                  : `${item.score_delta} pts`}
                              </Badge>
                            )}
                            <Badge variant="neutral">{item.overall_compatibility_score}%</Badge>
                          </div>
                        </div>

                        <div className="flex flex-wrap items-center gap-1.5">
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={() => handleSelectHistoryComparison(versions[0], item)}
                            className="h-7 text-[11px]"
                          >
                            View Comparison
                          </Button>
                          {hasDesc && (
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              disabled={roleSyncMutation.isPending}
                              onClick={() => {
                                setRoleSyncNotice(null);
                                roleSyncMutation.mutate({
                                  job_title: item.job_title,
                                  job_description: (item.job_description || '').trim(),
                                });
                              }}
                              className="h-7 text-[11px]"
                            >
                              <RefreshCw
                                className={`mr-1 h-3 w-3 ${roleSyncMutation.isPending ? 'animate-spin' : ''}`}
                              />
                              Recalculate with Current Twin
                            </Button>
                          )}
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={() =>
                              setExpandedHistoryIds((prev) => ({
                                ...prev,
                                [compId]: !prev[compId],
                              }))
                            }
                            className="h-7 text-[11px]"
                          >
                            <History className="mr-1 h-3 w-3" />
                            Evaluation History ({versions.length})
                            {isExpanded ? (
                              <ChevronUp className="ml-1 h-3 w-3" />
                            ) : (
                              <ChevronDown className="ml-1 h-3 w-3" />
                            )}
                          </Button>
                          {!isConfirmingDelete ? (
                            <Button
                              type="button"
                              size="sm"
                              variant="ghost"
                              onClick={() => setConfirmDeleteComparisonId(compId)}
                              className="h-7 text-[11px] text-red-600 hover:text-red-700 dark:text-red-400"
                            >
                              <Trash2 className="mr-1 h-3 w-3" />
                              Delete Comparison
                            </Button>
                          ) : (
                            <div className="flex items-center gap-1 rounded border border-red-500/40 bg-red-500/10 px-2 py-0.5 text-[11px]">
                              <span className="text-foreground">Delete all {versions.length} versions?</span>
                              <Button
                                type="button"
                                size="sm"
                                variant="outline"
                                disabled={deleteRoleSyncMutation.isPending}
                                onClick={() => deleteRoleSyncMutation.mutate(compId)}
                                className="h-6 border-red-600 bg-red-600 px-2 text-[10px] text-white hover:bg-red-700 hover:text-white"
                              >
                                Confirm Delete
                              </Button>
                              <Button
                                type="button"
                                size="sm"
                                variant="outline"
                                onClick={() => setConfirmDeleteComparisonId(null)}
                                className="h-6 px-2 text-[10px]"
                              >
                                Cancel
                              </Button>
                            </div>
                          )}
                        </div>

                        {isExpanded && (
                          <div className="space-y-1.5 border-t border-border/70 pt-2">
                            {versions.map((ver, vIdx) => {
                              const vNum = ver.version_number ?? versions.length - vIdx;
                              const isVerActive =
                                jdResult?.id === ver.id ||
                                (jdResult?.version_id && jdResult.version_id === ver.version_id);
                              return (
                                <div
                                  key={ver.version_id || ver.id || vIdx}
                                  className={`flex flex-wrap items-center justify-between gap-2 rounded border px-2 py-1.5 text-[11px] ${
                                    isVerActive ? 'border-primary/60 bg-primary/5' : 'border-border/70 bg-muted/20'
                                  }`}
                                >
                                  <div className="space-y-0.5">
                                    <div className="flex flex-wrap items-center gap-1.5">
                                      <span className="font-semibold text-foreground">v{vNum}</span>
                                      <span className="text-muted-foreground">
                                        {new Date(ver.created_at).toLocaleString()}
                                      </span>
                                      {typeof ver.score_delta === 'number' && (
                                        <span className="text-[10px] font-medium text-muted-foreground">
                                          ({ver.score_delta > 0 ? `+${ver.score_delta}` : ver.score_delta} pts)
                                        </span>
                                      )}
                                    </div>
                                    <div className="text-[10px] text-muted-foreground">
                                      {ver.algorithm_version
                                        ? `Engine: ${ver.algorithm_version}`
                                        : 'Pre-versioned evaluation (algorithm metadata unavailable)'}
                                    </div>
                                  </div>
                                  <div className="flex items-center gap-1.5">
                                    <Badge variant="neutral">{ver.overall_compatibility_score}%</Badge>
                                    <Button
                                      type="button"
                                      size="sm"
                                      variant="outline"
                                      onClick={() => handleSelectHistoryComparison(ver, item)}
                                      className="h-6 px-2 text-[10px]"
                                    >
                                      View v{vNum}
                                    </Button>
                                  </div>
                                </div>
                              );
                            })}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
        )}
      </div>
    </div>
  );
}
