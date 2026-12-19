import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  AlertCircle,
  ArrowUpRight,
  Clock,
  RefreshCw,
  ShieldCheck,
  Target,
  TrendingUp,
} from 'lucide-react';
import { PotentialDnaRadar } from '@/components/charts/PotentialDnaRadar';
import { SkillGenomePreview } from '@/components/charts/SkillGenomePreview';
import { DemoDataBanner } from '@/components/common/DemoDataBanner';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { fetchTwinDemoPreview } from '@/services/apiClient';
import type { ProofVaultEntry } from '@/types/platform';

type VerificationFilter = 'All' | ProofVaultEntry['verification_status'];

export function WorkspaceDashboardPage() {
  const [vaultFilter, setVaultFilter] = useState<VerificationFilter>('All');

  const previewQuery = useQuery({
    queryKey: ['twin-demo-preview'],
    queryFn: fetchTwinDemoPreview,
    staleTime: 60000,
  });

  const filteredVault = useMemo(() => {
    const entries = previewQuery.data?.proof_vault ?? [];
    if (vaultFilter === 'All') return entries;
    return entries.filter((item) => item.verification_status === vaultFilter);
  }, [previewQuery.data?.proof_vault, vaultFilter]);

  if (previewQuery.isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-14 w-full" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-28 w-full" />
          ))}
        </div>
        <div className="grid gap-6 lg:grid-cols-12">
          <Skeleton className="h-96 lg:col-span-6" />
          <Skeleton className="h-96 lg:col-span-6" />
        </div>
      </div>
    );
  }

  if (previewQuery.isError || !previewQuery.data) {
    return (
      <Card>
        <CardContent className="flex flex-col items-center justify-center gap-3 py-12 text-center">
          <AlertCircle className="h-8 w-8 text-red-500" />
          <div className="space-y-1">
            <h2 className="font-display text-base font-semibold">
              Unable to load Kharizent Twin Preview
            </h2>
            <p className="max-w-md text-xs text-muted-foreground">
              The FastAPI backend could not be reached on `/api/v1/twin/demo-preview`. Ensure the
              backend server is running on port 8000.
            </p>
          </div>
          <Button type="button" variant="outline" size="sm" onClick={() => previewQuery.refetch()}>
            <RefreshCw className="h-3.5 w-3.5" />
            Retry Connection
          </Button>
        </CardContent>
      </Card>
    );
  }

  const data = previewQuery.data;
  const { summary } = data;

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl font-bold tracking-tight text-foreground">
              Interactive Twin Demo
            </h1>
            <Badge variant="warning">Sample Profile</Badge>
          </div>
          <p className="mt-1 text-xs text-muted-foreground sm:text-sm">
            Sample Candidate • Target Role:{' '}
            <span className="font-medium text-foreground">{summary.target_role}</span>
          </p>
        </div>
      </div>

      <DemoDataBanner notice="Metrics below use a synthetic sample candidate profile so you can explore Potential DNA, NextMove, SkillGenome, and ProofVault before signing up." />

      {/* Top KPI Cards */}
      <section aria-label="Twin telemetry summary" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-1">
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>Twin Readiness Index</span>
              <TrendingUp className="h-4 w-4 text-primary" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="font-mono text-2xl font-bold text-foreground">
              {summary.twin_readiness_index}%
            </div>
            <p className="mt-1 text-[11px] text-muted-foreground">
              Internal preparation metric (demo)
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-1">
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>RoleSync Compatibility</span>
              <Target className="h-4 w-4 text-sky-600 dark:text-sky-400" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="font-mono text-2xl font-bold text-foreground">
              {summary.role_compatibility_score}%
            </div>
            <p className="mt-1 text-[11px] text-muted-foreground">
              Verified fit vs. target baseline
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-1">
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>Verified Skill Ratio</span>
              <ShieldCheck className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="font-mono text-2xl font-bold text-foreground">
              {summary.verified_skill_ratio}%
            </div>
            <p className="mt-1 text-[11px] text-muted-foreground">
              Fully verified out of {summary.evidence_items_count} tracked skills
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-1">
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>NextMove Priorities</span>
              <ArrowUpRight className="h-4 w-4 text-amber-600 dark:text-amber-400" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="font-mono text-2xl font-bold text-foreground">
              {data.next_moves.length} Actions
            </div>
            <p className="mt-1 text-[11px] text-muted-foreground">
              Ranked deterministically by gap & effort
            </p>
          </CardContent>
        </Card>
      </section>

      {/* Assumptions Transparency Note */}
      <div className="rounded-md border border-border bg-muted/40 px-4 py-2.5 text-xs text-muted-foreground">
        <span className="font-semibold text-foreground">Model Transparency: </span>
        {summary.readiness_assumptions_note}
      </div>

      {/* Potential DNA & NextMove Engine */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card id="potential-dna" className="lg:col-span-6">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Potential DNA — Competency Fingerprint</CardTitle>
              <Badge variant="default">Claimed vs. Verified</Badge>
            </div>
            <CardDescription>
              Demonstrates how KHARIZENT AI prevents unverified resume keywords from inflating
              readiness.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <PotentialDnaRadar axes={data.potential_dna} />
          </CardContent>
        </Card>

        <Card className="lg:col-span-6">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>NextMove Engine — Ranked Actions</CardTitle>
              <Badge variant="neutral">Priority Ranked</Badge>
            </div>
            <CardDescription>
              Prioritized by importance (35%), gap (35%), evidence opportunity (15%), effort
              efficiency (15%), and prerequisite readiness gate.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {data.next_moves.map((action, index) => (
              <div
                key={action.id}
                className="rounded-lg border border-border bg-background/60 p-3.5 transition-colors hover:bg-muted/30"
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="space-y-0.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-primary">
                        #{index + 1}
                      </span>
                      <span className="text-xs font-semibold text-foreground">
                        {action.action_title}
                      </span>
                    </div>
                    <div className="text-[11px] text-muted-foreground">{action.rationale}</div>
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    <Badge variant={action.prerequisites_met ? 'success' : 'warning'}>
                      {action.prerequisites_met ? 'Prerequisites Met' : 'Blocked'}
                    </Badge>
                    <span className="rounded bg-primary/10 px-2 py-0.5 font-mono text-xs font-semibold text-primary">
                      {action.priority_score}
                    </span>
                  </div>
                </div>
                <div className="mt-2.5 flex flex-wrap items-center gap-4 border-t border-border pt-2 font-mono text-[11px] text-muted-foreground">
                  <span>Skill: {action.skill}</span>
                  <span>Importance: {Math.round(action.importance * 100)}%</span>
                  <span>Gap: {Math.round(action.competency_gap * 100)}%</span>
                  <span className="inline-flex items-center gap-1">
                    <Clock className="h-3 w-3" />
                    {action.estimated_effort_hours}h est.
                  </span>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      {/* SkillGenome Interactive Graph */}
      <Card id="skillgenome">
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle>SkillGenome — Dependency & Target Role Graph</CardTitle>
              <CardDescription>
                Interactive React Flow visualization with accessible list mode showing how
                foundational skills unlock target roles.
              </CardDescription>
            </div>
            <Badge variant="info">Interactive Graph</Badge>
          </div>
        </CardHeader>
        <CardContent>
          <SkillGenomePreview
            nodes={data.skill_genome_nodes}
            edges={data.skill_genome_edges}
          />
        </CardContent>
      </Card>

      {/* ProofVault Evidence Ledger */}
      <Card id="proofvault">
        <CardHeader>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <CardTitle>ProofVault — Evidence Ledger (Demo)</CardTitle>
              <CardDescription>
                Every skill tracks its claimed level, verified level, evidence source, and
                strength.
              </CardDescription>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {(['All', 'Verified', 'Partially Verified', 'Unverified Claim'] as const).map(
                (status) => (
                  <Button
                    key={status}
                    type="button"
                    size="sm"
                    variant={vaultFilter === status ? 'default' : 'outline'}
                    onClick={() => setVaultFilter(status)}
                    className="h-7 px-2.5 text-xs"
                  >
                    {status}
                  </Button>
                ),
              )}
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto rounded-md border border-border">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-border bg-muted/50 text-muted-foreground">
                <tr>
                  <th className="px-3.5 py-2.5 font-medium">Skill</th>
                  <th className="px-3.5 py-2.5 font-medium">Category</th>
                  <th className="px-3.5 py-2.5 font-medium">Evidence Source</th>
                  <th className="px-3.5 py-2.5 font-medium text-right">Claimed</th>
                  <th className="px-3.5 py-2.5 font-medium text-right">Verified</th>
                  <th className="px-3.5 py-2.5 font-medium">Status</th>
                  <th className="px-3.5 py-2.5 font-medium">Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filteredVault.map((entry) => (
                  <tr key={entry.id} className="hover:bg-muted/30">
                    <td className="px-3.5 py-2.5 font-semibold text-foreground">
                      {entry.skill_name}
                    </td>
                    <td className="px-3.5 py-2.5 text-muted-foreground">{entry.category}</td>
                    <td className="px-3.5 py-2.5 text-foreground">{entry.evidence_source}</td>
                    <td className="px-3.5 py-2.5 text-right font-mono text-amber-600 dark:text-amber-400">
                      {entry.claimed_level}%
                    </td>
                    <td className="px-3.5 py-2.5 text-right font-mono font-semibold text-primary">
                      {entry.verified_level}%
                    </td>
                    <td className="px-3.5 py-2.5">
                      <Badge
                        variant={
                          entry.verification_status === 'Verified'
                            ? 'success'
                            : entry.verification_status === 'Partially Verified'
                              ? 'warning'
                              : 'danger'
                        }
                      >
                        {entry.verification_status}
                      </Badge>
                    </td>
                    <td className="px-3.5 py-2.5 font-mono text-[11px] text-muted-foreground">
                      {entry.last_updated}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
