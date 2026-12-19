import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { CheckCircle2, Clock, Code2, ExternalLink, FolderKanban, Route } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { fetchCareerCatalog, fetchPathForgeRoadmap } from '@/services/twinService';

export function PathForgePage() {
  const [targetRole, setTargetRole] = useState<string>('');

  const rolesQuery = useQuery({
    queryKey: ['career-catalog-roles'],
    queryFn: fetchCareerCatalog,
  });

  const roadmapQuery = useQuery({
    queryKey: ['pathforge-roadmap', targetRole],
    queryFn: () => fetchPathForgeRoadmap(targetRole || undefined),
  });

  if (roadmapQuery.isLoading) {
    return <Skeleton className="h-96 w-full" />;
  }

  const roadmap = roadmapQuery.data;
  if (roadmapQuery.isError || !roadmap) {
    return (
      <div className="space-y-3 py-8 text-xs text-muted-foreground">
        <p>Could not generate PathForge roadmap right now.</p>
        <Button type="button" size="sm" variant="outline" onClick={() => void roadmapQuery.refetch()}>
          Retry Roadmap
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl font-bold tracking-tight">
              PathForge Adaptive Roadmap
            </h1>
            <Badge variant="default">Evidence-Gated Mastery</Badge>
          </div>
          <p className="mt-1 text-xs text-muted-foreground sm:text-sm">
            Target Role: <strong>{roadmap.target_role_title}</strong> • Pace:{' '}
            {roadmap.weekly_learning_hours}h/week • Est. {roadmap.estimated_weeks_to_target} weeks (
            {roadmap.total_estimated_hours}h total)
          </p>
        </div>

        <select
          aria-label="Roadmap target role"
          value={targetRole || roadmap.target_role_slug}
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

      <div className="rounded-md border border-border bg-muted/40 px-4 py-2.5 text-xs text-muted-foreground">
        <strong>Mastery Rule:</strong> {roadmap.mastery_rule_note}
      </div>

      <div className="space-y-3">
        {roadmap.milestones.length === 0 ? (
          <Card>
            <CardContent className="flex items-center gap-2 py-8 text-xs text-emerald-600">
              <CheckCircle2 className="h-4 w-4" />
              All target competencies for {roadmap.target_role_title} are verified above benchmark!
            </CardContent>
          </Card>
        ) : (
          roadmap.milestones.map((m) => (
            <Card key={m.skill_id}>
              <CardContent className="space-y-2.5 p-4 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-primary">
                      STEP {String(m.order).padStart(2, '0')}
                    </span>
                    <Route className="h-3.5 w-3.5 text-muted-foreground" />
                    <span className="text-sm font-semibold text-foreground">{m.skill_name}</span>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge
                      variant={
                        m.status.includes('Mastered')
                          ? 'success'
                          : m.status.includes('Blocked')
                            ? 'danger'
                            : m.status.includes('Progress')
                              ? 'warning'
                              : 'info'
                      }
                    >
                      {m.status}
                    </Badge>
                    <Badge variant="neutral">Priority {m.priority_score}</Badge>
                    <span className="inline-flex items-center gap-1 font-mono text-[11px] text-muted-foreground">
                      <Clock className="h-3 w-3" />
                      {m.target_weeks} ({m.estimated_effort_hours}h)
                    </span>
                  </div>
                </div>

                <p className="text-muted-foreground">
                  <strong>Practice Task:</strong> {m.practice_task}
                </p>
                <p className="text-muted-foreground">
                  <strong>Verification Checkpoint:</strong> {m.verification_checkpoint}
                </p>

                {m.missing_prerequisites && m.missing_prerequisites.length > 0 && (
                  <p className="text-[11px] text-amber-600 dark:text-amber-400">
                    <strong>Prerequisites Required First:</strong> {m.missing_prerequisites.join(', ')}
                  </p>
                )}

                {m.practice_problems && m.practice_problems.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
                    <span className="inline-flex items-center gap-1 text-[11px] font-medium text-foreground">
                      <Code2 className="h-3 w-3 text-primary" />
                      CodeArena Practice:
                    </span>
                    {m.practice_problems.map((prob) => (
                      <Link
                        key={prob.id}
                        to={`/assessments?tab=codearena&problem=${prob.id}`}
                        className="rounded border border-border bg-muted/40 px-2 py-0.5 text-[11px] text-primary hover:border-primary/50 hover:bg-primary/10"
                      >
                        {prob.title} ({prob.difficulty})
                      </Link>
                    ))}
                  </div>
                )}

                <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border pt-2">
                  <a
                    href={m.resource_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 font-medium text-primary hover:underline"
                  >
                    {m.resource_title}
                    <ExternalLink className="h-3 w-3" />
                  </a>
                  <span className="font-mono text-[11px] text-muted-foreground">
                    Verified proficiency: {m.verified_level}%
                  </span>
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>

      {/* Portfolio Project Recommendations */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-sm">
            <FolderKanban className="h-4 w-4 text-primary" />
            Recommended Portfolio Projects
          </CardTitle>
          <CardDescription>
            Build these projects to deepen hands-on mastery and record them in ProofVault as
            supporting portfolio claims (verify skill proficiency via Technical Assessments or
            InterviewLab).
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-2 text-xs">
          {roadmap.suggested_projects.map((proj, idx) => (
            <div key={idx} className="rounded-md border border-border bg-muted/30 p-3">
              {proj}
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
