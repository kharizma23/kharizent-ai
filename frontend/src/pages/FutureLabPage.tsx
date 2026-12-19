import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import { FlaskConical, Info, RotateCcw } from 'lucide-react';
import { SkillGenomePreview } from '@/components/charts/SkillGenomePreview';
import { CareerDecisionComparator } from '@/components/futurelab/CareerDecisionComparator';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { parseApiError } from '@/lib/apiErrors';
import { fetchCareerCatalog, fetchMyTwin, runFutureLab } from '@/services/twinService';

const SANDBOX_SKILLS = [
  { id: 'python', label: 'Python' },
  { id: 'fastapi', label: 'FastAPI' },
  { id: 'rest-apis', label: 'REST API Design' },
  { id: 'sql', label: 'SQL & Relational Databases' },
  { id: 'mongodb', label: 'MongoDB & NoSQL' },
  { id: 'dsa', label: 'Data Structures & Algorithms' },
  { id: 'testing', label: 'Automated Testing' },
  { id: 'ml', label: 'Machine Learning' },
];

export function FutureLabPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const rawTab = searchParams.get('tab');
  const activeTab: 'simulator' | 'comparator' | 'genome' =
    rawTab === 'genome' ? 'genome' : rawTab === 'comparator' ? 'comparator' : 'simulator';
  const [targetRole, setTargetRole] = useState('backend-engineer');
  const [hypothetical, setHypothetical] = useState<Record<string, number>>({
    python: 85,
    sql: 80,
    fastapi: 80,
  });

  const rolesQuery = useQuery({
    queryKey: ['career-catalog-roles'],
    queryFn: fetchCareerCatalog,
  });

  const twinQuery = useQuery({
    queryKey: ['my-live-twin', targetRole],
    queryFn: () => fetchMyTwin(targetRole),
  });

  const simMutation = useMutation({
    mutationFn: runFutureLab,
  });

  const handleSimulate = () => {
    simMutation.mutate({
      target_role_slug: targetRole,
      hypothetical_skills: hypothetical,
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl font-bold tracking-tight">
              FutureLab & SkillGenome
            </h1>
            <Badge variant="info">Non-Mutating Sandbox</Badge>
          </div>
          <p className="mt-1 text-xs text-muted-foreground sm:text-sm">
            Explore hypothetical skill improvements using the live compatibility engine without
            modifying your persisted Kharizent Twin records.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-md border border-border bg-muted/50 p-1">
            <Button
              type="button"
              size="sm"
              variant={activeTab === 'simulator' ? 'default' : 'ghost'}
              onClick={() => setSearchParams({ tab: 'simulator' })}
              className="h-7 text-xs"
            >
              FutureLab Simulator
            </Button>
            <Button
              type="button"
              size="sm"
              variant={activeTab === 'comparator' ? 'default' : 'ghost'}
              onClick={() => setSearchParams({ tab: 'comparator' })}
              className="h-7 text-xs"
            >
              Decision Comparator
            </Button>
            <Button
              type="button"
              size="sm"
              variant={activeTab === 'genome' ? 'default' : 'ghost'}
              onClick={() => setSearchParams({ tab: 'genome' })}
              className="h-7 text-xs"
            >
              SkillGenome Graph
            </Button>
          </div>
          <select
            aria-label="Target role for simulation"
            value={targetRole}
            onChange={(e) => setTargetRole(e.target.value)}
            className="h-9 rounded-md border border-input bg-background px-3 text-xs"
          >
            {(rolesQuery.data?.roles ?? []).map((r) => (
              <option key={r.slug} value={r.slug}>
                {r.title}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Explicit Hypothetical Disclaimer */}
      <div className="flex items-start gap-2.5 rounded-lg border border-sky-500/35 bg-sky-500/5 px-4 py-3 text-xs">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-600 dark:text-sky-400" />
        <span>
          <span className="font-semibold">Hypothetical Simulation Guardrail: </span>
          Projections below do not alter your ProofVault or Potential DNA records and do not
          guarantee hiring outcomes.
        </span>
      </div>

      {activeTab === 'simulator' && (
        <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <FlaskConical className="h-4 w-4 text-primary" />
              Hypothetical Skill Sliders
            </CardTitle>
            <CardDescription>Adjust projected skill proficiencies and run the model.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            {SANDBOX_SKILLS.map((skill) => {
              const val = hypothetical[skill.id] ?? 0;
              return (
                <div key={skill.id} className="space-y-1">
                  <div className="flex justify-between">
                    <span className="font-medium">{skill.label}</span>
                    <span className="font-mono text-primary">{val}%</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={100}
                    step={5}
                    value={val}
                    onChange={(e) =>
                      setHypothetical((prev) => ({ ...prev, [skill.id]: Number(e.target.value) }))
                    }
                    className="w-full accent-primary"
                  />
                </div>
              );
            })}

            <div className="flex gap-2 pt-2">
              <Button
                type="button"
                onClick={handleSimulate}
                disabled={simMutation.isPending}
                className="flex-1"
              >
                {simMutation.isPending ? 'Simulating...' : 'Run FutureLab Simulation'}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => setHypothetical({})}
                title="Reset sliders"
              >
                <RotateCcw className="h-3.5 w-3.5" />
              </Button>
            </div>
            {simMutation.isError && (
              <div role="alert" className="text-red-600 dark:text-red-400">
                {parseApiError(simMutation.error, 'Could not run FutureLab simulation.').message}
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle className="text-sm">Projected Compatibility Impact</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {!simMutation.data ? (
              <div className="rounded-md border border-dashed border-border py-12 text-center text-xs text-muted-foreground">
                Adjust skill levels on the left and click <strong>Run FutureLab Simulation</strong>{' '}
                to compute projected compatibility and remaining gaps.
              </div>
            ) : (
              <>
                <div className="grid gap-3 sm:grid-cols-4">
                  <div className="rounded-md border border-border p-3">
                    <div className="text-[11px] text-muted-foreground">Current Fit</div>
                    <div className="font-mono text-xl font-bold">
                      {simMutation.data.baseline_compatibility}%
                    </div>
                  </div>
                  <div className="rounded-md border border-primary/40 bg-primary/5 p-3">
                    <div className="text-[11px] text-primary">Simulated Fit</div>
                    <div className="font-mono text-xl font-bold text-primary">
                      {simMutation.data.simulated_compatibility}%
                    </div>
                  </div>
                  <div className="rounded-md border border-border p-3">
                    <div className="text-[11px] text-muted-foreground">Delta</div>
                    <div className="font-mono text-xl font-bold text-emerald-600 dark:text-emerald-400">
                      {simMutation.data.improvement_delta >= 0 ? '+' : ''}
                      {simMutation.data.improvement_delta}%
                    </div>
                  </div>
                  <div className="rounded-md border border-border p-3">
                    <div className="text-[11px] text-muted-foreground">Est. Effort</div>
                    <div className="font-mono text-xl font-bold">
                      {simMutation.data.estimated_learning_hours}h
                    </div>
                  </div>
                </div>
                <p className="text-[11px] text-muted-foreground">
                  {simMutation.data.effort_assumption_note} {simMutation.data.disclaimer}
                </p>
                <div className="space-y-1.5">
                  <div className="text-xs font-semibold">Remaining Skill Gaps</div>
                  {simMutation.data.remaining_gaps.length === 0 ? (
                    <Badge variant="success">All target role benchmarks covered in scenario</Badge>
                  ) : (
                    <div className="flex flex-wrap gap-1.5">
                      {simMutation.data.remaining_gaps.map((g) => (
                        <Badge key={g.skill_id} variant="warning">
                          {g.skill_name} (-{g.gap_magnitude}%)
                        </Badge>
                      ))}
                    </div>
                  )}
                </div>
              </>
            )}
          </CardContent>
        </Card>
      </div>
      )}

      {activeTab === 'comparator' && (
        <CareerDecisionComparator
          targetRoleSlug={targetRole}
          twin={twinQuery.data}
          twinLoading={twinQuery.isLoading}
        />
      )}

      {/* Live SkillGenome React Flow Graph */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            SkillGenome — Live Prerequisite & Competency Graph
          </CardTitle>
          <CardDescription>
            Generated dynamically from your Kharizent Twin against{' '}
            {twinQuery.data?.target_role_title ?? targetRole}.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {twinQuery.isLoading || !twinQuery.data ? (
            <Skeleton className="h-72 w-full" />
          ) : (
            <SkillGenomePreview
              nodes={twinQuery.data.skill_genome_nodes}
              edges={twinQuery.data.skill_genome_edges}
            />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
