import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import {
  AlertCircle,
  ArrowRight,
  Award,
  BarChart3,
  ClipboardCheck,
  RotateCcw,
  Route,
  Scale,
  Sparkles,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { parseApiError } from '@/lib/apiErrors';
import { compareFutureLabDecisions, fetchSkillCatalog } from '@/services/twinService';
import type { DecisionScenarioInput, LiveTwinResponse } from '@/types/modules';

interface CareerDecisionComparatorProps {
  targetRoleSlug: string;
  twin: LiveTwinResponse | undefined;
  twinLoading: boolean;
}

interface EditableScenario {
  label: string;
  skill_id: string;
  target_proficiency: number;
  estimated_learning_hours: string;
}

export function CareerDecisionComparator({
  targetRoleSlug,
  twin,
  twinLoading,
}: CareerDecisionComparatorProps) {
  const skillsQuery = useQuery({
    queryKey: ['skill-catalog'],
    queryFn: fetchSkillCatalog,
    staleTime: 300000,
  });

  const skillOptions = useMemo(() => skillsQuery.data?.skills ?? [], [skillsQuery.data?.skills]);

  const buildDefaultScenarios = (liveTwin: LiveTwinResponse | undefined): EditableScenario[] => {
    const topGaps = liveTwin?.gap_matrix ?? [];
    const fallbackIds = ['rest-apis', 'dsa', 'sql'];
    const labels = ['Scenario A', 'Scenario B', 'Scenario C'];
    return labels.map((label, idx) => {
      const gap = topGaps[idx];
      return {
        label,
        skill_id: gap?.skill_id ?? fallbackIds[idx],
        target_proficiency: gap ? Math.max(gap.required_level, gap.current_verified) : 80,
        estimated_learning_hours: idx === 0 ? '15' : idx === 1 ? '20' : '12',
      };
    });
  };

  const [scenarios, setScenarios] = useState<EditableScenario[]>(() => buildDefaultScenarios(twin));
  const [validationError, setValidationError] = useState<string | null>(null);
  const [initializedForRole, setInitializedForRole] = useState<string>('');

  useEffect(() => {
    if (twin && twin.target_role_slug && initializedForRole !== twin.target_role_slug) {
      setScenarios(buildDefaultScenarios(twin));
      setInitializedForRole(twin.target_role_slug);
      setValidationError(null);
    }
  }, [twin, initializedForRole]);

  const compareMutation = useMutation({
    mutationFn: compareFutureLabDecisions,
  });

  const compBySkillId = useMemo(() => {
    const map = new Map<string, { verified: number; claimed: number; assessed: boolean }>();
    for (const c of twin?.competencies ?? []) {
      map.set(c.skill_id, {
        verified: c.verified_level,
        claimed: c.claimed_level,
        assessed: Boolean(c.is_assessed),
      });
    }
    return map;
  }, [twin?.competencies]);

  const targetRec = useMemo(
    () => twin?.role_recommendations.find((r) => r.role_slug === targetRoleSlug),
    [twin?.role_recommendations, targetRoleSlug],
  );

  const updateScenario = (idx: number, patch: Partial<EditableScenario>) => {
    setScenarios((prev) => prev.map((sc, i) => (i === idx ? { ...sc, ...patch } : sc)));
    setValidationError(null);
  };

  const handleCompare = () => {
    setValidationError(null);
    const payloadScenarios: DecisionScenarioInput[] = [];
    for (const sc of scenarios) {
      if (!sc.skill_id.trim()) {
        setValidationError(`Select a skill for ${sc.label}.`);
        return;
      }
      const rawHours = sc.estimated_learning_hours.trim();
      if (rawHours === '') {
        setValidationError(
          `Estimated learning hours for ${sc.label} is required (enter a number from 0 to 500).`,
        );
        return;
      }
      const hours = Number(rawHours);
      if (!Number.isFinite(hours) || hours < 0 || hours > 500) {
        setValidationError(
          `Estimated learning hours for ${sc.label} must be a finite number between 0 and 500.`,
        );
        return;
      }
      if (
        !Number.isFinite(sc.target_proficiency) ||
        sc.target_proficiency < 0 ||
        sc.target_proficiency > 100
      ) {
        setValidationError(`Target proficiency for ${sc.label} must be between 0 and 100.`);
        return;
      }
      payloadScenarios.push({
        scenario_label: sc.label,
        skill_id: sc.skill_id,
        target_proficiency: Math.round(sc.target_proficiency),
        estimated_learning_hours: hours,
      });
    }

    compareMutation.mutate({
      target_role_slug: targetRoleSlug,
      scenarios: payloadScenarios,
    });
  };

  const result = compareMutation.data;
  const allZeroHours =
    Boolean(result?.scenarios.length) &&
    (result?.scenarios.every((sc) => sc.estimated_learning_hours <= 0) ?? false);
  const chartData = (result?.scenarios ?? []).map((sc) => ({
    name: `${sc.scenario_label}: ${sc.skill_name.split(' ')[0]}`,
    baseline: sc.current_role_compatibility,
    simulated: sc.simulated_role_compatibility,
    gain: sc.compatibility_gain_pts,
  }));

  return (
    <div className="space-y-6">
      {/* Baseline Card */}
      <Card>
        <CardContent className="flex flex-col gap-3 py-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="space-y-0.5">
            <div className="flex flex-wrap items-center gap-2">
              <Scale className="h-4 w-4 text-primary" />
              <span className="text-sm font-semibold text-foreground">
                Current Compatibility Baseline — {twin?.target_role_title ?? targetRoleSlug}
              </span>
              <Badge variant="info">Hypothetical Comparison</Badge>
            </div>
            <p className="text-xs text-muted-foreground">
              {twinLoading
                ? 'Loading live Digital Twin baseline...'
                : 'Uses the exact deterministic Twin compatibility formula. Learning hours are strictly your own estimates.'}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <div className="rounded-md border border-border bg-muted/30 px-3 py-1.5 text-center">
              <div className="text-[10px] text-muted-foreground">Current Fit</div>
              <div className="font-mono text-base font-bold text-foreground">
                {targetRec ? `${targetRec.compatibility_score}%` : '—'}
              </div>
            </div>
            <div className="rounded-md border border-border bg-muted/30 px-3 py-1.5 text-center">
              <div className="text-[10px] text-muted-foreground">Verified Cov.</div>
              <div className="font-mono text-base font-bold text-primary">
                {targetRec ? `${targetRec.verified_coverage_pct}%` : '—'}
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Three Editable Scenario Cards */}
      <div className="grid gap-4 lg:grid-cols-3">
        {scenarios.map((sc, idx) => {
          const cur = compBySkillId.get(sc.skill_id);
          const curVerified = cur?.verified ?? 0;
          const rawHours = sc.estimated_learning_hours.trim();
          const hoursNum = rawHours === '' ? Number.NaN : Number(rawHours);
          return (
            <Card key={sc.label}>
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between gap-2">
                  <CardTitle className="text-sm">{sc.label}</CardTitle>
                  <Badge variant={cur?.assessed ? 'info' : 'neutral'}>
                    {cur?.assessed ? `Verified: ${curVerified}%` : 'Not Assessed (0%)'}
                  </Badge>
                </div>
                <CardDescription className="text-[11px]">
                  Choose a skill, target level, and your estimated study hours.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3 text-xs">
                <div className="space-y-1">
                  <label htmlFor={`comp-skill-${idx}`} className="font-medium">
                    Skill
                  </label>
                  <select
                    id={`comp-skill-${idx}`}
                    aria-label={`${sc.label} skill`}
                    value={sc.skill_id}
                    onChange={(e) => updateScenario(idx, { skill_id: e.target.value })}
                    className="h-8 w-full rounded-md border border-input bg-background px-2 text-xs"
                  >
                    {skillOptions.length === 0 && <option value={sc.skill_id}>{sc.skill_id}</option>}
                    {skillOptions.map((sk) => (
                      <option key={sk.id} value={sk.id}>
                        {sk.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1">
                  <div className="flex justify-between">
                    <label htmlFor={`comp-target-${idx}`} className="font-medium">
                      Target Proficiency (%)
                    </label>
                    <span className="font-mono text-primary">{sc.target_proficiency}%</span>
                  </div>
                  <input
                    id={`comp-target-${idx}`}
                    aria-label={`${sc.label} target proficiency`}
                    type="range"
                    min={0}
                    max={100}
                    step={5}
                    value={sc.target_proficiency}
                    onChange={(e) =>
                      updateScenario(idx, { target_proficiency: Number(e.target.value) })
                    }
                    className="w-full accent-primary"
                  />
                  {sc.target_proficiency <= curVerified && (
                    <p className="text-[10px] text-amber-600 dark:text-amber-400">
                      Target is at or below current verified level ({curVerified}%).
                    </p>
                  )}
                </div>

                <div className="space-y-1">
                  <label htmlFor={`comp-hours-${idx}`} className="font-medium">
                    Your Estimated Learning Hours
                  </label>
                  <input
                    id={`comp-hours-${idx}`}
                    aria-label={`${sc.label} estimated learning hours`}
                    type="number"
                    min={0}
                    max={500}
                    step="any"
                    value={sc.estimated_learning_hours}
                    onChange={(e) =>
                      updateScenario(idx, { estimated_learning_hours: e.target.value })
                    }
                    className="h-8 w-full rounded-md border border-input bg-background px-2.5 text-xs"
                  />
                  {Number.isFinite(hoursNum) && hoursNum === 0 && (
                    <p className="text-[10px] text-muted-foreground">
                      0h allowed for compatibility simulation; excluded from gain/hour ranking (N/A (0h)).
                    </p>
                  )}
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Action Bar */}
      <div className="flex flex-wrap items-center gap-2">
        <Button
          type="button"
          onClick={handleCompare}
          disabled={compareMutation.isPending || twinLoading}
        >
          <Scale className="h-3.5 w-3.5" />
          {compareMutation.isPending ? 'Comparing Scenarios...' : 'Compare Scenarios'}
        </Button>
        <Button
          type="button"
          variant="outline"
          onClick={() => {
            setScenarios(buildDefaultScenarios(twin));
            setValidationError(null);
            compareMutation.reset();
          }}
        >
          <RotateCcw className="h-3.5 w-3.5" />
          Reset Scenarios
        </Button>
      </div>

      {validationError && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-md border border-red-500/40 bg-red-500/10 px-3 py-2 text-xs text-red-700 dark:text-red-300"
        >
          <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>{validationError}</span>
        </div>
      )}

      {compareMutation.isError && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-md border border-red-500/40 bg-red-500/10 px-3 py-2 text-xs text-red-700 dark:text-red-300"
        >
          <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>
            {parseApiError(compareMutation.error, 'Could not compare career scenarios.').message}
          </span>
        </div>
      )}

      {/* Results */}
      {!result ? (
        <Card className="border-dashed">
          <CardContent className="py-10 text-center text-xs text-muted-foreground">
            Adjust Scenarios A, B, and C above with your own study-hour estimates and click{' '}
            <strong>Compare Scenarios</strong> to rank hypothetical ROI (compatibility points per
            hour) without altering ProofVault or your Twin.
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-5">
          {/* Recommended Decision & Explainable Reasoning Panel */}
          <Card className="border-primary/35 bg-primary/5">
            <CardHeader className="pb-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                  {result.recommended_scenario_labels.length > 0 ? (
                    <Award className="h-4 w-4 text-primary" />
                  ) : (
                    <Sparkles className="h-4 w-4 text-amber-500" />
                  )}
                  <span>
                    {result.is_tie
                      ? 'Tied Top Hypothetical Options'
                      : result.recommended_scenario_labels.length === 1
                        ? 'Recommended Hypothetical Focus'
                        : allZeroHours
                          ? 'Positive Study Hours Required for Ranking'
                          : 'No Positive Gain-per-Hour Winner'}
                  </span>
                </CardTitle>
                <Badge variant="info">Non-Mutating • Hypothetical Only</Badge>
              </div>
              <CardDescription className="text-xs font-medium text-foreground">
                {result.decision_summary}
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-3 text-xs sm:grid-cols-2">
              <div className="rounded-md border border-border bg-card p-3 space-y-1">
                <div className="font-semibold text-foreground">Why Ranked First</div>
                <p className="text-muted-foreground">{result.explainable_reasoning.why_ranked_first}</p>
              </div>
              <div className="rounded-md border border-border bg-card p-3 space-y-1">
                <div className="font-semibold text-foreground">Requirements Addressed</div>
                <p className="text-muted-foreground">
                  {result.explainable_reasoning.requirements_addressed}
                </p>
              </div>
              <div className="rounded-md border border-border bg-card p-3 space-y-1">
                <div className="font-semibold text-foreground">Prerequisite Considerations</div>
                <p className="text-muted-foreground">
                  {result.explainable_reasoning.prerequisite_considerations}
                </p>
              </div>
              <div className="rounded-md border border-border bg-card p-3 space-y-1">
                <div className="font-semibold text-foreground">How to Validate &amp; Limits</div>
                <p className="text-muted-foreground">
                  {result.explainable_reasoning.validation_plan}
                </p>
                <p className="pt-1 text-[10px] text-amber-700 dark:text-amber-300">
                  {result.explainable_reasoning.simulation_limitation}
                </p>
              </div>
            </CardContent>
          </Card>

          {/* Comparative Horizontal Bar Chart */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-2 text-sm">
                <BarChart3 className="h-4 w-4 text-primary" />
                Comparative Role Compatibility Chart (Baseline vs. Simulated)
              </CardTitle>
              <CardDescription className="text-[11px]">
                Hypothetical compatibility against {result.target_role_title} — not an employment
                probability.
              </CardDescription>
            </CardHeader>
            <CardContent className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} layout="vertical" margin={{ left: 20, right: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <YAxis type="category" dataKey="name" width={130} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar
                    dataKey="baseline"
                    name="Current Fit %"
                    fill="#94A3B8"
                    radius={[0, 4, 4, 0]}
                  />
                  <Bar
                    dataKey="simulated"
                    name="Simulated Fit %"
                    fill="#4F46E5"
                    radius={[0, 4, 4, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          {/* Gain & Effort Comparison Table */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">Compatibility Gain &amp; Effort Comparison Table</CardTitle>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full min-w-[760px] text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-border text-[11px] text-muted-foreground">
                    <th className="py-2 pr-3">Rank</th>
                    <th className="py-2 pr-3">Scenario &amp; Skill</th>
                    <th className="py-2 pr-3">Current → Target</th>
                    <th className="py-2 pr-3">Est. Hours</th>
                    <th className="py-2 pr-3">Current → Sim Fit</th>
                    <th className="py-2 pr-3">Gain (pts)</th>
                    <th className="py-2 pr-3">Gain / Hour</th>
                    <th className="py-2 pr-3">Prerequisites</th>
                    <th className="py-2">Next Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {result.scenarios.map((sc) => (
                    <tr
                      key={`${sc.scenario_label}-${sc.skill_id}`}
                      className={sc.is_tied_top ? 'bg-primary/5' : undefined}
                    >
                      <td className="py-2.5 pr-3 font-mono font-bold">
                        {sc.rank !== null ? (
                          <>
                            #{sc.rank}
                            {sc.is_tied_top && (
                              <span className="ml-1 rounded bg-primary/15 px-1 py-0.5 text-[9px] text-primary">
                                TOP
                              </span>
                            )}
                          </>
                        ) : (
                          <span className="text-muted-foreground" title={sc.ranking_note}>
                            —
                            <span className="ml-1 block text-[9px] font-normal text-amber-600 dark:text-amber-400">
                              Excluded (0h)
                            </span>
                          </span>
                        )}
                      </td>
                      <td className="py-2.5 pr-3">
                        <div className="font-semibold text-foreground">{sc.scenario_label}</div>
                        <div className="text-[11px] text-muted-foreground">{sc.skill_name}</div>
                      </td>
                      <td className="py-2.5 pr-3 font-mono">
                        {sc.current_verified_proficiency}% → {sc.target_proficiency}%
                      </td>
                      <td className="py-2.5 pr-3 font-mono">{sc.estimated_learning_hours}h</td>
                      <td className="py-2.5 pr-3 font-mono">
                        {sc.current_role_compatibility}% →{' '}
                        <strong className="text-primary">{sc.simulated_role_compatibility}%</strong>
                      </td>
                      <td className="py-2.5 pr-3 font-mono font-semibold text-emerald-600 dark:text-emerald-400">
                        {sc.compatibility_gain_pts > 0 ? `+${sc.compatibility_gain_pts}` : sc.compatibility_gain_pts}
                      </td>
                      <td className="py-2.5 pr-3 font-mono">
                        {sc.gain_per_hour !== null ? (
                          `${sc.gain_per_hour.toFixed(3)} pts/h`
                        ) : (
                          <span className="text-amber-600 dark:text-amber-400">N/A (0h)</span>
                        )}
                      </td>
                      <td className="py-2.5 pr-3">
                        <Badge variant={sc.prerequisites_met ? 'success' : 'warning'}>
                          {sc.prerequisites_met
                            ? 'Met'
                            : `Missing: ${sc.missing_prerequisites.join(', ')}`}
                        </Badge>
                      </td>
                      <td className="py-2.5">
                        <div className="flex flex-wrap gap-1.5">
                          <Link
                            to={sc.pathforge_url}
                            className="inline-flex items-center gap-1 rounded border border-border px-2 py-0.5 text-[10px] font-medium text-primary hover:bg-primary/10"
                          >
                            <Route className="h-3 w-3" />
                            PathForge
                          </Link>
                          <Link
                            to={sc.assessment_url}
                            className="inline-flex items-center gap-1 rounded border border-border px-2 py-0.5 text-[10px] font-medium text-primary hover:bg-primary/10"
                          >
                            <ClipboardCheck className="h-3 w-3" />
                            Assess
                            <ArrowRight className="h-2.5 w-2.5" />
                          </Link>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mt-3 text-[11px] text-muted-foreground">{result.disclaimer}</p>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
