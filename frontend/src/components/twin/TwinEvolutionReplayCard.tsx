import { AlertCircle, History, RefreshCw } from 'lucide-react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import type { CompetencySnapshot } from '@/types/modules';

interface TwinEvolutionReplayCardProps {
  snapshots: CompetencySnapshot[];
  isLoading?: boolean;
  isError?: boolean;
  onRetry?: () => void;
  title?: string;
}

export function TwinEvolutionReplayCard({
  snapshots,
  isLoading = false,
  isError = false,
  onRetry,
  title = 'Twin Evolution Replay — Evidence-to-Readiness Timeline',
}: TwinEvolutionReplayCardProps) {
  const hasMixedRoles = new Set(snapshots.map((s) => s.target_role_slug)).size > 1;
  const chartData = snapshots.map((snap, idx) => ({
    step: `#${idx + 1} ${snap.trigger_event.split(':')[0]}`,
    compatibility: snap.compatibility_score,
    verifiedCount: snap.verified_skills_count,
    roleTitle: snap.target_role_title,
  }));

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <CardTitle className="flex items-center gap-2 text-base">
              <History className="h-4 w-4 text-primary" />
              {title}
            </CardTitle>
            <CardDescription>
              Tracks historical events, previous vs. current compatibility, verified skill changes,
              and role-safe score differences across persistent Twin snapshots.
              {hasMixedRoles &&
                ' Note: snapshots span multiple target roles; score deltas are withheld across role changes.'}
            </CardDescription>
          </div>
          <Badge variant="info">{snapshots.length} snapshot(s)</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {isLoading ? (
          <div className="space-y-2">
            <Skeleton className="h-40 w-full" />
            <Skeleton className="h-14 w-full" />
          </div>
        ) : isError ? (
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-red-500/30 bg-red-500/5 px-3 py-2.5 text-xs text-red-700 dark:text-red-300">
            <span className="flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              Unable to load Twin evolution snapshots right now.
            </span>
            {onRetry && (
              <Button type="button" size="sm" variant="outline" onClick={onRetry}>
                <RefreshCw className="h-3.5 w-3.5" />
                Retry
              </Button>
            )}
          </div>
        ) : snapshots.length === 0 ? (
          <p className="py-6 text-center text-xs text-muted-foreground">
            No competency snapshots recorded yet. Complete onboarding, analyze a resume, or submit
            an assessment to record Twin evolution milestones.
          </p>
        ) : (
          <>
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="step" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="compatibility"
                    name="Target Role Compatibility %"
                    stroke="#4F46E5"
                    strokeWidth={2}
                    dot={{ r: 4 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>

            <div className="space-y-2 border-t border-border pt-3">
              {snapshots
                .slice(-10)
                .reverse()
                .map((snap, idx, arr) => {
                  const chronologicalNumber = snapshots.length - idx;
                  const hasPrevCompat = typeof snap.previous_compatibility_score === 'number';
                  const hasVerifiedDelta = typeof snap.verified_count_delta === 'number';
                  const verifiedDeltaLabel = hasVerifiedDelta
                    ? snap.verified_count_delta! > 0
                      ? `+${snap.verified_count_delta} verified`
                      : snap.verified_count_delta! < 0
                        ? `${snap.verified_count_delta} verified`
                        : '0 verified change'
                    : null;

                  return (
                    <div
                      key={snap.id}
                      data-testid={`twin-replay-item-${chronologicalNumber}`}
                      className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-border/80 bg-muted/20 px-3 py-2.5 text-xs"
                    >
                      <div className="min-w-0 space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-mono text-[10px] font-semibold text-muted-foreground">
                            #{chronologicalNumber}
                          </span>
                          <span className="font-semibold text-foreground">
                            {snap.event_summary || snap.trigger_event}
                          </span>
                          {idx === 0 && arr.length > 1 && <Badge variant="info">Latest</Badge>}
                        </div>
                        <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 text-[11px] text-muted-foreground">
                          <span>Role: {snap.target_role_title}</span>
                          <span>
                            {hasPrevCompat
                              ? `Compatibility: ${snap.previous_compatibility_score}% → ${snap.compatibility_score}%`
                              : `Baseline compatibility: ${snap.compatibility_score}%`}
                          </span>
                          <span>
                            Verified skills: {snap.verified_skills_count}
                            {verifiedDeltaLabel ? ` (${verifiedDeltaLabel})` : ''}
                          </span>
                          <span>{new Date(snap.created_at).toLocaleString()}</span>
                        </div>
                      </div>

                      <div className="flex flex-wrap items-center gap-1.5">
                        {snap.role_changed_from_previous ? (
                          <Badge variant="neutral">Role switched — delta withheld</Badge>
                        ) : typeof snap.compatibility_delta === 'number' ? (
                          <Badge
                            variant={
                              snap.compatibility_delta > 0
                                ? 'success'
                                : snap.compatibility_delta < 0
                                  ? 'warning'
                                  : 'neutral'
                            }
                          >
                            {snap.compatibility_delta > 0
                              ? `+${snap.compatibility_delta}%`
                              : `${snap.compatibility_delta}%`}
                          </Badge>
                        ) : (
                          <Badge variant="neutral">Baseline</Badge>
                        )}
                        <Badge variant="info">{snap.compatibility_score}%</Badge>
                      </div>
                    </div>
                  );
                })}
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}
