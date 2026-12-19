import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  ClipboardList,
  Edit3,
  FileText,
  ShieldAlert,
  UserCheck,
} from 'lucide-react';
import { TwinEvolutionReplayCard } from '@/components/twin/TwinEvolutionReplayCard';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { fetchDashboardState, fetchMyProfile } from '@/services/authService';
import { fetchTwinHistory } from '@/services/twinService';

export function MyTwinPage() {
  const stateQuery = useQuery({
    queryKey: ['my-dashboard-state'],
    queryFn: fetchDashboardState,
  });

  const profileQuery = useQuery({
    queryKey: ['my-profile'],
    queryFn: fetchMyProfile,
  });

  const historyQuery = useQuery({
    queryKey: ['my-twin-history'],
    queryFn: fetchTwinHistory,
  });

  if (stateQuery.isLoading || profileQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-20 w-full" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-24 w-full" />
          ))}
        </div>
      </div>
    );
  }

  if (stateQuery.isError || !stateQuery.data || !profileQuery.data) {
    return (
      <Card>
        <CardContent className="flex flex-col items-center gap-3 py-10 text-center">
          <AlertCircle className="h-7 w-7 text-red-500" />
          <p className="text-xs text-muted-foreground">
            Could not load your persisted Kharizent Twin profile from MongoDB Atlas.
          </p>
          <Button type="button" size="sm" variant="outline" onClick={() => stateQuery.refetch()}>
            Retry
          </Button>
        </CardContent>
      </Card>
    );
  }

  const state = stateQuery.data;
  const profile = profileQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl font-bold tracking-tight text-foreground">
              My Career Twin
            </h1>
            <Badge variant="success">Active Twin</Badge>
          </div>
          <p className="mt-1 text-xs text-muted-foreground sm:text-sm">
            {state.full_name} ({profile.email})
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button asChild variant="outline" size="sm">
            <Link to="/settings?tab=profile">
              <Edit3 className="h-3.5 w-3.5" />
              Edit Profile
            </Link>
          </Button>
          <Button asChild variant="secondary" size="sm">
            <Link to="/twin-core?tab=proofvault">
              Manage ProofVault
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </Button>
        </div>
      </div>

      {/* Real Counts (Honest Empty States — zero fabricated metrics) */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-1">
            <CardDescription>Claimed Baseline Skills</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="font-mono text-2xl font-bold">{state.claimed_skills_count}</div>
            <p className="mt-1 text-[11px] text-muted-foreground">Self-reported during onboarding</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-1">
            <CardDescription>Verified Evidence Items</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="font-mono text-2xl font-bold">{state.verified_skills_count}</div>
            <p className="mt-1 text-[11px] text-muted-foreground">
              Assessment or InterviewLab supported
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-1">
            <CardDescription>Resumes Analyzed</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="font-mono text-2xl font-bold">{state.resumes_count}</div>
            <p className="mt-1 text-[11px] text-muted-foreground">ResumeLens uploads</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-1">
            <CardDescription>Assessments & Interviews</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="font-mono text-2xl font-bold">
              {state.assessments_completed + state.interviews_completed}
            </div>
            <p className="mt-1 text-[11px] text-muted-foreground">
              {state.assessments_completed} tests • {state.interviews_completed} interviews
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Insufficient Evidence Empty State */}
      {!state.has_sufficient_evidence && (
        <Card className="border-amber-500/35 bg-amber-500/5">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <ShieldAlert className="h-4 w-4 text-amber-600 dark:text-amber-400" />
              Readiness Score Withheld — Insufficient Verified Evidence
            </CardTitle>
            <CardDescription>
              KHARIZENT AI never displays fabricated readiness scores or treats self-reported skills
              as verified competencies.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            {state.empty_state_guidance.map((tip, i) => (
              <div key={i} className="flex items-start gap-2 text-foreground">
                <ClipboardList className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" />
                <span>{tip}</span>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {/* Persisted Profile Details */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <UserCheck className="h-4 w-4 text-primary" />
              Persisted Academic & Career Profile
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            <dl className="grid grid-cols-2 gap-y-2">
              <dt className="text-muted-foreground">Onboarding Status</dt>
              <dd className="font-medium">
                {profile.onboarding_completed ? (
                  <span className="inline-flex items-center gap-1 text-emerald-600 dark:text-emerald-400">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Completed
                  </span>
                ) : (
                  'Pending'
                )}
              </dd>
              <dt className="text-muted-foreground">Institution</dt>
              <dd>
                {profile.institution
                  ? `${profile.institution}${profile.country ? ` (${profile.country})` : ''}`
                  : 'Not set'}
              </dd>
              <dt className="text-muted-foreground">Degree & Specialization</dt>
              <dd>
                {profile.degree ? `${profile.degree} — ${profile.branch_or_major}` : 'Not set'}
              </dd>
              <dt className="text-muted-foreground">Stage</dt>
              <dd>
                {profile.academic_status || 'Student'}
                {profile.graduation_year ? ` (${profile.graduation_year})` : ''}
              </dd>
              <dt className="text-muted-foreground">Target Role</dt>
              <dd className="font-mono">{profile.target_role_slug || 'Not selected'}</dd>
              <dt className="text-muted-foreground">Learning Rhythm</dt>
              <dd>
                {profile.weekly_learning_hours}h/week ({profile.learning_preference})
              </dd>
              <dt className="text-muted-foreground">AI Consent</dt>
              <dd>{profile.ai_processing_consent ? 'Granted' : 'Disabled'}</dd>
            </dl>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <FileText className="h-4 w-4 text-primary" />
              Self-Reported Skills & Interests (Unverified Claims)
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <div>
              <div className="mb-1.5 font-medium text-muted-foreground">Self-Reported Skills</div>
              {profile.self_reported_skills.length === 0 ? (
                <p className="text-muted-foreground">No skills recorded yet.</p>
              ) : (
                <div className="flex flex-wrap gap-1.5">
                  {profile.self_reported_skills.map((skill) => (
                    <Badge key={skill} variant="warning">
                      {skill} (Claimed)
                    </Badge>
                  ))}
                </div>
              )}
            </div>
            {(profile.custom_skills ?? []).length > 0 && (
              <div>
                <div className="mb-1.5 font-medium text-muted-foreground">
                  Custom Unmapped Skills
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {(profile.custom_skills ?? []).map((skill) => (
                    <Badge key={skill} variant="neutral">
                      {skill} (Custom)
                    </Badge>
                  ))}
                </div>
              </div>
            )}
            <div>
              <div className="mb-1.5 font-medium text-muted-foreground">Career Interests</div>
              {profile.career_interests.length === 0 ? (
                <p className="text-muted-foreground">No interests recorded yet.</p>
              ) : (
                <div className="flex flex-wrap gap-1.5">
                  {profile.career_interests.map((interest) => (
                    <Badge key={interest} variant="neutral">
                      {interest}
                    </Badge>
                  ))}
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Twin Evolution Replay */}
      <TwinEvolutionReplayCard
        snapshots={historyQuery.data ?? []}
        isLoading={historyQuery.isLoading}
        isError={historyQuery.isError}
        onRetry={() => void historyQuery.refetch()}
      />
    </div>
  );
}
