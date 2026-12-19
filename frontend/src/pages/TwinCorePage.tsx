import { useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertCircle,
  Compass,
  Plus,
  ShieldCheck,
  Trash2,
} from 'lucide-react';
import { PotentialDnaRadar } from '@/components/charts/PotentialDnaRadar';
import { TwinEvolutionReplayCard } from '@/components/twin/TwinEvolutionReplayCard';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { parseApiError } from '@/lib/apiErrors';
import {
  addMyEvidence,
  deleteMyEvidence,
  fetchCareerCatalog,
  fetchMyEvidence,
  fetchMyTwin,
  fetchTwinHistory,
} from '@/services/twinService';
import type { ManualEvidenceSource } from '@/types/modules';
import type { PotentialDNAAxis } from '@/types/platform';

export function TwinCorePage() {
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab = searchParams.get('tab') === 'proofvault' ? 'proofvault' : 'explorer';
  const [selectedRole, setSelectedRole] = useState<string>('');
  const [skillName, setSkillName] = useState('Python');
  const [proficiency, setProficiency] = useState(65);
  const [source, setSource] = useState<ManualEvidenceSource>('Project-supported');
  const [artifactTitle, setArtifactTitle] = useState('');
  const [artifactUrl, setArtifactUrl] = useState('');
  const [description, setDescription] = useState('');
  const [issuingOrganization, setIssuingOrganization] = useState('');
  const [formError, setFormError] = useState<string | null>(null);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);

  const twinQuery = useQuery({
    queryKey: ['my-live-twin', selectedRole],
    queryFn: () => fetchMyTwin(selectedRole || undefined),
  });

  const evidenceQuery = useQuery({
    queryKey: ['my-evidence'],
    queryFn: fetchMyEvidence,
  });

  const rolesQuery = useQuery({
    queryKey: ['career-catalog-roles'],
    queryFn: fetchCareerCatalog,
    staleTime: 300000,
  });

  const historyQuery = useQuery({
    queryKey: ['my-twin-history'],
    queryFn: fetchTwinHistory,
  });

  const addMutation = useMutation({
    mutationFn: addMyEvidence,
    onSuccess: () => {
      setArtifactTitle('');
      setArtifactUrl('');
      setDescription('');
      setIssuingOrganization('');
      setFormError(null);
      void queryClient.invalidateQueries({ queryKey: ['my-evidence'] });
      void queryClient.invalidateQueries({ queryKey: ['my-live-twin'] });
      void queryClient.invalidateQueries({ queryKey: ['my-twin-history'] });
      void queryClient.invalidateQueries({ queryKey: ['my-dashboard-state'] });
    },
    onError: (err) => setFormError(parseApiError(err, 'Could not save ProofVault evidence record.').message),
  });

  const deleteMutation = useMutation({
    mutationFn: deleteMyEvidence,
    onSuccess: () => {
      setConfirmDeleteId(null);
      void queryClient.invalidateQueries({ queryKey: ['my-evidence'] });
      void queryClient.invalidateQueries({ queryKey: ['my-live-twin'] });
      void queryClient.invalidateQueries({ queryKey: ['my-twin-history'] });
      void queryClient.invalidateQueries({ queryKey: ['my-dashboard-state'] });
      void queryClient.invalidateQueries({ queryKey: ['growthpulse'] });
      void queryClient.invalidateQueries({ queryKey: ['pathforge-roadmap'] });
      void queryClient.invalidateQueries({ queryKey: ['rolesync-history'] });
    },
  });

  const handleAddEvidence = (e: FormEvent) => {
    e.preventDefault();
    if (!artifactTitle.trim()) {
      setFormError(
        source === 'Project-supported'
          ? 'Please provide a project title.'
          : source === 'Certification'
            ? 'Please provide a certification title.'
            : 'Please provide a brief context or title.',
      );
      return;
    }
    if (source === 'Project-supported' && description.trim().length < 10) {
      setFormError('Please enter a short project description (at least 10 characters).');
      return;
    }
    if (source === 'Certification' && issuingOrganization.trim().length < 2) {
      setFormError('Please specify the issuing organization for this certification.');
      return;
    }

    addMutation.mutate({
      skill_name: skillName,
      proficiency_score: source === 'Self-reported' ? proficiency : 55,
      evidence_source: source,
      artifact_title: artifactTitle.trim(),
      artifact_url: artifactUrl.trim() || undefined,
      description: source === 'Project-supported' ? description.trim() : undefined,
      issuing_organization: source === 'Certification' ? issuingOrganization.trim() : undefined,
    });
  };

  if (twinQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-16 w-full" />
        <Skeleton className="h-80 w-full" />
      </div>
    );
  }

  if (twinQuery.isError || !twinQuery.data) {
    return (
      <Card>
        <CardContent className="flex items-center gap-2 py-8 text-xs text-red-600">
          <AlertCircle className="h-4 w-4" />
          Unable to load live Kharizent Twin intelligence.
        </CardContent>
      </Card>
    );
  }

  const twin = twinQuery.data;
  const compById = new Map(twin.competencies.map((c) => [c.skill_id, c]));
  const benchmarkSource =
    twin.role_benchmarks && twin.role_benchmarks.length > 0 ? twin.role_benchmarks : twin.gap_matrix;
  const benchmarkAxes: PotentialDNAAxis[] = benchmarkSource.map((g) => ({
    dimension: g.skill_name,
    claimed_score: g.current_claimed,
    verified_score: g.current_verified,
    target_role_benchmark: g.required_level,
    evidence_count: compById.get(g.skill_id)?.evidence_count ?? 0,
  }));
  const radarAxes =
    twin.role_benchmarks && twin.role_benchmarks.length > 0
      ? benchmarkAxes
      : [
          ...benchmarkAxes,
          ...twin.competencies
            .filter((c) => !benchmarkAxes.some((a) => a.dimension === c.skill_name))
            .map((c) => ({
              dimension: c.skill_name,
              claimed_score: c.claimed_level,
              verified_score: c.verified_level,
              target_role_benchmark: 75,
              evidence_count: c.evidence_count,
            })),
        ].slice(0, 7);

  const historyItems = historyQuery.data ?? [];

  const evidenceList = evidenceQuery.data ?? [];
  const demonstratedAssessmentRecords = evidenceList.filter(
    (e) =>
      e.evidence_source === 'Assessment-supported' &&
      Boolean(e.is_verified_source) &&
      e.applies_to_technical_competency !== false &&
      Number(e.proficiency_score ?? 0) > 0,
  );
  const interviewEvalRecords = evidenceList.filter(
    (e) =>
      e.evidence_source === 'Interview-supported' &&
      Boolean(e.is_verified_source) &&
      e.applies_to_technical_competency !== false &&
      Number(e.proficiency_score ?? 0) > 0,
  );
  const zeroScoreAssessedCount = evidenceList.filter(
    (e) =>
      Boolean(e.is_verified_source) &&
      e.applies_to_technical_competency !== false &&
      Number(e.proficiency_score ?? 0) === 0,
  ).length;
  const limitedCoverageCount = demonstratedAssessmentRecords.filter(
    (e) => typeof e.evidence_confidence === 'number' && e.evidence_confidence < 0.5,
  ).length;
  const unverifiedEvidenceCount = evidenceList.filter((e) => !e.is_verified_source).length;
  const uniqueVerifiedSkillsCount = twin.competencies.filter((c) => c.verified_level > 0).length;
  const verifiedEvidenceCount = demonstratedAssessmentRecords.length + interviewEvalRecords.length;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight">
            {activeTab === 'proofvault'
              ? 'ProofVault — Evidence Ledger'
              : 'Career Explorer & GapMatrix'}
          </h1>
          <p className="mt-1 text-xs text-muted-foreground sm:text-sm">
            Active Target Role:{' '}
            <span className="font-semibold text-foreground">{twin.target_role_title}</span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-md border border-border bg-muted/50 p-1">
            <Button
              type="button"
              size="sm"
              variant={activeTab === 'explorer' ? 'default' : 'ghost'}
              onClick={() => setSearchParams({ tab: 'explorer' })}
              className="h-7 text-xs"
            >
              Career Explorer
            </Button>
            <Button
              type="button"
              size="sm"
              variant={activeTab === 'proofvault' ? 'default' : 'ghost'}
              onClick={() => setSearchParams({ tab: 'proofvault' })}
              className="h-7 text-xs"
            >
              ProofVault
            </Button>
          </div>
          <select
            aria-label="Evaluate role"
            id="roleSelect"
            value={selectedRole || twin.target_role_slug}
            onChange={(e) => setSelectedRole(e.target.value)}
            className="h-8 rounded-md border border-input bg-background px-2.5 text-xs"
          >
            {(rolesQuery.data?.roles ?? []).map((r) => (
              <option key={r.slug} value={r.slug}>
                {r.title}
              </option>
            ))}
          </select>
        </div>
      </div>

      {activeTab === 'explorer' && (
        <>

      {/* Readiness & Assumption Note */}
      <Card>
        <CardContent className="flex flex-col justify-between gap-3 py-4 sm:flex-row sm:items-center">
          <div>
            <div className="text-xs font-semibold text-foreground">
              {twin.readiness_index !== null
                ? `Target Role Compatibility: ${twin.readiness_index}%`
                : 'Readiness Score Withheld (No Verified Evidence Yet)'}
            </div>
            <p className="mt-0.5 text-xs text-muted-foreground">{twin.readiness_note}</p>
          </div>
          <Badge variant={twin.has_verified_evidence ? 'success' : 'warning'}>
            {twin.has_verified_evidence ? 'Evidence-Backed' : 'Claims Only'}
          </Badge>
        </CardContent>
      </Card>

      {/* Potential DNA + GapMatrix */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <CardHeader>
            <CardTitle>Potential DNA — Claimed vs. Verified</CardTitle>
            <CardDescription>
              Self-reported and resume-mentioned skills remain claims until backed by ProofVault.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {radarAxes.length < 3 ? (
              <p className="py-8 text-center text-xs text-muted-foreground">
                Add at least 3 skills via onboarding or ProofVault to render the multi-axis radar.
              </p>
            ) : (
              <PotentialDnaRadar axes={radarAxes} />
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-6">
          <CardHeader>
            <CardTitle>GapMatrix — {twin.target_role_title}</CardTitle>
            <CardDescription>
              Prioritized gaps sorted by role importance × gap magnitude.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {twin.gap_matrix.length === 0 ? (
              <p className="py-6 text-xs text-emerald-600 dark:text-emerald-400">
                All required skills for {twin.target_role_title} meet or exceed benchmark thresholds.
              </p>
            ) : (
              twin.gap_matrix.map((gap) => (
                <div key={gap.skill_id} className="rounded-md border border-border p-3 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-foreground">{gap.skill_name}</span>
                    <div className="flex items-center gap-1.5">
                      <Badge variant={gap.prerequisites_met ? 'success' : 'warning'}>
                        {gap.prerequisites_met ? 'Prereqs Met' : 'Prereqs Pending'}
                      </Badge>
                      <span className="font-mono text-red-600 dark:text-red-400">
                        -{gap.gap_magnitude} pts
                      </span>
                    </div>
                  </div>
                  <div className="mt-1.5 flex items-center justify-between font-mono text-[11px] text-muted-foreground">
                    <span>
                      Verified: {gap.current_verified}% (Claimed: {gap.current_claimed}%)
                    </span>
                    <span>
                      Required: {gap.required_level}% • Weight: {Math.round(gap.importance * 100)}%
                    </span>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      {/* Additional Assessed Competencies Outside Target Role Benchmarks */}
      {(twin.additional_assessed_skills?.length ?? 0) > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">
              Additional Assessed Competencies (Outside {twin.target_role_title})
            </CardTitle>
            <CardDescription>
              Verified skills preserved separately without replacing your target role’s core
              benchmark dimensions in Potential DNA or GapMatrix.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
            {twin.additional_assessed_skills?.map((comp) => (
              <div key={comp.skill_id} className="rounded-md border border-border p-3 text-xs space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-foreground">{comp.skill_name}</span>
                  <Badge variant={comp.verified_level > 0 ? 'success' : 'warning'}>
                    {comp.verified_level}%
                  </Badge>
                </div>
                <div className="text-[11px] text-muted-foreground">
                  {comp.confidence_label || 'Assessed'}
                  {typeof comp.raw_assessment_accuracy === 'number' &&
                    ` • Raw accuracy: ${comp.raw_assessment_accuracy}%`}
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {/* Competency Evolution History & Twin Evolution Replay */}
      <TwinEvolutionReplayCard
        snapshots={historyItems}
        isLoading={historyQuery.isLoading}
        isError={historyQuery.isError}
        onRetry={() => void historyQuery.refetch()}
        title="Competency & Compatibility History (Twin Evolution Replay)"
      />

      {/* Opportunity Radar (All Curated Roles Ranked) */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <Compass className="h-4 w-4 text-primary" />
            Opportunity Radar — Explainable Role Compatibility
          </CardTitle>
          <CardDescription>
            Deterministic fit across curated engineering roles (75% verified coverage, 15% claimed
            alignment, 10% interest alignment).
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-2">
          {twin.role_recommendations.map((rec) => (
            <div key={rec.role_slug} className="rounded-lg border border-border p-3.5 text-xs">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <div className="font-semibold text-foreground">{rec.role_title}</div>
                  <div className="text-[11px] text-muted-foreground">{rec.category}</div>
                </div>
                <span className="rounded bg-primary/10 px-2 py-0.5 font-mono text-xs font-bold text-primary">
                  {rec.compatibility_score}%
                </span>
              </div>
              <p className="mt-2 text-muted-foreground">{rec.explanation}</p>
              <div className="mt-2 flex flex-wrap gap-1.5 font-mono text-[10px] text-muted-foreground">
                <span>Verified: {rec.verified_coverage_pct}%</span>
                <span>• Claimed: {rec.claimed_alignment_pct}%</span>
                <span>• Matched: {rec.matched_skills.length}</span>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>
        </>
      )}

      {activeTab === 'proofvault' && (
      <div className="space-y-6">
        {/* Career Proof Portfolio Summary */}
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <CardTitle className="flex items-center gap-2 text-base">
                  <ShieldCheck className="h-4 w-4 text-primary" />
                  Career Proof Portfolio — Evidence-Backed Summary
                </CardTitle>
                <CardDescription>
                  Organizes assessment-verified skills separately from unverified projects, resume
                  mentions, and self-claims for interviews and academic reviews (internal record,
                  not an externally accredited certificate).
                </CardDescription>
              </div>
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => window.print()}
              >
                Print Portfolio View
              </Button>
            </div>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-2 text-xs">
            <div className="rounded-md border border-emerald-500/30 bg-emerald-500/5 p-3 space-y-1.5">
              <div className="font-semibold text-foreground">
                Verified Competencies ({twin.competencies.filter((c) => c.verified_level > 0).length})
              </div>
              {twin.competencies.filter((c) => c.verified_level > 0).length === 0 ? (
                <p className="text-muted-foreground">
                  No verified competencies yet. Complete Technical Assessments or InterviewLab.
                </p>
              ) : (
                <div className="flex flex-wrap gap-1.5">
                  {twin.competencies
                    .filter((c) => c.verified_level > 0)
                    .map((c) => (
                      <Badge key={c.skill_id} variant="success">
                        {c.skill_name}: {c.verified_level}% ({c.confidence_label || 'Verified'})
                      </Badge>
                    ))}
                </div>
              )}
            </div>
            <div className="rounded-md border border-amber-500/30 bg-amber-500/5 p-3 space-y-1.5">
              <div className="font-semibold text-foreground">
                Unverified / Pending Verification ({twin.competencies.filter((c) => c.verified_level === 0).length})
              </div>
              {twin.competencies.filter((c) => c.verified_level === 0).length === 0 ? (
                <p className="text-muted-foreground">No unverified-only claims pending.</p>
              ) : (
                <div className="flex flex-wrap gap-1.5">
                  {twin.competencies
                    .filter((c) => c.verified_level === 0)
                    .map((c) => (
                      <Badge key={c.skill_id} variant="warning">
                        {c.skill_name} ({c.verification_status})
                      </Badge>
                    ))}
                </div>
              )}
            </div>
          </CardContent>
        </Card>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Plus className="h-4 w-4 text-primary" />
              Add ProofVault Evidence
            </CardTitle>
            <CardDescription>
              Attach projects, certifications, or self-claims. Projects do not claim independent
              third-party verification.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleAddEvidence} className="space-y-3 text-xs">
              {formError && <div className="text-red-600 dark:text-red-400">{formError}</div>}
              <div className="space-y-1">
                <label htmlFor="evSkill" className="font-medium">
                  Skill Name
                </label>
                <input
                  id="evSkill"
                  required
                  value={skillName}
                  onChange={(e) => setSkillName(e.target.value)}
                  className="h-8 w-full rounded-md border border-input bg-background px-2.5"
                />
              </div>

              <div className="space-y-1">
                <label htmlFor="evSource" className="font-medium">
                  Evidence Category (Manual Claims)
                </label>
                <select
                  id="evSource"
                  value={source}
                  onChange={(e) => {
                    setSource(e.target.value as ManualEvidenceSource);
                    setFormError(null);
                  }}
                  className="h-8 w-full rounded-md border border-input bg-background px-2"
                >
                  <option value="Project-supported">Project Evidence (Unverified Claim)</option>
                  <option value="Certification">Certification Evidence (Unverified Claim)</option>
                  <option value="Self-reported">Self-Reported Skill (Self-Assessment)</option>
                </select>
                <p className="text-[11px] text-muted-foreground">
                  Assessment-supported and Interview-supported evidence are recorded automatically when
                  you complete AptiCore, Technical Assessments, or InterviewLab.
                </p>
              </div>

              {source === 'Project-supported' && (
                <>
                  <div className="space-y-1">
                    <label htmlFor="evTitle" className="font-medium">
                      Project Title
                    </label>
                    <input
                      id="evTitle"
                      required
                      value={artifactTitle}
                      onChange={(e) => setArtifactTitle(e.target.value)}
                      placeholder="e.g., FastAPI REST Service with Pytest Suite"
                      className="h-8 w-full rounded-md border border-input bg-background px-2.5"
                    />
                  </div>
                  <div className="space-y-1">
                    <label htmlFor="evDesc" className="font-medium">
                      Project Description
                    </label>
                    <textarea
                      id="evDesc"
                      required
                      rows={3}
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      placeholder="Describe architecture, what you built, and tests implemented..."
                      className="w-full rounded-md border border-input bg-background p-2 text-xs"
                    />
                  </div>
                  <div className="space-y-1">
                    <label htmlFor="evUrl" className="font-medium">
                      Repository URL (optional)
                    </label>
                    <input
                      id="evUrl"
                      value={artifactUrl}
                      onChange={(e) => setArtifactUrl(e.target.value)}
                      placeholder="https://github.com/..."
                      className="h-8 w-full rounded-md border border-input bg-background px-2.5"
                    />
                  </div>
                </>
              )}

              {source === 'Certification' && (
                <>
                  <div className="space-y-1">
                    <label htmlFor="evTitle" className="font-medium">
                      Certification Title
                    </label>
                    <input
                      id="evTitle"
                      required
                      value={artifactTitle}
                      onChange={(e) => setArtifactTitle(e.target.value)}
                      placeholder="e.g., AWS Certified Cloud Practitioner"
                      className="h-8 w-full rounded-md border border-input bg-background px-2.5"
                    />
                  </div>
                  <div className="space-y-1">
                    <label htmlFor="evIssuer" className="font-medium">
                      Issuing Organization
                    </label>
                    <input
                      id="evIssuer"
                      required
                      value={issuingOrganization}
                      onChange={(e) => setIssuingOrganization(e.target.value)}
                      placeholder="e.g., Amazon Web Services, Coursera, Cisco"
                      className="h-8 w-full rounded-md border border-input bg-background px-2.5"
                    />
                  </div>
                  <div className="space-y-1">
                    <label htmlFor="evUrl" className="font-medium">
                      Credential URL (optional)
                    </label>
                    <input
                      id="evUrl"
                      value={artifactUrl}
                      onChange={(e) => setArtifactUrl(e.target.value)}
                      placeholder="https://www.credly.com/..."
                      className="h-8 w-full rounded-md border border-input bg-background px-2.5"
                    />
                  </div>
                </>
              )}

              {source === 'Self-reported' && (
                <>
                  <div className="space-y-1">
                    <label htmlFor="evTitle" className="font-medium">
                      Practice / Learning Context
                    </label>
                    <input
                      id="evTitle"
                      required
                      value={artifactTitle}
                      onChange={(e) => setArtifactTitle(e.target.value)}
                      placeholder="e.g., Coursework and personal practice"
                      className="h-8 w-full rounded-md border border-input bg-background px-2.5"
                    />
                  </div>
                  <div className="space-y-1">
                    <label htmlFor="evScore" className="font-medium">
                      Self-Assessed Proficiency — Unverified ({proficiency}%)
                    </label>
                    <input
                      id="evScore"
                      type="range"
                      min={10}
                      max={100}
                      value={proficiency}
                      onChange={(e) => setProficiency(Number(e.target.value))}
                      className="mt-1 w-full accent-primary"
                    />
                    <p className="text-[11px] text-muted-foreground">
                      Self-assessment only. Does not count as measured or verified competency.
                    </p>
                  </div>
                </>
              )}

              <Button type="submit" size="sm" disabled={addMutation.isPending} className="w-full">
                <ShieldCheck className="h-3.5 w-3.5" />
                {addMutation.isPending ? 'Saving Claim...' : 'Record Unverified Claim in ProofVault'}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card className="lg:col-span-7">
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <CardTitle className="text-sm">Persisted ProofVault Records</CardTitle>
                <CardDescription>
                  Distinguishes calibrated system evaluations from unverified resume, project,
                  certification, and self-reported claims.
                </CardDescription>
              </div>
              <div className="flex flex-wrap gap-1.5">
                <Badge variant="success">Verified: {verifiedEvidenceCount}</Badge>
                <Badge variant="info">Unique Skills: {uniqueVerifiedSkillsCount}</Badge>
                {interviewEvalRecords.length > 0 && (
                  <Badge variant="info">Interview-Eval: {interviewEvalRecords.length}</Badge>
                )}
                {limitedCoverageCount > 0 && (
                  <Badge variant="neutral">Limited Coverage: {limitedCoverageCount}</Badge>
                )}
                {zeroScoreAssessedCount > 0 && (
                  <Badge variant="neutral">Assessed (0%): {zeroScoreAssessedCount}</Badge>
                )}
                <Badge variant="warning">Unverified Claims: {unverifiedEvidenceCount}</Badge>
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-2.5 text-xs">
            {evidenceList.length === 0 ? (
              <p className="py-6 text-center text-muted-foreground">
                No ProofVault entries yet. Add project evidence or complete an assessment.
              </p>
            ) : (
              evidenceList.map((ev) => {
                const isVerified = Boolean(ev.is_verified_source);
                const isMeasured = Boolean(ev.proficiency_is_measured);
                const recordedDate = new Date(ev.created_at).toLocaleDateString();
                const isConfirmingDel = confirmDeleteId === ev.id;
                const scoreText =
                  ev.evidence_source === 'Assessment-supported' && isVerified
                    ? ev.applies_to_technical_competency === false
                      ? `${ev.raw_accuracy_pct ?? ev.proficiency_score}% Raw AptiCore Accuracy (feeds Readiness Aptitude pillar)`
                      : typeof ev.raw_accuracy_pct === 'number'
                        ? `Calibrated Estimate: ${ev.calibrated_proficiency ?? ev.proficiency_score}% • Raw Score: ${ev.raw_accuracy_pct}%${ev.total_questions ? ` (${ev.correct_count ?? 0}/${ev.total_questions})` : ''}`
                        : `${ev.proficiency_score}% — ${ev.score_label || 'Measured assessment score'}`
                    : isMeasured
                      ? `${ev.proficiency_score}% — ${ev.score_label || 'Measured score'}`
                      : ev.evidence_source === 'Resume-mentioned'
                        ? ev.score_label || 'Resume-mentioned — Proficiency not assessed'
                        : ev.evidence_source === 'Self-reported'
                          ? `${ev.proficiency_score}% — ${ev.score_label || 'Self-reported proficiency — Unverified'}`
                          : ev.score_label || 'Unverified claim (no measured score)';
                return (
                  <div
                    key={ev.id}
                    className="flex flex-col gap-2 rounded-md border border-border p-3 sm:flex-row sm:items-start sm:justify-between"
                  >
                    <div className="min-w-0 flex-1 space-y-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="font-semibold text-foreground break-words">
                          {ev.skill_name}
                        </span>
                        <Badge variant={isVerified ? (ev.proficiency_score === 0 ? 'warning' : 'success') : 'warning'}>
                          {ev.verification_status ||
                            (isVerified ? 'Verified System Evidence' : 'Unverified Claim')}
                        </Badge>
                        <Badge variant="neutral">{ev.evidence_source}</Badge>
                        {ev.confidence_label && (
                          <Badge variant="neutral">
                            {ev.confidence_label}
                            {typeof ev.evidence_confidence === 'number' &&
                              ` (${Math.round(ev.evidence_confidence * 100)}%)`}
                          </Badge>
                        )}
                      </div>
                      <div className="text-[11px] font-medium text-primary break-words">
                        {scoreText}
                      </div>
                      <p className="break-words text-[11px] text-foreground/90">
                        Artifact: {ev.artifact_title} • Recorded: {recordedDate}
                      </p>
                      {ev.notes && (
                        <p className="break-words text-[11px] text-muted-foreground">{ev.notes}</p>
                      )}
                      {ev.score_explanation && (
                        <p className="break-words text-[10px] text-muted-foreground/90">
                          {ev.score_explanation}
                        </p>
                      )}
                      {ev.artifact_url && /^https?:\/\//i.test(ev.artifact_url) && (
                        <a
                          href={ev.artifact_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-block break-all text-[11px] font-medium text-primary hover:underline"
                        >
                          View attached URL
                        </a>
                      )}
                    </div>
                    {!isConfirmingDel ? (
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        aria-label={`Delete ${ev.artifact_title}`}
                        onClick={() => setConfirmDeleteId(ev.id)}
                        className="shrink-0 self-start"
                      >
                        <Trash2 className="h-3.5 w-3.5 text-muted-foreground hover:text-red-500" />
                      </Button>
                    ) : (
                      <div className="flex shrink-0 items-center gap-1 self-start rounded border border-red-500/40 bg-red-500/10 px-2 py-1 text-[11px]">
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          disabled={deleteMutation.isPending}
                          onClick={() => deleteMutation.mutate(ev.id)}
                          className="h-6 border-red-600 bg-red-600 px-2 text-[10px] text-white hover:bg-red-700 hover:text-white"
                        >
                          Confirm Delete
                        </Button>
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          onClick={() => setConfirmDeleteId(null)}
                          className="h-6 px-2 text-[10px]"
                        >
                          Cancel
                        </Button>
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </CardContent>
        </Card>
      </div>
      </div>
      )}
    </div>
  );
}
