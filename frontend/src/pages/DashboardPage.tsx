import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  AlertCircle,
  AreaChart as AreaChartIcon,
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  Compass,
  FileSearch,
  RefreshCw,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { PotentialDnaRadar } from '@/components/charts/PotentialDnaRadar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { useAuth } from '@/hooks/useAuth';
import { fetchDashboardState } from '@/services/authService';
import {
  fetchAssessmentHistory,
  fetchGrowthPulse,
  fetchMyTwin,
  fetchTwinHistory,
} from '@/services/twinService';
import type { PotentialDNAAxis } from '@/types/platform';

function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return 'Good morning';
  if (hour < 17) return 'Good afternoon';
  return 'Good evening';
}

export function DashboardPage() {
  const { user } = useAuth();
  const [expandedTraceId, setExpandedTraceId] = useState<string | null>(null);

  const stateQuery = useQuery({
    queryKey: ['my-dashboard-state'],
    queryFn: fetchDashboardState,
  });

  const twinQuery = useQuery({
    queryKey: ['my-live-twin', 'dashboard'],
    queryFn: () => fetchMyTwin(),
  });

  const growthQuery = useQuery({
    queryKey: ['growthpulse'],
    queryFn: fetchGrowthPulse,
  });

  const historyQuery = useQuery({
    queryKey: ['my-twin-history'],
    queryFn: fetchTwinHistory,
  });

  const attemptsQuery = useQuery({
    queryKey: ['assessment-history'],
    queryFn: fetchAssessmentHistory,
  });

  if (stateQuery.isLoading || twinQuery.isLoading || growthQuery.isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-20 w-full" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-28 w-full" />
          ))}
        </div>
        <div className="grid gap-6 lg:grid-cols-12">
          <Skeleton className="h-80 lg:col-span-6" />
          <Skeleton className="h-80 lg:col-span-6" />
        </div>
      </div>
    );
  }

  if (stateQuery.isError || twinQuery.isError || !stateQuery.data || !twinQuery.data) {
    return (
      <Card>
        <CardContent className="flex flex-col items-center gap-3 py-12 text-center">
          <AlertCircle className="h-8 w-8 text-red-500" />
          <p className="text-xs text-muted-foreground">
            Unable to load your dashboard metrics right now.
          </p>
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() => {
              void stateQuery.refetch();
              void twinQuery.refetch();
              void growthQuery.refetch();
            }}
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </Button>
        </CardContent>
      </Card>
    );
  }

  const state = stateQuery.data;
  const twin = twinQuery.data;
  const gp = growthQuery.data;
  const attempts = attemptsQuery.data ?? [];
  const snapshots = historyQuery.data ?? [];

  const targetRec = twin.role_recommendations.find(
    (r) => r.role_slug === twin.target_role_slug,
  );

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

  const roleChartData = twin.role_recommendations.slice(0, 5).map((r) => ({
    role: r.role_title.replace(' Engineer', '').replace(' Developer', ''),
    compatibility: r.compatibility_score,
  }));

  const growthChartData = snapshots.map((s, idx) => ({
    event: `#${idx + 1}`,
    compatibility: s.compatibility_score,
    verifiedSkills: s.verified_skills_count,
    roleTitle: s.target_role_title,
  }));
  const hasMixedRolesInGrowth = new Set(snapshots.map((s) => s.target_role_slug)).size > 1;

  const masteredCount = twin.competencies.filter((c) => c.verified_level >= 65).length;

  return (
    <div className="space-y-6">
      {/* Greeting & Quick Actions */}
      <div className="flex flex-col gap-4 rounded-xl border border-border bg-card p-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight text-foreground">
            {getGreeting()}, {user?.full_name ?? state.full_name}
          </h1>
          <p className="mt-1 text-xs text-muted-foreground sm:text-sm">
            Target Role:{' '}
            <span className="font-semibold text-foreground">{twin.target_role_title}</span>
            {!state.onboarding_completed && ' • Finish onboarding to personalize your Twin'}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button asChild size="sm" variant="outline">
            <Link to="/career-prep?tab=resumelens">
              <FileSearch className="h-3.5 w-3.5" />
              Analyze Resume
            </Link>
          </Button>
          <Button asChild size="sm" variant="outline">
            <Link to="/assessments?tab=technical">
              <ClipboardCheck className="h-3.5 w-3.5" />
              Take Assessment
            </Link>
          </Button>
          <Button asChild size="sm">
            <Link to="/twin-core?tab=explorer">
              <Compass className="h-3.5 w-3.5" />
              Explore Careers
            </Link>
          </Button>
        </div>
      </div>

      {/* New-User Empty State / Onboarding Guidance */}
      {(!state.onboarding_completed || !state.has_sufficient_evidence) && (
        <Card className="border-primary/30 bg-primary/5">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Activate Your Evidence-Backed Career Twin</CardTitle>
            <CardDescription>
              Your readiness score stays withheld until you verify at least one skill through
              assessments, projects, or interviews.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3 pt-1 sm:grid-cols-3">
            <Link
              to="/onboarding"
              className="rounded-lg border border-border bg-card p-3 text-xs transition-colors hover:border-primary/40"
            >
              <div className="font-semibold text-foreground">
                1. {state.onboarding_completed ? 'Review Profile' : 'Complete Onboarding'}
              </div>
              <p className="mt-1 text-muted-foreground">
                Set your target role, interests, and weekly learning pace.
              </p>
            </Link>
            <Link
              to="/career-prep?tab=resumelens"
              className="rounded-lg border border-border bg-card p-3 text-xs transition-colors hover:border-primary/40"
            >
              <div className="font-semibold text-foreground">2. Upload Resume</div>
              <p className="mt-1 text-muted-foreground">
                Extract skills and clarity diagnostics in ResumeLens.
              </p>
            </Link>
            <Link
              to="/assessments?tab=technical"
              className="rounded-lg border border-border bg-card p-3 text-xs transition-colors hover:border-primary/40"
            >
              <div className="font-semibold text-foreground">3. Verify Skills</div>
              <p className="mt-1 text-muted-foreground">
                Pass a diagnostic or attach ProofVault project evidence.
              </p>
            </Link>
          </CardContent>
        </Card>
      )}

      {/* KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-1">
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>Career Readiness Index</span>
              <TrendingUp className="h-4 w-4 text-primary" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="font-mono text-2xl font-bold text-foreground">
              {gp?.overall_readiness_index !== null && gp?.overall_readiness_index !== undefined
                ? `${gp.overall_readiness_index}%`
                : 'Withheld'}
            </div>
            <p className="mt-1 text-[11px] text-muted-foreground">
              {gp?.sufficient_for_overall_score
                ? 'Weighted internal readiness metric'
                : 'Needs 2+ evidence categories'}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-1">
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>Pillar Coverage</span>
              <CheckCircle2 className="h-4 w-4 text-sky-600 dark:text-sky-400" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="font-mono text-2xl font-bold text-foreground">
              {gp?.evidence_coverage_pct ?? 0}%
            </div>
            <p className="mt-1 text-[11px] text-muted-foreground">
              Role Skill Cov: {gp?.skill_verification_coverage_pct ?? 0}% • {state.assessments_completed} tests
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-1">
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>Unique Verified Skills</span>
              <ShieldCheck className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="font-mono text-2xl font-bold text-foreground">
              {gp?.unique_verified_skills_count ?? twin.competencies.filter((c) => c.verified_level > 0).length}
            </div>
            <p className="mt-1 text-[11px] text-muted-foreground">
              {state.verified_skills_count} proof record(s) • {masteredCount} mastered
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-1">
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>Target Role Compatibility</span>
              <Compass className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="font-mono text-2xl font-bold text-foreground">
              {targetRec ? `${targetRec.compatibility_score}%` : '—'}
            </div>
            <p className="mt-1 truncate text-[11px] text-muted-foreground">
              {twin.target_role_title}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Potential DNA Radar + Skill Gap Heatmap */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <CardHeader>
            <CardTitle>Potential DNA Competency Radar</CardTitle>
            <CardDescription>
              Claimed skills versus verified evidence against {twin.target_role_title} targets.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {radarAxes.length < 3 ? (
              <div className="py-12 text-center text-xs text-muted-foreground">
                Add skills during onboarding or upload a resume to populate your Potential DNA
                radar.
              </div>
            ) : (
              <PotentialDnaRadar axes={radarAxes} />
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-6">
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <div>
                <CardTitle>Skill Gap Heatmap</CardTitle>
                <CardDescription>
                  Intensity indicates gap magnitude for {twin.target_role_title}.
                </CardDescription>
              </div>
              <Link
                to="/twin-core?tab=explorer"
                className="text-xs font-medium text-primary hover:underline"
              >
                Full Matrix
              </Link>
            </div>
          </CardHeader>
          <CardContent className="space-y-3">
            {twin.gap_matrix.length === 0 ? (
              <div className="py-10 text-center text-xs text-emerald-600 dark:text-emerald-400">
                All required skills meet or exceed target benchmarks.
              </div>
            ) : (
              <div className="grid gap-2.5 sm:grid-cols-2">
                {twin.gap_matrix.slice(0, 8).map((gap) => {
                  const pct = Math.min(100, Math.round((gap.current_verified / gap.required_level) * 100));
                  const severityClass =
                    gap.gap_magnitude >= 50
                      ? 'border-red-500/35 bg-red-500/10'
                      : gap.gap_magnitude >= 25
                        ? 'border-amber-500/35 bg-amber-500/10'
                        : 'border-emerald-500/30 bg-emerald-500/5';
                  return (
                    <div key={gap.skill_id} className={`rounded-lg border p-3 text-xs ${severityClass}`}>
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-foreground">{gap.skill_name}</span>
                        <span className="font-mono text-[11px] font-semibold">
                          -{gap.gap_magnitude}%
                        </span>
                      </div>
                      <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-background/70">
                        <div
                          className="h-full rounded-full bg-primary"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                      <div className="mt-1.5 flex justify-between font-mono text-[10px] text-muted-foreground">
                        <span>Verified {gap.current_verified}%</span>
                        <span>Target {gap.required_level}%</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Career Compatibility Comparisons + NextMove Recommendations */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>Career Compatibility Comparisons</CardTitle>
                <CardDescription>Top 5 aligned roles from Opportunity Radar.</CardDescription>
              </div>
              <Link
                to="/twin-core?tab=explorer"
                className="text-xs font-medium text-primary hover:underline"
              >
                Compare All 15
              </Link>
            </div>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={roleChartData} layout="vertical" margin={{ left: 16, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="role" width={115} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="compatibility" name="Compatibility %" fill="#4F46E5" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card className="lg:col-span-6">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>NextMove Recommendations</CardTitle>
                <CardDescription>Prioritized by role weight, gap, prerequisites, and effort.</CardDescription>
              </div>
              <Link to="/pathforge" className="text-xs font-medium text-primary hover:underline">
                Open PathForge
              </Link>
            </div>
          </CardHeader>
          <CardContent className="space-y-2.5 text-xs">
            {twin.next_moves.length === 0 ? (
              <p className="py-8 text-center text-muted-foreground">
                No open skill gaps for {twin.target_role_title}. Explore another target role or run
                FutureLab scenarios.
              </p>
            ) : (
              twin.next_moves.slice(0, 4).map((move, idx) => {
                const isTraceOpen = expandedTraceId === move.skill_id;
                const trace = move.decision_trace;
                return (
                  <div
                    key={move.skill_id}
                    className="rounded-lg border border-border p-3 space-y-2"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="space-y-0.5">
                        <div className="font-semibold text-foreground">
                          #{idx + 1} {move.action_title}
                        </div>
                        <p className="text-[11px] text-muted-foreground">{move.rationale}</p>
                      </div>
                      <Badge variant={move.prerequisites_met ? 'success' : 'warning'}>
                        ~{move.estimated_effort_hours}h
                      </Badge>
                    </div>
                    {trace && (
                      <div className="pt-0.5">
                        <button
                          type="button"
                          onClick={() =>
                            setExpandedTraceId(isTraceOpen ? null : move.skill_id)
                          }
                          className="text-[11px] font-medium text-primary hover:underline"
                        >
                          {isTraceOpen ? 'Hide Career Decision Trace' : 'Why Recommended (Decision Trace)'}
                        </button>
                        {isTraceOpen && (
                          <div className="mt-2 space-y-1 rounded border border-border/80 bg-muted/30 p-2.5 text-[11px] text-muted-foreground">
                            <div>
                              <strong className="text-foreground">Gap Addressed:</strong>{' '}
                              {trace.skill_gap_addressed}
                            </div>
                            <div>
                              <strong className="text-foreground">Current Evidence:</strong>{' '}
                              {trace.supporting_evidence.join('; ')}
                            </div>
                            <div>
                              <strong className="text-foreground">Expected Direction:</strong>{' '}
                              {trace.expected_direction}
                            </div>
                            <div>
                              <strong className="text-foreground">How to Verify:</strong>{' '}
                              {trace.how_to_verify}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </CardContent>
        </Card>
      </div>

      {/* Career Growth History + Recent Assessment Activity */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <AreaChartIcon className="h-4 w-4 text-primary" />
              Career Growth History
            </CardTitle>
            <CardDescription>
              Chronological compatibility trajectory updated as new evidence enters ProofVault.
              {hasMixedRolesInGrowth &&
                ' Note: trajectory includes historical target-role changes.'}
            </CardDescription>
          </CardHeader>
          <CardContent>
            {growthChartData.length === 0 ? (
              <div className="py-10 text-center text-xs text-muted-foreground">
                No growth snapshots recorded yet. Complete an assessment or upload a resume to begin
                tracking.
              </div>
            ) : (
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={growthChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                    <XAxis dataKey="event" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Area
                      type="monotone"
                      dataKey="compatibility"
                      name="Role Compatibility %"
                      stroke="#4F46E5"
                      fill="#4F46E5"
                      fillOpacity={0.18}
                      strokeWidth={2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-base">Recent Assessment Activity</CardTitle>
              <Link
                to="/assessments?tab=technical"
                className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
              >
                New Test
                <ArrowRight className="h-3 w-3" />
              </Link>
            </div>
          </CardHeader>
          <CardContent className="space-y-2.5 text-xs">
            {attempts.length === 0 ? (
              <div className="py-10 text-center text-muted-foreground">
                No completed assessments yet. Take AptiCore or a Technical Assessment to verify your
                skills.
              </div>
            ) : (
              attempts.slice(0, 5).map((attempt) => (
                <div
                  key={attempt.id}
                  className="flex items-center justify-between rounded-md border border-border px-3 py-2.5"
                >
                  <div>
                    <div className="font-semibold capitalize text-foreground">
                      {attempt.track === 'apticore' ? 'AptiCore Diagnostic' : 'Technical Assessment'}
                    </div>
                    <div className="text-[11px] text-muted-foreground">
                      {attempt.correct_count}/{attempt.total_questions} correct •{' '}
                      {attempt.created_at.slice(0, 10)}
                    </div>
                  </div>
                  <Badge variant={attempt.accuracy_pct >= 70 ? 'success' : 'warning'}>
                    {attempt.accuracy_pct}%
                  </Badge>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
